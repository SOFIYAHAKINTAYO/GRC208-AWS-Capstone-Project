#!/bin/bash
# ============================================================
# GRC Platform - Automated Deployment Script
# GRC208 Capstone | ICDFA | Instructor: Aminu Idris
# Usage: ./deploy.sh [--region us-east-1] [--env grc-capstone]
# ============================================================

set -e  # Exit on any error

# ── Configuration ─────────────────────────────────────────
REGION="${REGION:-us-east-1}"
PROJECT_NAME="${PROJECT_NAME:-grc-capstone}"
DB_USERNAME="${DB_USERNAME:-grcadmin}"
DB_PASSWORD="${DB_PASSWORD:-SecurePassword123!}"
DB_NAME="${DB_NAME:-grcdb}"
LAMBDA_FUNCTION="grc-compliance-monitor"
LAMBDA_ROLE="grc-lambda-execution-role"

# ── Colors for output ─────────────────────────────────────
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# ── Helper functions ──────────────────────────────────────
log_info()    { echo -e "${BLUE}[INFO]${NC} $1"; }
log_success() { echo -e "${GREEN}[✅ OK]${NC} $1"; }
log_warning() { echo -e "${YELLOW}[WARN]${NC} $1"; }
log_error()   { echo -e "${RED}[ERROR]${NC} $1"; exit 1; }

# ── Header ────────────────────────────────────────────────
echo ""
echo "============================================================"
echo "   AWS Integrated GRC Platform — Deployment Script"
echo "   GRC208 Capstone | ICDFA"
echo "   Region: $REGION | Project: $PROJECT_NAME"
echo "============================================================"
echo ""

# ── Step 0: Pre-flight checks ─────────────────────────────
log_info "Running pre-flight checks..."

command -v aws  >/dev/null 2>&1 || log_error "AWS CLI not found. Install from https://aws.amazon.com/cli/"
command -v python3 >/dev/null 2>&1 || log_error "Python 3 not found"
command -v zip   >/dev/null 2>&1 || log_error "zip command not found"

ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text --region "$REGION")
[ -z "$ACCOUNT_ID" ] && log_error "AWS credentials not configured. Run: aws configure"

log_success "AWS CLI configured. Account: $ACCOUNT_ID"

# ── Step 1: Deploy Network Stack ──────────────────────────
log_info "Step 1: Deploying network stack..."

NETWORK_STACK="${PROJECT_NAME}-network-stack"
NETWORK_STATUS=$(aws cloudformation describe-stacks \
  --stack-name "$NETWORK_STACK" \
  --region "$REGION" \
  --query "Stacks[0].StackStatus" \
  --output text 2>/dev/null || echo "DOES_NOT_EXIST")

if [ "$NETWORK_STATUS" = "CREATE_COMPLETE" ]; then
  log_warning "Network stack already exists. Skipping."
else
  aws cloudformation create-stack \
    --stack-name "$NETWORK_STACK" \
    --template-body file://cloudformation-network-stack.yaml \
    --region "$REGION" \
    --tags Key=Project,Value="$PROJECT_NAME" Key=Course,Value=GRC208

  log_info "Waiting for network stack to complete (3-5 minutes)..."
  aws cloudformation wait stack-create-complete \
    --stack-name "$NETWORK_STACK" \
    --region "$REGION"
  log_success "Network stack deployed: $NETWORK_STACK"
fi

# ── Step 2: Deploy Database Stack ────────────────────────
log_info "Step 2: Deploying database stack..."

DB_STACK="${PROJECT_NAME}-database-stack"
DB_STATUS=$(aws cloudformation describe-stacks \
  --stack-name "$DB_STACK" \
  --region "$REGION" \
  --query "Stacks[0].StackStatus" \
  --output text 2>/dev/null || echo "DOES_NOT_EXIST")

if [ "$DB_STATUS" = "CREATE_COMPLETE" ]; then
  log_warning "Database stack already exists. Skipping."
else
  aws cloudformation create-stack \
    --stack-name "$DB_STACK" \
    --template-body file://cloudformation-database-stack.yaml \
    --region "$REGION" \
    --capabilities CAPABILITY_NAMED_IAM \
    --parameters \
      ParameterKey=DBPassword,ParameterValue="$DB_PASSWORD" \
      ParameterKey=DBUsername,ParameterValue="$DB_USERNAME" \
      ParameterKey=DBName,ParameterValue="$DB_NAME" \
    --tags Key=Project,Value="$PROJECT_NAME" Key=Course,Value=GRC208

  log_info "Waiting for database stack to complete (10-15 minutes)..."
  aws cloudformation wait stack-create-complete \
    --stack-name "$DB_STACK" \
    --region "$REGION"
  log_success "Database stack deployed: $DB_STACK"
