# Architecture Design Document
### AWS Integrated GRC Platform | GRC208 Capstone | ICDFA

---

## 1. Executive Summary

The GRC platform uses a multi-tier, serverless-first architecture deployed in AWS us-east-1. The design prioritises security (private subnets, KMS encryption, least-privilege IAM), compliance automation (Lambda + Config pipeline), and cost efficiency (serverless components, free-tier compatible services).

---

## 2. Architecture Overview

```
Internet / End Users
        │ HTTPS
        ▼
Internet Gateway (public)
        │
        ▼
Application Load Balancer ──── Public Subnets (us-east-1a, us-east-1b)
        │                              │
        │                       NAT Gateway (outbound only)
        ▼                              │
ECS Fargate (GRC Dashboard) ◄──────────┘
        │
        ▼
AWS Lambda (grc-compliance-monitor)
   │         │         │
   ▼         ▼         ▼
AWS Config  DynamoDB   S3 Evidence
        │
        ▼
  Security Hub ◄── CloudTrail
        │
        ▼
   SNS Alerts / CloudWatch
```

---

## 3. VPC Design

### Network Topology
- **VPC CIDR:** 10.0.0.0/16
- **Availability Zones:** us-east-1a, us-east-1b
- **Public Subnets:** 10.0.1.0/24 (1a), 10.0.2.0/24 (1b)
- **Private Subnets:** 10.0.3.0/24 (1a), 10.0.4.0/24 (1b)

### Design Decisions

| Decision | Rationale |
|----------|-----------|
| Multi-AZ deployment | High availability for production workloads |
| Private subnets for RDS | Database never directly accessible from internet |
| Private subnets for Lambda | Lambda has no public IP, uses NAT for outbound |
| Single NAT Gateway | Cost optimisation for development environment |
| ALB in public subnets | Terminates TLS, routes to private ECS tasks |

### Security Groups

| Security Group | Inbound | Outbound | Purpose |
|----------------|---------|----------|---------|
| ALB SG | 80, 443 from 0.0.0.0/0 | All to VPC | Public web traffic |
| ECS SG | 8080 from ALB SG | All to VPC | App traffic |
| RDS SG | 3306 from VPC (10.0.0.0/16) | None | Database access |
| Lambda SG | None | All to internet | Lambda outbound |

---

## 4. Database Architecture

### RDS MySQL Configuration
- **Engine:** MySQL 8.0
- **Instance:** db.t3.micro
- **Storage:** 20 GB gp2, encrypted
- **Subnet:** Private subnet group (both AZs)
- **Endpoint:** grc-capstone-db.c4bkek64erin.us-east-1.rds.amazonaws.com

### Schema Design

```sql
frameworks        -- Compliance framework registry
controls          -- Control library (30+ controls)
risks             -- Risk register
compliance_status -- Per-control compliance state
audit_logs        -- Application-level audit trail
users             -- Platform user accounts
```

### DynamoDB Tables
- **grc-compliance-status:** Partition key = controlId, Sort key = timestamp
- **grc-risk-register:** Partition key = riskId, Sort key = assessmentDate

---

## 5. Compliance Automation Pipeline

```
Scheduled EventBridge Rule (every 6 hours)
        │
        ▼
Lambda: grc-compliance-monitor
        │
        ├── Query AWS Config API ──► Get resource compliance status
        │
        ├── Score each control ──► Calculate compliance %
        │
        ├── Write to DynamoDB ──► Update compliance-status table
        │
        ├── Write evidence to S3 ──► Timestamped JSON evidence files
        │
        └── Publish to SNS ──► Alert if violations found
```

### Lambda Environment Variables
| Variable | Value |
|----------|-------|
| DB_HOST | RDS endpoint |
| DB_NAME | grcdb |
| DB_USER | grcadmin |
| DB_PASSWORD | [via Secrets Manager in production] |
| EVIDENCE_BUCKET | grc-capstone-evidence-bucket-[ACCOUNT_ID] |
| COMPLIANCE_TABLE | grc-compliance-status |

---

## 6. Security Architecture

### Defence in Depth Layers

**Layer 1 — Identity:** IAM least privilege, MFA enforcement, no root access
**Layer 2 — Network:** VPC isolation, private subnets, security groups, NACLs
**Layer 3 — Application:** ALB WAF rules, TLS termination, HTTPS only
**Layer 4 — Data:** KMS encryption at rest, TLS in transit, S3 bucket policies
**Layer 5 — Monitoring:** CloudTrail logging, Config rules, Security Hub findings
**Layer 6 — Response:** SNS alerts, CloudWatch alarms, automated remediation

### Encryption Strategy
| Data | At Rest | In Transit |
|------|---------|------------|
| RDS | KMS CMK | TLS 1.2+ |
| S3 | SSE-KMS | HTTPS only |
| DynamoDB | AWS-managed KMS | TLS 1.2+ |
| Lambda env vars | KMS | N/A |

---

## 7. Compliance Monitoring Architecture

```
AWS Resources (VPC, RDS, S3, Lambda, IAM...)
        │ Configuration changes
        ▼
AWS Config Recorder (grc-capstone-recorder)
        │ Config snapshots + changes
        ▼
S3 Delivery Channel (evidence bucket)
        │
        ▼
Security Hub ──── Aggregates findings
        │             from Config Rules
        ▼
CloudWatch Dashboard ──── Compliance score visualization
```

---

## 8. Design Trade-offs

| Trade-off | Decision | Reason |
|-----------|----------|--------|
| Multi-AZ RDS vs single-AZ | Single-AZ | Cost — dev environment |
| NAT Gateway vs NAT Instance | NAT Gateway | Managed, highly available |
| ECS Fargate vs EC2 | Fargate | Serverless, no server management |
| DynamoDB vs RDS for compliance status | DynamoDB | High write throughput, millisecond latency |
| Lambda vs EC2 for compliance monitor | Lambda | Serverless, event-driven, cost-efficient |
| Customer-managed KMS vs AWS-managed | Customer-managed | Audit trail, key rotation control |

---

## 9. Scalability Considerations

- Lambda auto-scales from 0 to 1000 concurrent executions
- DynamoDB on-demand mode — scales automatically
- RDS can be upgraded to Multi-AZ and read replicas without downtime
- ALB auto-scales with traffic
- ECS Fargate auto-scales based on CPU/memory metrics

---

## 10. Disaster Recovery

| Component | RPO | RTO | Strategy |
|-----------|-----|-----|----------|
| RDS | 5 min | 30 min | Automated backups + point-in-time recovery |
| S3 | 0 | Near-instant | 11 nines durability, versioning enabled |
| DynamoDB | Near-0 | Minutes | On-demand backup + point-in-time recovery |
| Lambda | N/A | Seconds | Stateless — redeploys instantly |
| Infrastructure | N/A | 15–30 min | CloudFormation re-deploys entire stack |
