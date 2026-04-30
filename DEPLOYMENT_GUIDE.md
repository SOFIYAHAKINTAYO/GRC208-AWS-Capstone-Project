# GRC Platform — Deployment Guide
### GRC208 Capstone | ICDFA | AWS Region: us-east-1

---

## Prerequisites

Before deploying, ensure you have:
- An AWS account (personal, Academy, or Educate)
- AWS CLI v2 installed and configured
- Python 3.8+ installed
- Git installed
- MFA enabled on your AWS account

---

## Phase 1: Account Setup

### 1.1 Configure AWS CLI

```bash
aws configure
# AWS Access Key ID: [your key]
# AWS Secret Access Key: [your secret]
# Default region: us-east-1
# Default output format: json
```

### 1.2 Verify Identity

```bash
aws sts get-caller-identity
```

### 1.3 Clone Repository

```bash
git clone https://github.com/icdfa/GRC208-AWS-Capstone-Project.git
cd GRC208-AWS-Capstone-Project
```

---

## Phase 2: Network Stack Deployment

Deploys: VPC, public/private subnets, Internet Gateway, NAT Gateway, route tables, security groups.

```bash
aws cloudformation create-stack \
  --stack-name grc-capstone-network-stack \
  --template-body file://cloudformation-network-stack.yaml \
  --region us-east-1

aws cloudformation wait stack-create-complete \
  --stack-name grc-capstone-network-stack \
  --region us-east-1 && echo "Network Stack COMPLETE!"
```

> ⏳ Takes 3–5 minutes. Status: CREATE_COMPLETE

### Verify Exports

```bash
aws cloudformation list-exports \
  --region us-east-1 \
  --query "Exports[*].[Name,Value]" \
  --output table
```

---

## Phase 3: Database Stack Deployment

Deploys: RDS MySQL 8.0, S3 buckets, DynamoDB tables, KMS keys.

```bash
aws cloudformation create-stack \
  --stack-name grc-capstone-database-stack \
  --template-body file://cloudformation-database-stack.yaml \
  --region us-east-1 \
  --capabilities CAPABILITY_NAMED_IAM \
  --parameters \
    ParameterKey=DBPassword,ParameterValue=SecurePassword123! \
    ParameterKey=DBUsername,ParameterValue=grcadmin \
    ParameterKey=DBName,ParameterValue=grcdb

aws cloudformation wait stack-create-complete \
  --stack-name grc-capstone-database-stack \
  --region us-east-1 && echo "Database Stack COMPLETE!"
```

> ⏳ Takes 10–15 minutes. Status: CREATE_COMPLETE

### Retrieve DB Endpoint

```bash
aws cloudformation describe-stacks \
  --stack-name grc-capstone-database-stack \
  --region us-east-1 \
  --query "Stacks[0].Outputs" \
  --output table
```

Save the DBEndpoint value — needed for Lambda deployment.

---

## Phase 4: CloudTrail Setup

```bash
# Add bucket policy
aws s3api put-bucket-policy \
  --bucket grc-capstone-evidence-bucket-[ACCOUNT_ID] \
  --policy file://cloudtrail-bucket-policy.json

# Create trail
aws cloudtrail create-trail \
  --name grc-capstone-trail \
  --s3-bucket-name grc-capstone-evidence-bucket-[ACCOUNT_ID] \
  --is-multi-region-trail \
  --enable-log-file-validation \
  --region us-east-1

# Start logging
aws cloudtrail start-logging \
  --name grc-capstone-trail \
  --region us-east-1

# Verify
aws cloudtrail get-trail-status \
  --name grc-capstone-trail \
  --region us-east-1 \
  --query "[IsLogging]" \
  --output table
```

---

## Phase 5: AWS Config Setup

```bash
# Create recorder
aws configservice put-configuration-recorder \
  --configuration-recorder name=grc-capstone-recorder,roleARN=arn:aws:iam::[ACCOUNT_ID]:role/aws-service-role/config.amazonaws.com/AWSServiceRoleForConfig \
  --recording-group allSupported=true,includeGlobalResourceTypes=true \
  --region us-east-1

# Create delivery channel
aws configservice put-delivery-channel \
  --delivery-channel name=grc-capstone-delivery,s3BucketName=grc-capstone-evidence-bucket-[ACCOUNT_ID] \
  --region us-east-1

# Start recording
aws configservice start-configuration-recorder \
  --configuration-recorder-name grc-capstone-recorder \
  --region us-east-1

# Verify
aws configservice describe-configuration-recorder-status \
  --region us-east-1 \
  --query "ConfigurationRecordersStatus[*].[name,recording,lastStatus]" \
  --output table
```

---

## Phase 6: Security Hub Setup

Enable via AWS Console first (accepts free trial terms), then verify:

```bash
aws securityhub describe-hub \
  --region us-east-1 \
  --query "[HubArn,SubscribedAt]" \
  --output table
```

---

## Phase 7: Lambda Deployment

```bash
# Create execution role
aws iam create-role \
  --role-name grc-lambda-execution-role \
  --assume-role-policy-document '{"Version":"2012-10-17","Statement":[{"Effect":"Allow","Principal":{"Service":"lambda.amazonaws.com"},"Action":"sts:AssumeRole"}]}'

# Attach policies
aws iam attach-role-policy --role-name grc-lambda-execution-role --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
aws iam attach-role-policy --role-name grc-lambda-execution-role --policy-arn arn:aws:iam::aws:policy/AmazonDynamoDBFullAccess
aws iam attach-role-policy --role-name grc-lambda-execution-role --policy-arn arn:aws:iam::aws:policy/AWSConfigUserAccess
aws iam attach-role-policy --role-name grc-lambda-execution-role --policy-arn arn:aws:iam::aws:policy/AmazonS3FullAccess

# Package and deploy
zip lambda_compliance_monitor.zip lambda_compliance_monitor.py

aws lambda create-function \
  --function-name grc-compliance-monitor \
  --runtime python3.11 \
  --role arn:aws:iam::[ACCOUNT_ID]:role/grc-lambda-execution-role \
  --handler lambda_compliance_monitor.lambda_handler \
  --zip-file fileb://lambda_compliance_monitor.zip \
  --timeout 300 \
  --memory-size 256 \
  --environment Variables="{DB_HOST=[DB_ENDPOINT],DB_NAME=grcdb,DB_USER=grcadmin,DB_PASSWORD=SecurePassword123!}" \
  --region us-east-1
```

---

## Phase 8: Verification

```bash
# Run full test suite
python3 test_cases.py

# Expected output:
# Ran 22 tests in 0.001s
# OK
```

---

## Cleanup (After Presentation)

```bash
# Delete Lambda
aws lambda delete-function --function-name grc-compliance-monitor --region us-east-1

# Empty S3 buckets
aws s3 rm s3://grc-capstone-evidence-bucket-[ACCOUNT_ID] --recursive
aws s3 rm s3://grc-capstone-compliance-reports-[ACCOUNT_ID] --recursive

# Delete stacks (database first, then network)
aws cloudformation delete-stack --stack-name grc-capstone-database-stack --region us-east-1
aws cloudformation wait stack-delete-complete --stack-name grc-capstone-database-stack --region us-east-1
aws cloudformation delete-stack --stack-name grc-capstone-network-stack --region us-east-1
aws cloudformation wait stack-delete-complete --stack-name grc-capstone-network-stack --region us-east-1
```
