# AWS Services Guide
### GRC208 Capstone | ICDFA — Reference for All Services Used

---

## 1. AWS CloudFormation

**What it is:** Infrastructure as Code (IaC) service that provisions AWS resources from YAML/JSON templates.

**How we use it:** Two stacks define the entire platform infrastructure declaratively.
- `grc-capstone-network-stack` — VPC, subnets, gateways, security groups
- `grc-capstone-database-stack` — RDS, S3, DynamoDB, KMS

**Key concepts:**
- **Stack:** A collection of AWS resources managed as a single unit
- **Template:** YAML/JSON file describing the desired state
- **Parameters:** Input values that customise the template at deployment time
- **Outputs/Exports:** Values shared between stacks (e.g. subnet IDs)
- **Change Set:** Preview of changes before applying them

**Key commands:**
```bash
aws cloudformation create-stack --stack-name [name] --template-body file://[file.yaml]
aws cloudformation list-exports --region us-east-1
aws cloudformation describe-stacks --stack-name [name]
```

---

## 2. Amazon VPC (Virtual Private Cloud)

**What it is:** Logically isolated network within AWS where you launch your resources.

**How we use it:** Single VPC (10.0.0.0/16) with 4 subnets across 2 availability zones.

**Components deployed:**
| Resource | CIDR/ID | Purpose |
|----------|---------|---------|
| VPC | 10.0.0.0/16 | Main network boundary |
| Public Subnet 1a | 10.0.1.0/24 | ALB, NAT Gateway |
| Public Subnet 1b | 10.0.2.0/24 | ALB redundancy |
| Private Subnet 1a | 10.0.3.0/24 | ECS Fargate, Lambda |
| Private Subnet 1b | 10.0.4.0/24 | RDS MySQL |
| Internet Gateway | — | Public internet access |
| NAT Gateway | — | Private subnet outbound access |

---

## 3. Amazon RDS (Relational Database Service)

**What it is:** Managed relational database service. We use MySQL 8.0.

**How we use it:** Hosts the GRC platform database (`grcdb`) in a private subnet.

**Configuration:**
- Engine: MySQL 8.0
- Instance class: db.t3.micro (free tier)
- Storage: 20 GB gp2, encrypted with KMS
- Multi-AZ: Disabled (dev environment)
- Publicly accessible: No
- Security group: RDS SG (port 3306, VPC only)

**Database tables:** frameworks, controls, risks, compliance_status, audit_logs, users

---

## 4. Amazon S3 (Simple Storage Service)

**What it is:** Object storage service for any type of data.

**How we use it:** Two dedicated buckets for the GRC platform.

| Bucket | Purpose |
|--------|---------|
| `grc-capstone-evidence-bucket-[ACCOUNT_ID]` | Stores audit evidence, CloudTrail logs, Config snapshots |
| `grc-capstone-compliance-reports-[ACCOUNT_ID]` | Stores generated compliance reports |

**Security configuration:**
- Block all public access: Enabled
- Server-side encryption: SSE-KMS
- Versioning: Enabled
- Bucket policies: CloudTrail and Config write permissions

---

## 5. Amazon DynamoDB

**What it is:** Serverless NoSQL key-value and document database.

**How we use it:** Real-time compliance status tracking and risk data storage.

| Table | Purpose |
|-------|---------|
| `grc-compliance-status` | Current compliance check results per control |
| `grc-risk-register` | Risk scores, probability, impact, mitigation status |

**Why DynamoDB over RDS for this data:** Compliance status changes frequently and needs millisecond read/write performance. DynamoDB handles high-throughput updates without connection pooling overhead.

---

## 6. AWS Lambda

**What it is:** Serverless compute — runs code without managing servers.

**How we use it:** `grc-compliance-monitor` function runs compliance checks automatically.

**Function details:**
- Runtime: Python 3.11
- Handler: `lambda_compliance_monitor.lambda_handler`
- Timeout: 300 seconds
- Memory: 256 MB
- Trigger: EventBridge scheduled rule / manual invocation

**What the function does:**
1. Queries AWS Config for resource compliance status
2. Scores each control against framework requirements
3. Updates DynamoDB compliance status table
4. Writes evidence records to S3
5. Publishes findings to SNS if violations found

---

## 7. AWS CloudFormation (revisited for IaC context)

See Section 1 above.

---

## 8. AWS Config

**What it is:** Continuous monitoring service that records AWS resource configurations and evaluates them against compliance rules.

**How we use it:** `grc-capstone-recorder` records all resource configuration changes and evaluates against managed rules.

**Key concepts:**
- **Configuration Recorder:** Captures resource configuration changes
- **Delivery Channel:** Sends snapshots and change notifications to S3
- **Config Rules:** Evaluate resources against desired configurations
- **Compliance Timeline:** History of compliance state over time

**Verification:**
```bash
aws configservice describe-configuration-recorder-status --region us-east-1
# Expected: recording=True, lastStatus=SUCCESS
```

---

## 9. AWS CloudTrail

**What it is:** Records every API call made in your AWS account — who did what, when, and from where.

**How we use it:** `grc-capstone-trail` captures all API activity across all regions.

**Configuration:**
- Trail name: `grc-capstone-trail`
- Multi-region: Yes
- Log file validation: Enabled
- S3 bucket: evidence bucket
- Log retention: Indefinite (for this project)

**What CloudTrail records:** Console actions, CLI commands, SDK calls, service-to-service calls — everything.

---

## 10. AWS Security Hub

**What it is:** Centralised security findings dashboard that aggregates results from Config, GuardDuty, Inspector, and other services.

**How we use it:** Single pane of glass for security posture with CIS Benchmark standard enabled.

**Standards enabled:**
- AWS Foundational Security Best Practices
- CIS AWS Foundations Benchmark v1.2.0

**Key metrics:** Security score, failed controls count, findings by severity.

---

## 11. AWS KMS (Key Management Service)

**What it is:** Managed encryption key service. Creates and controls cryptographic keys.

**How we use it:** Customer-managed key encrypts RDS, S3, and DynamoDB data at rest.

**Key rotation:** Automatic annual rotation enabled.

---

## 12. AWS IAM (Identity and Access Management)

**What it is:** Controls who can access what in AWS.

**How we use it:**
- `grc-admin` IAM user for all deployments
- `grc-lambda-execution-role` service role for Lambda
- AWS service-linked role for Config
- MFA enforced on all users

---

## 13. Amazon CloudWatch

**What it is:** Monitoring and observability service for AWS resources.

**How we use it:**
- Metrics for Lambda invocation count, duration, errors
- Log groups for Lambda execution logs
- Alarms for compliance violation notifications

---

## 14. Amazon SNS (Simple Notification Service)

**What it is:** Pub/sub messaging service for notifications.

**How we use it:** Sends email alerts when Lambda detects compliance violations or critical risk score changes.
