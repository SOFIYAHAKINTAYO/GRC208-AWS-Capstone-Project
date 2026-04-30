# Architecture Diagrams
### AWS Integrated GRC Platform | GRC208 Capstone | ICDFA
### 8 Mermaid Diagrams — Render at mermaid.live or in GitHub

---

## Diagram 1: System Overview

```mermaid
graph TB
    User[Internet / End Users] -->|HTTPS| IGW[Internet Gateway]
    IGW --> ALB[Application Load Balancer<br/>Public Subnets]
    ALB --> ECS[ECS Fargate<br/>GRC Dashboard App]
    ECS --> Lambda[AWS Lambda<br/>grc-compliance-monitor]
    Lambda --> Config[AWS Config<br/>Compliance Rules]
    Lambda --> DDB[DynamoDB<br/>Compliance Status]
    Lambda --> S3E[S3 Evidence Bucket]
    Lambda --> RDS[(RDS MySQL<br/>grcdb)]
    Config --> SecHub[Security Hub]
    CloudTrail[CloudTrail<br/>Multi-region] --> S3E
    SNS[SNS Alerts] --> Email[Email Notifications]
    Lambda --> SNS

    subgraph VPC[VPC — 10.0.0.0/16]
        subgraph Public[Public Subnets]
            ALB
            IGW
        end
        subgraph Private[Private Subnets]
            ECS
            Lambda
            RDS
        end
    end

    subgraph NativeServices[AWS Native Services]
        Config
        SecHub
        CloudTrail
        DDB
        S3E
        SNS
    end
```

---

## Diagram 2: VPC Network Topology

```mermaid
graph LR
    Internet([Internet]) --> IGW[Internet Gateway]

    subgraph VPC["VPC (10.0.0.0/16)"]
        IGW --> PubRT[Public Route Table<br/>0.0.0.0/0 → IGW]

        subgraph PubSubnet1["Public Subnet 1a (10.0.1.0/24)"]
            ALB1[ALB Node]
            NAT[NAT Gateway<br/>EIP: 44.193.187.33]
        end

        subgraph PubSubnet2["Public Subnet 2b (10.0.2.0/24)"]
            ALB2[ALB Node]
        end

        PubRT --> PubSubnet1
        PubRT --> PubSubnet2

        NAT --> PrivRT[Private Route Table<br/>0.0.0.0/0 → NAT]

        subgraph PrivSubnet1["Private Subnet 1a (10.0.3.0/24)"]
            ECS[ECS Fargate Task]
            Lambda[Lambda Function]
        end

        subgraph PrivSubnet2["Private Subnet 2b (10.0.4.0/24)"]
            RDS[(RDS MySQL)]
        end

        PrivRT --> PrivSubnet1
        PrivRT --> PrivSubnet2
    end

    ALB1 --> ECS
    ALB2 --> ECS
    Lambda --> RDS
```

---

## Diagram 3: Compliance Automation Data Flow

```mermaid
sequenceDiagram
    participant EB as EventBridge<br/>(Scheduler)
    participant L as Lambda<br/>grc-compliance-monitor
    participant C as AWS Config
    participant RDS as RDS MySQL<br/>grcdb
    participant DDB as DynamoDB
    participant S3 as S3 Evidence Bucket
    participant SNS as SNS

    EB->>L: Trigger every 6 hours
    L->>C: get_compliance_summary()
    C-->>L: ComplianceSummary {score, compliant, non_compliant}
    L->>C: describe_compliance_by_resource(NON_COMPLIANT)
    C-->>L: List of non-compliant resources
    L->>RDS: SELECT active controls
    RDS-->>L: Controls list (22+ controls)
    loop For each control
        L->>L: calculate_control_score()
        L->>DDB: put_item(compliance-status)
        L->>S3: put_object(evidence JSON)
        L->>RDS: UPDATE compliance_status
    end
    L->>S3: Write full compliance report
    alt Violations found
        L->>SNS: publish(violation alert)
        SNS-->>Email: Email notification
    end
    L-->>EB: Return {score, checked, violations}
```

---

## Diagram 4: Database Schema (ERD)

```mermaid
erDiagram
    FRAMEWORKS {
        int id PK
        string name
        string version
        string description
        string category
        timestamp created_at
    }
    CONTROLS {
        int id PK
        int framework_id FK
        string control_id
        string title
        string description
        enum implementation_status
        string aws_service
        boolean evidence_required
        timestamp created_at
    }
    RISKS {
        int id PK
        string title
        string description
        string category
        tinyint probability
        tinyint impact
        tinyint score
        enum level
        enum status
        string owner
        text mitigation
        timestamp created_at
    }
    COMPLIANCE_STATUS {
        int id PK
        int control_id FK
        enum status
        decimal compliance_score
        string evidence_url
        text notes
        timestamp last_checked
        string checked_by
    }
    AUDIT_LOGS {
        int id PK
        string action
        string resource_type
        string resource_id
        string user
        string result
        text details
        string ip_address
        timestamp timestamp
    }
    USERS {
        int id PK
        string username
        string email
        enum role
        boolean is_active
        timestamp created_at
    }

    FRAMEWORKS ||--o{ CONTROLS : "defines"
    CONTROLS ||--o{ COMPLIANCE_STATUS : "has"
    USERS ||--o{ AUDIT_LOGS : "generates"
```

