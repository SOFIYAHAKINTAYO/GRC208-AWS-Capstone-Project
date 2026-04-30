# GRC Platform — AWS & Security Best Practices
### GRC208 Capstone | ICDFA

---

## 1. Identity & Access Management (IAM)

### Principle of Least Privilege
- Never use the root account for day-to-day operations
- Create dedicated IAM users with only required permissions
- Use IAM roles for service-to-service communication
- Review and rotate access keys regularly (every 90 days)

### MFA Enforcement
- Enable MFA on all IAM users, especially privileged accounts
- Use virtual MFA (Google Authenticator, Authy) or hardware tokens
- MFA is a mandatory GRC control for this project

### Role-Based Access Control (RBAC)
- Assign permissions via IAM groups, not directly to users
- Use AWS managed policies where possible
- Create custom policies only when managed policies are insufficient

---

## 2. Network Security

### VPC Design
- Always deploy sensitive resources (databases, Lambda) in private subnets
- Use public subnets only for load balancers and NAT gateways
- Implement network ACLs as a secondary defence layer
- Enable VPC Flow Logs for network traffic monitoring

### Security Groups
- Apply the principle of least privilege to all security group rules
- Never use 0.0.0.0/0 as an inbound source except for public-facing ALBs
- Use specific CIDR blocks or security group references as sources
- Regularly audit and remove unused security group rules

### Encryption in Transit
- Enforce HTTPS/TLS 1.2+ for all communications
- Use ACM certificates for ALB HTTPS termination
- Enable SSL/TLS on RDS connections

---

## 3. Data Protection

### Encryption at Rest
- Enable KMS encryption for all RDS instances
- Enable server-side encryption (SSE-KMS) for all S3 buckets
- Enable DynamoDB encryption using AWS-managed or customer-managed keys
- Never store sensitive data unencrypted

### S3 Security
- Block all public access on all S3 buckets
- Enable S3 versioning for evidence buckets
- Implement S3 lifecycle policies to manage storage costs
- Use S3 bucket policies to restrict access to specific principals

### Database Security
- Deploy RDS in private subnets — never publicly accessible
- Use strong, unique passwords (minimum 16 characters)
- Enable automated backups and point-in-time recovery
- Use IAM authentication for database access where possible

---

## 4. Compliance Monitoring

### AWS Config Rules
- Enable all relevant Config managed rules for your compliance framework
- Create custom Config rules for organisation-specific requirements
- Set up Config conformance packs for framework-aligned rule sets
- Monitor Config compliance score and remediate violations promptly

### Continuous Monitoring
- Review Security Hub findings daily during active deployment
- Set up CloudWatch alarms for critical Config rule violations
- Use SNS notifications to alert the team on compliance violations
- Document all compliance exceptions with business justification

---

## 5. Audit Logging

### CloudTrail Best Practices
- Always enable a multi-region trail — single-region trails miss global events
- Enable log file validation to detect log tampering
- Store CloudTrail logs in a dedicated, locked-down S3 bucket
- Set a log retention policy (minimum 90 days for compliance)

### Log Management
- Never modify or delete CloudTrail logs
- Implement S3 Object Lock for immutable audit logs
- Set up CloudWatch Logs integration for real-time log analysis
- Archive logs to S3 Glacier after 90 days to reduce costs

---

## 6. Infrastructure as Code (IaC)

### CloudFormation Best Practices
- Use parameters for all environment-specific values
- Never hardcode passwords or secrets in templates
- Use AWS Secrets Manager or SSM Parameter Store for secrets
- Test templates in a development environment before production
- Use change sets to preview changes before applying them
- Tag all resources consistently for cost allocation and governance

### Version Control
- Store all IaC templates in Git with meaningful commit messages
- Use pull requests and code review for template changes
- Tag releases to match deployment versions
- Never push credentials or secrets to version control

---

## 7. Cost Management

### Cost Controls
- Set billing alerts before deploying any resources
- Stop RDS instances when not in use (saves ~$15-20 over 2 weeks)
- Delete NAT Gateways when not needed (saves ~$10-15)
- Release unused Elastic IP addresses immediately
- Use AWS Cost Explorer to monitor spending weekly

### Resource Tagging
Apply these tags to all resources:
```
Project: grc-capstone
Environment: dev | staging | prod
Owner: [your-name]
Course: GRC208
CostCenter: ICDFA
```

---

## 8. GRC-Specific Best Practices

### Evidence Collection
- Collect evidence at the time of compliance activities — not retrospectively
- Store evidence in immutable S3 buckets with versioning enabled
- Include timestamps, actor identity, and action description in evidence
- Cross-reference evidence to specific control requirements

### Risk Management
- Review the risk register at least monthly
- Escalate HIGH and CRITICAL risks to management immediately
- Document risk acceptance decisions with business owner sign-off
- Test mitigation controls after implementation

### Framework Mapping
- Map every technical control to at least one compliance requirement
- Avoid creating controls that don't map to a framework requirement
- Document the mapping rationale for audit purposes
- Review mappings annually or when frameworks are updated
