# AWS Integrated GRC Platform
### GRC208 Capstone Project — International Cybersecurity and Digital Forensics Academy (ICDFA)

> **Instructor:** Aminu Idris — AMCPN Founder | AWS Security Specialist
> **Course:** GRC208 — Governance, Risk & Compliance
> **AWS Region:** us-east-1 (N. Virginia)
> **Status:** Production-Ready | All 22 Tests Passing

---

## Overview

The AWS Integrated GRC Platform is a comprehensive, enterprise-grade Governance, Risk, and Compliance solution built entirely on Amazon Web Services. This capstone project demonstrates how to design, deploy, and operate a production-ready GRC platform using AWS native services, Infrastructure as Code, and automated compliance monitoring.

---

## Key Features

### Governance Module
- Framework management (ISO 27001, NIST CSF, PCI DSS, HIPAA, GDPR, SOC 2)
- Control library with 30+ pre-configured controls
- Policy management and role-based access control (RBAC)

### Risk Management Module
- Risk identification and assessment workflows
- Risk scoring matrix (Probability × Impact)
- Risk register with mitigation strategy tracking

### Compliance Module
- Continuous compliance monitoring via AWS Config
- Automated compliance checks via Lambda
- Control-to-framework mapping and reporting

### Audit & Evidence Module
- Centralised evidence repository (Amazon S3)
- Complete API audit trail (AWS CloudTrail)
- Assessment evidence collection and audit report generation

---

## Technology Stack

| Component | Technology | Purpose |
|-----------|------------|---------|
| Infrastructure | AWS CloudFormation | Infrastructure as Code |
| Compute | AWS Lambda, ECS Fargate | Application and automation |
| Database | Amazon RDS MySQL 8.0 | Relational GRC data |
| Storage | Amazon S3 | Evidence and compliance reports |
| NoSQL | Amazon DynamoDB | Compliance status and risk data |
| Encryption | AWS KMS | Data encryption at rest |
| Compliance | AWS Config, Security Hub | Continuous compliance monitoring |
| Audit | AWS CloudTrail | API activity logging |
| Networking | VPC, ALB, NAT Gateway | Network infrastructure |
| Automation | Python 3.11, Lambda | Compliance automation |

---

## Project Structure

```
grc-capstone-project/
├── README.md                           # This file
├── DEPLOYMENT_GUIDE.md                 # Step-by-step deployment
├── BEST_PRACTICES.md                   # Security and GRC best practices
├── AWS_SERVICES_GUIDE.md               # AWS services reference
├── architecture_design.md             # Architecture documentation
├── architecture-diagram.md            # Mermaid architecture diagrams
├── PROJECT_MANIFEST.md                # File inventory
├── cloudformation-network-stack.yaml  # VPC, subnets, gateways
├── cloudformation-database-stack.yaml # RDS, S3, DynamoDB, KMS
├── lambda_compliance_monitor.py       # Compliance monitoring function
├── grc-dashboard.jsx                  # React dashboard component
├── grc-dashboard.css                  # Dashboard styling
├── test_cases.py                      # 22 automated test cases
├── sample_data.sql                    # Sample GRC data
├── requirements.txt                   # Python dependencies
└── deploy.sh                          # Automated deployment script
```

---

## Quick Start

### Prerequisites
- AWS Account with appropriate permissions (or AWS Academy Learner Lab)
- AWS CLI v2 installed and configured
- Python 3.8+
- Git

### Installation

```bash
# Clone the repository
git clone https://github.com/icdfa/GRC208-AWS-Capstone-Project.git
cd GRC208-AWS-Capstone-Project

# Install Python dependencies
pip install -r requirements.txt

# Configure AWS credentials
aws configure

# Deploy everything automatically
./deploy.sh
```

### Manual Deployment Order
1. Deploy network stack first
2. Deploy database stack second
3. Set up CloudTrail, Config, Security Hub
4. Deploy Lambda function
5. Load sample data
6. Run test suite

---

## Compliance Frameworks Supported

| Framework | Version | Description |
|-----------|---------|-------------|
| ISO 27001 | 2022 | Information Security Management System |
| NIST CSF | 1.1 | Cybersecurity Framework |
| PCI DSS | 3.2.1 | Payment Card Industry Data Security Standard |
| HIPAA | Current | Health Insurance Portability and Accountability Act |
| GDPR | 2018 | General Data Protection Regulation |
| SOC 2 | Current | Service Organization Control Framework |

---

## AWS Services Deployed

VPC, RDS MySQL, S3 (×2), DynamoDB (×2), Lambda, CloudFormation (×2), AWS Config, CloudTrail, Security Hub, KMS, IAM, CloudWatch, SNS

---

## Test Results

```
Ran 22 tests in 0.001s
OK
```

---

## Support Resources

- [AWS Documentation](https://docs.aws.amazon.com/)
- [AWS CloudFormation Docs](https://docs.aws.amazon.com/cloudformation/)
- [AWS Lambda Docs](https://docs.aws.amazon.com/lambda/)
- Instructor: Aminu Idris — ICDFA
