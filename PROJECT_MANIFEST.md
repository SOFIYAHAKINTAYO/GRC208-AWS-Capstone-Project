# Project Manifest
### AWS Integrated GRC Platform | GRC208 Capstone | ICDFA

**Total Files:** 16 | **Total Lines:** 5,602 | **Version:** 1.0 | **Date:** April 2026

---

## File Inventory

### Documentation (6 files)

| File | Lines | Purpose |
|------|-------|---------|
| README.md | ~120 | Project overview, quick start, tech stack |
| DEPLOYMENT_GUIDE.md | ~180 | Phase-by-phase deployment instructions |
| BEST_PRACTICES.md | ~160 | Security and GRC implementation best practices |
| AWS_SERVICES_GUIDE.md | ~200 | Detailed reference for all 14 AWS services |
| architecture_design.md | ~200 | System architecture, design decisions, trade-offs |
| PROJECT_MANIFEST.md | ~60 | This file — complete inventory |

### Infrastructure as Code (2 files)

| File | Lines | Purpose |
|------|-------|---------|
| cloudformation-network-stack.yaml | ~200 | VPC, subnets, IGW, NAT Gateway, security groups |
| cloudformation-database-stack.yaml | ~200 | RDS MySQL, S3, DynamoDB, KMS |

### Application Code (3 files)

| File | Lines | Purpose |
|------|-------|---------|
| lambda_compliance_monitor.py | ~350 | Serverless compliance monitoring function |
| grc-dashboard.jsx | ~280 | React GRC dashboard component |
| grc-dashboard.css | ~220 | Dashboard CSS styling |

### Testing & Data (3 files)

| File | Lines | Purpose |
|------|-------|---------|
| test_cases.py | ~400 | 22 automated test cases (100% passing) |
| sample_data.sql | ~300 | Sample GRC data — frameworks, controls, risks |
| requirements.txt | ~20 | Python package dependencies |

### Automation & Diagrams (2 files)

| File | Lines | Purpose |
|------|-------|---------|
| deploy.sh | ~120 | Automated deployment orchestration script |
| architecture-diagram.md | ~200 | 8 Mermaid architecture diagrams |

---

## Dependency Map

```
cloudformation-network-stack.yaml
    └── Required by: cloudformation-database-stack.yaml
                     (imports subnet IDs and security group IDs)

cloudformation-database-stack.yaml
    └── Required by: lambda_compliance_monitor.py
                     (RDS endpoint, S3 bucket names, DynamoDB tables)

lambda_compliance_monitor.py
    └── Requires: requirements.txt
                  (boto3, pymysql, and other dependencies)

test_cases.py
    └── Validates: lambda_compliance_monitor.py, database schema, framework mapping

deploy.sh
    └── Orchestrates: All above in correct dependency order
```

---

## AWS Resources Deployed

| Resource | Stack | Identifier |
|----------|-------|------------|
| VPC | network | vpc-0c346aac76eb433c1 |
| Public Subnet 1a | network | subnet-07fa8da1adf14b51d |
| Public Subnet 1b | network | subnet-0a5fd2ef26e14744e |
| Private Subnet 1a | network | subnet-0d617b0dc282a1e69 |
| Private Subnet 1b | network | subnet-08a9e1e157546536c |
| RDS SG | network | sg-0a2ef17984817e157 |
| Lambda SG | network | sg-0ecddbcc63c892662 |
| ALB SG | network | sg-006e35fb416b6c122 |
| RDS MySQL | database | grc-capstone-db |
| Evidence S3 | database | grc-capstone-evidence-bucket-644924934918 |
| Reports S3 | database | grc-capstone-compliance-reports-644924934918 |
| DynamoDB compliance | database | grc-compliance-status |
| DynamoDB risk | database | grc-risk-register |
| KMS Key | database | [auto-generated ARN] |
| Lambda | manual | grc-compliance-monitor |
| CloudTrail | manual | grc-capstone-trail |
| Config Recorder | manual | grc-capstone-recorder |
| Security Hub | manual | hub/default |