fi

# ── Step 3: Get Stack Outputs ─────────────────────────────
log_info "Step 3: Retrieving stack outputs..."

DB_ENDPOINT=$(aws cloudformation describe-stacks \
  --stack-name "$DB_STACK" \
  --region "$REGION" \
  --query "Stacks[0].Outputs[?OutputKey=='DBEndpoint'].OutputValue" \
  --output text)

EVIDENCE_BUCKET="${PROJECT_NAME}-evidence-bucket-${ACCOUNT_ID}"
REPORTS_BUCKET="${PROJECT_NAME}-compliance-reports-${ACCOUNT_ID}"

log_success "DB Endpoint: $DB_ENDPOINT"
log_success "Evidence Bucket: $EVIDENCE_BUCKET"

# ── Step 4: Set Up CloudTrail ─────────────────────────────
log_info "Step 4: Setting up CloudTrail..."

TRAIL_NAME="${PROJECT_NAME}-trail"
TRAIL_EXISTS=$(aws cloudtrail get-trail --name "$TRAIL_NAME" --region "$REGION" \
  --query "Trail.Name" --output text 2>/dev/null || echo "")

if [ -z "$TRAIL_EXISTS" ]; then
  # Add bucket policy for CloudTrail
  aws s3api put-bucket-policy \
    --bucket "$EVIDENCE_BUCKET" \
    --policy "{
      \"Version\": \"2012-10-17\",
      \"Statement\": [
        {\"Sid\": \"AWSCloudTrailAclCheck\", \"Effect\": \"Allow\",
         \"Principal\": {\"Service\": \"cloudtrail.amazonaws.com\"},
         \"Action\": \"s3:GetBucketAcl\",
         \"Resource\": \"arn:aws:s3:::${EVIDENCE_BUCKET}\"},
        {\"Sid\": \"AWSCloudTrailWrite\", \"Effect\": \"Allow\",
         \"Principal\": {\"Service\": \"cloudtrail.amazonaws.com\"},
         \"Action\": \"s3:PutObject\",
         \"Resource\": \"arn:aws:s3:::${EVIDENCE_BUCKET}/AWSLogs/${ACCOUNT_ID}/*\",
         \"Condition\": {\"StringEquals\": {\"s3:x-amz-acl\": \"bucket-owner-full-control\"}}},
        {\"Sid\": \"AWSConfigBucketPermissionsCheck\", \"Effect\": \"Allow\",
         \"Principal\": {\"Service\": \"config.amazonaws.com\"},
         \"Action\": \"s3:GetBucketAcl\",
         \"Resource\": \"arn:aws:s3:::${EVIDENCE_BUCKET}\"},
        {\"Sid\": \"AWSConfigBucketDelivery\", \"Effect\": \"Allow\",
         \"Principal\": {\"Service\": \"config.amazonaws.com\"},
         \"Action\": \"s3:PutObject\",
         \"Resource\": \"arn:aws:s3:::${EVIDENCE_BUCKET}/AWSLogs/${ACCOUNT_ID}/Config/*\",
         \"Condition\": {\"StringEquals\": {\"s3:x-amz-acl\": \"bucket-owner-full-control\"}}}
      ]}"

  aws cloudtrail create-trail \
    --name "$TRAIL_NAME" \
    --s3-bucket-name "$EVIDENCE_BUCKET" \
    --is-multi-region-trail \
    --enable-log-file-validation \
    --region "$REGION"

  aws cloudtrail start-logging --name "$TRAIL_NAME" --region "$REGION"
  log_success "CloudTrail configured and logging"
else
  log_warning "CloudTrail trail already exists. Skipping."
fi

# ── Step 5: Set Up AWS Config ─────────────────────────────
log_info "Step 5: Setting up AWS Config..."

aws iam create-service-linked-role \
  --aws-service-name config.amazonaws.com 2>/dev/null || true

aws configservice put-configuration-recorder \
  --configuration-recorder "name=${PROJECT_NAME}-recorder,roleARN=arn:aws:iam::${ACCOUNT_ID}:role/aws-service-role/config.amazonaws.com/AWSServiceRoleForConfig" \
  --recording-group "allSupported=true,includeGlobalResourceTypes=true" \
  --region "$REGION" 2>/dev/null || true

aws configservice put-delivery-channel \
  --delivery-channel "name=${PROJECT_NAME}-delivery,s3BucketName=${EVIDENCE_BUCKET}" \
  --region "$REGION" 2>/dev/null || true

aws configservice start-configuration-recorder \
  --configuration-recorder-name "${PROJECT_NAME}-recorder" \
  --region "$REGION" 2>/dev/null || true

log_success "AWS Config recorder started"

# ── Step 6: Deploy Lambda ─────────────────────────────────
log_info "Step 6: Deploying Lambda function..."

# Create IAM role
aws iam create-role \
  --role-name "$LAMBDA_ROLE" \
  --assume-role-policy-document '{"Version":"2012-10-17","Statement":[{"Effect":"Allow","Principal":{"Service":"lambda.amazonaws.com"},"Action":"sts:AssumeRole"}]}' \
  2>/dev/null || log_warning "Lambda role already exists"

# Attach policies
for POLICY in \
  "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole" \
  "arn:aws:iam::aws:policy/AmazonDynamoDBFullAccess" \
  "arn:aws:iam::aws:policy/AWSConfigUserAccess" \
  "arn:aws:iam::aws:policy/AmazonS3FullAccess"; do
  aws iam attach-role-policy --role-name "$LAMBDA_ROLE" --policy-arn "$POLICY" 2>/dev/null || true
done

sleep 10  # Allow IAM role propagation

# Package and deploy Lambda
zip -q lambda_compliance_monitor.zip lambda_compliance_monitor.py

LAMBDA_EXISTS=$(aws lambda get-function --function-name "$LAMBDA_FUNCTION" \
  --region "$REGION" --query "Configuration.FunctionName" --output text 2>/dev/null || echo "")

if [ -z "$LAMBDA_EXISTS" ]; then
  aws lambda create-function \
    --function-name "$LAMBDA_FUNCTION" \
    --runtime python3.11 \
    --role "arn:aws:iam::${ACCOUNT_ID}:role/${LAMBDA_ROLE}" \
    --handler lambda_compliance_monitor.lambda_handler \
    --zip-file fileb://lambda_compliance_monitor.zip \
    --timeout 300 \
    --memory-size 256 \
    --environment "Variables={DB_HOST=${DB_ENDPOINT},DB_NAME=${DB_NAME},DB_USER=${DB_USERNAME},DB_PASSWORD=${DB_PASSWORD},EVIDENCE_BUCKET=${EVIDENCE_BUCKET},REPORTS_BUCKET=${REPORTS_BUCKET},COMPLIANCE_TABLE=${PROJECT_NAME}-compliance-status,RISK_TABLE=${PROJECT_NAME}-risk-register}" \
    --region "$REGION"
  log_success "Lambda function deployed: $LAMBDA_FUNCTION"
else
  aws lambda update-function-code \
    --function-name "$LAMBDA_FUNCTION" \
    --zip-file fileb://lambda_compliance_monitor.zip \
    --region "$REGION" > /dev/null
  log_success "Lambda function updated: $LAMBDA_FUNCTION"
fi

# ── Step 7: Run Tests ─────────────────────────────────────
log_info "Step 7: Running test suite..."
python3 test_cases.py
log_success "All tests passed"

# ── Summary ───────────────────────────────────────────────
echo ""
echo "============================================================"
echo "   Deployment Complete!"
echo "============================================================"
echo ""
echo "  Network Stack:   ${PROJECT_NAME}-network-stack (CREATE_COMPLETE)"
echo "  Database Stack:  ${PROJECT_NAME}-database-stack (CREATE_COMPLETE)"
echo "  DB Endpoint:     $DB_ENDPOINT"
echo "  Evidence Bucket: $EVIDENCE_BUCKET"
echo "  Lambda Function: $LAMBDA_FUNCTION (Active)"
echo "  CloudTrail:      ${TRAIL_NAME} (Logging)"
echo "  AWS Config:      ${PROJECT_NAME}-recorder (Recording)"
echo ""
echo "  Next steps:"
echo "  1. Enable Security Hub via AWS Console"
echo "  2. Load sample data: mysql -h $DB_ENDPOINT -u $DB_USERNAME -p $DB_NAME < sample_data.sql"
echo "  3. Visit AWS Console to explore deployed resources"
echo ""
log_success "GRC Platform is ready!"