---

## Diagram 5: Security Architecture

```mermaid
graph TB
    subgraph L1["Layer 1: Identity"]
        IAM[IAM Roles & Policies<br/>Least Privilege]
        MFA[MFA Enforcement<br/>All Users]
    end

    subgraph L2["Layer 2: Network"]
        VPC[VPC Isolation]
        SG[Security Groups<br/>Port-level control]
        NACL[Network ACLs<br/>Subnet-level]
        Private[Private Subnets<br/>RDS + Lambda]
    end

    subgraph L3["Layer 3: Data"]
        KMS[AWS KMS<br/>Customer-managed keys]
        S3Enc[S3 SSE-KMS]
        RDSEnc[RDS Encryption]
        DDBEnc[DynamoDB Encryption]
        TLS[TLS 1.2+ in transit]
    end

    subgraph L4["Layer 4: Monitoring"]
        CT[CloudTrail<br/>All API calls]
        Cfg[AWS Config<br/>Resource compliance]
        SH[Security Hub<br/>Findings aggregation]
        CW[CloudWatch<br/>Metrics & alarms]
    end

    subgraph L5["Layer 5: Response"]
        SNS[SNS Alerts<br/>Violations]
        Lambda[Lambda<br/>Auto-remediation]
    end

    L1 --> L2 --> L3 --> L4 --> L5
```

---

## Diagram 6: Deployment Pipeline

```mermaid
flowchart TD
    Start([Start Deployment]) --> Check{AWS CLI<br/>Configured?}
    Check -->|No| Config[Run: aws configure]
    Config --> Check
    Check -->|Yes| Clone[git clone repository]
    Clone --> NetStack[Deploy Network Stack<br/>cloudformation-network-stack.yaml]
    NetStack --> NetWait{CREATE_COMPLETE?}
    NetWait -->|Rollback| FixNet[Check stack events<br/>Fix template]
    FixNet --> NetStack
    NetWait -->|Complete| DBStack[Deploy Database Stack<br/>cloudformation-database-stack.yaml]
    DBStack --> DBWait{CREATE_COMPLETE?}
    DBWait -->|Rollback| FixDB[Fix YAML errors<br/>Check parameters]
    FixDB --> DBStack
    DBWait -->|Complete| CloudTrail[Setup CloudTrail]
    CloudTrail --> Config2[Setup AWS Config]
    Config2 --> SecHub[Enable Security Hub<br/>via Console]
    SecHub --> Lambda[Deploy Lambda Function]
    Lambda --> Tests[Run test_cases.py]
    Tests --> Pass{22/22 Tests Pass?}
    Pass -->|No| Debug[Debug failing tests]
    Debug --> Tests
    Pass -->|Yes| Done([Deployment Complete ✅])
```

---

## Diagram 7: GRC Compliance Monitoring Flow

```mermaid
stateDiagram-v2
    [*] --> Scheduled: EventBridge trigger

    Scheduled --> FetchConfig: Every 6 hours
    FetchConfig --> ScoreControls: Config API returns results
    ScoreControls --> EvaluateEach: For each control

    state EvaluateEach {
        [*] --> CheckService: Identify AWS service
        CheckService --> GetViolations: Filter non-compliant resources
        GetViolations --> CalculateScore: score = 100 - (violations × 10)
        CalculateScore --> DetermineStatus
        DetermineStatus --> Compliant: score = 100
        DetermineStatus --> Partial: 50 ≤ score < 100
        DetermineStatus --> NonCompliant: score < 50
    }

    EvaluateEach --> WriteEvidence: Store to S3
    WriteEvidence --> UpdateDynamo: Update DynamoDB
    UpdateDynamo --> UpdateRDS: Update MySQL
    UpdateRDS --> GenerateReport: Write report to S3

    GenerateReport --> CheckViolations: Any violations?
    CheckViolations --> SendAlert: Yes → SNS
    CheckViolations --> Complete: No violations
    SendAlert --> Complete

    Complete --> [*]: Return summary
```

---

## Diagram 8: Risk Assessment Workflow

```mermaid
flowchart LR
    Identify[Risk Identified] --> Assess[Risk Assessment]

    Assess --> Prob[Probability Score<br/>1=Rare, 5=Almost Certain]
    Assess --> Impact[Impact Score<br/>1=Negligible, 5=Catastrophic]

    Prob --> Score[Risk Score = P × I]
    Impact --> Score

    Score --> Level{Risk Level}
    Level -->|Score 20-25| Critical[🔴 CRITICAL<br/>Immediate action required]
    Level -->|Score 12-19| High[🟠 HIGH<br/>Senior management attention]
    Level -->|Score 6-11| Medium[🟡 MEDIUM<br/>Management responsibility]
    Level -->|Score 1-5| Low[🟢 LOW<br/>Routine monitoring]

    Critical --> Escalate[Escalate to CISO]
    High --> Mitigate[Mitigation plan required]
    Medium --> Monitor[Regular monitoring]
    Low --> Accept[Accept or monitor]

    Escalate --> Track[Track in Risk Register<br/>DynamoDB]
    Mitigate --> Track
    Monitor --> Track
    Accept --> Track

    Track --> Review[Quarterly Review]
    Review --> Assess
```
