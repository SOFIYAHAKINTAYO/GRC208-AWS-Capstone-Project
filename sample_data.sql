-- ============================================================
-- GRC Platform - Sample Data
-- GRC208 Capstone | ICDFA | Instructor: Aminu Idris
-- Database: grcdb
-- ============================================================

-- ── Create Tables ─────────────────────────────────────────

CREATE TABLE IF NOT EXISTS frameworks (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    name        VARCHAR(100) NOT NULL UNIQUE,
    version     VARCHAR(20)  NOT NULL,
    description TEXT,
    category    VARCHAR(50),
    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS controls (
    id                    INT AUTO_INCREMENT PRIMARY KEY,
    framework_id          INT NOT NULL,
    control_id            VARCHAR(50) NOT NULL,
    title                 VARCHAR(200) NOT NULL,
    description           TEXT,
    implementation_status ENUM('not_started','planned','partial','implemented','not_applicable') DEFAULT 'not_started',
    aws_service           VARCHAR(50),
    evidence_required     BOOLEAN DEFAULT TRUE,
    created_at            TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (framework_id) REFERENCES frameworks(id),
    UNIQUE KEY unique_control (framework_id, control_id)
);

CREATE TABLE IF NOT EXISTS risks (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    title           VARCHAR(200) NOT NULL,
    description     TEXT,
    category        VARCHAR(100),
    probability     TINYINT NOT NULL CHECK (probability BETWEEN 1 AND 5),
    impact          TINYINT NOT NULL CHECK (impact BETWEEN 1 AND 5),
    score           TINYINT GENERATED ALWAYS AS (probability * impact) STORED,
    level           ENUM('LOW','MEDIUM','HIGH','CRITICAL') GENERATED ALWAYS AS (
                        CASE
                            WHEN (probability * impact) >= 20 THEN 'CRITICAL'
                            WHEN (probability * impact) >= 12 THEN 'HIGH'
                            WHEN (probability * impact) >= 6  THEN 'MEDIUM'
                            ELSE 'LOW'
                        END) STORED,
    status          ENUM('open','in_progress','mitigated','accepted','closed') DEFAULT 'open',
    owner           VARCHAR(100),
    mitigation      TEXT,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS compliance_status (
    id               INT AUTO_INCREMENT PRIMARY KEY,
    control_id       INT NOT NULL,
    status           ENUM('compliant','partial','non_compliant','not_applicable') NOT NULL,
    compliance_score DECIMAL(5,2) DEFAULT 0.00,
    evidence_url     VARCHAR(500),
    notes            TEXT,
    last_checked     TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    checked_by       VARCHAR(100) DEFAULT 'system',
    FOREIGN KEY (control_id) REFERENCES controls(id),
    INDEX idx_status (status),
    INDEX idx_last_checked (last_checked)
);

CREATE TABLE IF NOT EXISTS audit_logs (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    action        VARCHAR(100) NOT NULL,
    resource_type VARCHAR(100),
    resource_id   VARCHAR(200),
    user          VARCHAR(100) NOT NULL,
    result        VARCHAR(50),
    details       TEXT,
    ip_address    VARCHAR(45),
    timestamp     TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_action (action),
    INDEX idx_user (user),
    INDEX idx_timestamp (timestamp)
);

CREATE TABLE IF NOT EXISTS users (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    username    VARCHAR(100) NOT NULL UNIQUE,
    email       VARCHAR(200) NOT NULL UNIQUE,
    role        ENUM('admin','auditor','risk_manager','viewer') DEFAULT 'viewer',
    is_active   BOOLEAN DEFAULT TRUE,
    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ── Compliance Frameworks ──────────────────────────────────

INSERT INTO frameworks (name, version, description, category) VALUES
('ISO 27001', '2022', 'Information Security Management System - International standard for ISMS', 'Security'),
('NIST CSF', '1.1', 'NIST Cybersecurity Framework - Risk management and security controls', 'Security'),
('PCI DSS', '3.2.1', 'Payment Card Industry Data Security Standard', 'Compliance'),
('HIPAA', '2023', 'Health Insurance Portability and Accountability Act', 'Healthcare'),
('GDPR', '2018', 'General Data Protection Regulation - EU data privacy law', 'Privacy'),
('SOC 2', 'Type II', 'Service Organization Control - Trust service criteria', 'Assurance');

-- ── ISO 27001 Controls ────────────────────────────────────

INSERT INTO controls (framework_id, control_id, title, description, implementation_status, aws_service) VALUES
(1, 'A.5.1.1',  'Information Security Policy',         'Management direction for information security per business requirements', 'implemented', NULL),
(1, 'A.6.1.2',  'Segregation of Duties',               'Conflicting duties segregated to reduce risk of modification or misuse', 'implemented', 'iam'),
(1, 'A.9.1.1',  'Access Control Policy',               'Access control policy established, documented and reviewed', 'implemented', 'iam'),
(1, 'A.9.2.3',  'Management of Privileged Access',     'Allocation and use of privileged access rights restricted and controlled', 'implemented', 'iam'),
(1, 'A.10.1.1', 'Policy on Use of Cryptography',       'Policy on use of cryptographic controls developed and implemented', 'implemented', 'kms'),
(1, 'A.12.3.1', 'Information Backup',                  'Backup copies of information taken and tested regularly', 'implemented', 's3'),
(1, 'A.12.4.1', 'Event Logging',                       'Event logs recording user activities and exceptions produced and kept', 'implemented', 'cloudtrail'),
(1, 'A.12.6.1', 'Management of Technical Vulnerabilities', 'Information about technical vulnerabilities obtained in timely fashion', 'partial', 'config'),
(1, 'A.13.1.1', 'Network Controls',                    'Networks managed and controlled to protect information in systems', 'implemented', 'ec2'),
(1, 'A.18.1.1', 'Identification of Applicable Legislation', 'All relevant legislative/regulatory requirements identified', 'implemented', NULL);

-- ── NIST CSF Controls ─────────────────────────────────────

INSERT INTO controls (framework_id, control_id, title, description, implementation_status, aws_service) VALUES
(2, 'ID.AM-1',  'Physical Device Inventory',       'Physical devices and systems within the organization are inventoried', 'implemented', 'config'),
(2, 'ID.AM-2',  'Software Platform Inventory',     'Software platforms and applications inventoried', 'implemented', 'config'),
(2, 'PR.AC-1',  'Identity and Credential Management', 'Identities and credentials issued, managed, verified, revoked', 'implemented', 'iam'),
(2, 'PR.DS-1',  'Data at Rest Protection',         'Data-at-rest is protected', 'implemented', 'kms'),
(2, 'PR.DS-2',  'Data in Transit Protection',      'Data-in-transit is protected', 'implemented', 'ec2'),
(2, 'DE.CM-1',  'Network Monitoring',              'The network is monitored to detect potential cybersecurity events', 'implemented', 'config'),
(2, 'DE.CM-7',  'Monitoring for Unauthorized Activity', 'Monitoring for unauthorized personnel, connections, devices, software', 'implemented', 'cloudtrail'),
(2, 'RS.RP-1',  'Response Plan Execution',         'Response plan is executed during or after an incident', 'partial', NULL);

-- ── PCI DSS Controls ──────────────────────────────────────

INSERT INTO controls (framework_id, control_id, title, description, implementation_status, aws_service) VALUES
(3, 'PCI-1.1',  'Firewall Configuration Standards', 'Install and maintain a firewall configuration to protect cardholder data', 'implemented', 'ec2'),
(3, 'PCI-2.2',  'System Configuration Standards',  'Develop configuration standards for all system components', 'implemented', 'config'),
(3, 'PCI-3.4',  'Protect Stored Data',             'Render PAN unreadable using strong cryptography', 'implemented', 'kms'),
(3, 'PCI-7.1',  'Restrict Access by Business Need', 'Limit access to system components and cardholder data to those with need', 'implemented', 'iam'),
(3, 'PCI-10.1', 'Implement Audit Trails',           'Implement audit trails to link all access to individual users', 'implemented', 'cloudtrail');

-- ── Sample Risks ──────────────────────────────────────────

INSERT INTO risks (title, description, category, probability, impact, status, owner, mitigation) VALUES
('Unauthorised Access to Production Database',
 'Risk of unauthorised users gaining access to the RDS MySQL database containing sensitive GRC data',
 'Access Control', 3, 5, 'in_progress', 'Security Team',
 'Enforce VPC-only access, implement IAM database authentication, enable RDS encryption, review security groups quarterly'),

('CloudTrail Logging Gaps',
 'Risk that audit logs may not capture all relevant events due to misconfiguration',
 'Audit & Compliance', 2, 4, 'mitigated', 'Cloud Operations',
 'Multi-region trail enabled, log file validation active, S3 bucket policies prevent deletion'),

('S3 Data Exfiltration',
 'Risk of sensitive compliance evidence being exfiltrated from S3 buckets',
 'Data Protection', 2, 5, 'in_progress', 'Security Team',
 'Block public access enabled, bucket policies restrict access to authorised principals, KMS encryption active'),

('IAM Privilege Escalation',
 'Risk of IAM users or roles escalating privileges beyond their intended scope',
 'Identity Management', 3, 4, 'open', 'IAM Administrator',
 'Implement permission boundaries, enable IAM Access Analyzer, review unused permissions monthly'),

('Compliance Framework Drift',
 'Risk that deployed controls no longer satisfy framework requirements after updates',
 'Compliance', 3, 3, 'open', 'Compliance Officer',
 'Subscribe to framework update notifications, schedule quarterly control reviews, maintain control mapping documentation'),

('Lambda Function Injection',
 'Risk of injection attacks via Lambda function environment variables or event inputs',
 'Application Security', 2, 3, 'mitigated', 'Development Team',
 'Input validation implemented, environment variables encrypted with KMS, Lambda execution role uses least privilege');

-- ── Initial Compliance Status ─────────────────────────────

INSERT INTO compliance_status (control_id, status, compliance_score, evidence_url, checked_by) VALUES
(1, 'compliant',     100.00, 's3://grc-evidence/policies/info-sec-policy.pdf', 'manual-review'),
(2, 'compliant',     100.00, 's3://grc-evidence/iam/segregation-evidence.json', 'lambda-monitor'),
(3, 'compliant',     100.00, 's3://grc-evidence/iam/access-control-policy.json', 'lambda-monitor'),
(4, 'compliant',     95.00,  's3://grc-evidence/iam/privileged-access-review.json', 'lambda-monitor'),
(5, 'compliant',     100.00, 's3://grc-evidence/kms/cryptography-policy.json', 'lambda-monitor'),
(6, 'compliant',     100.00, 's3://grc-evidence/s3/backup-verification.json', 'lambda-monitor'),
(7, 'compliant',     100.00, 's3://grc-evidence/cloudtrail/logging-status.json', 'lambda-monitor'),
(8, 'partial',       70.00,  's3://grc-evidence/config/vulnerability-scan.json', 'lambda-monitor'),
(9, 'compliant',     100.00, 's3://grc-evidence/vpc/network-controls.json', 'lambda-monitor'),
(10,'compliant',     90.00,  's3://grc-evidence/compliance/legislation-register.json', 'manual-review');

-- ── Sample Users ──────────────────────────────────────────

INSERT INTO users (username, email, role) VALUES
('aminu.idris',   'aminu@icdfa.org',          'admin'),
('grc.admin',     'grc-admin@icdfa.org',       'admin'),
('auditor1',      'auditor1@icdfa.org',         'auditor'),
('risk.manager',  'risk.manager@icdfa.org',     'risk_manager'),
('viewer1',       'viewer1@icdfa.org',           'viewer');

-- ── Sample Audit Logs ─────────────────────────────────────

INSERT INTO audit_logs (action, resource_type, resource_id, user, result, details) VALUES
('compliance_check', 'control', 'A.9.1.1', 'lambda-monitor', 'compliant', 'Automated compliance check passed'),
('risk_assessment',  'risk',    'RISK-001', 'risk.manager',   'completed', 'Risk score updated to 12 (HIGH)'),
('evidence_upload',  'control', 'A.12.4.1', 'auditor1',       'success',   'CloudTrail evidence uploaded to S3'),
('user_login',       'session', 'sess-001', 'aminu.idris',    'success',   'Admin login from 10.0.1.10'),
('report_generate',  'report',  'RPT-2026', 'grc.admin',      'success',   'Monthly compliance report generated');

-- ── Verify Data ───────────────────────────────────────────

SELECT 'Frameworks loaded:' AS info, COUNT(*) AS count FROM frameworks
UNION ALL
SELECT 'Controls loaded:', COUNT(*) FROM controls
UNION ALL
SELECT 'Risks loaded:', COUNT(*) FROM risks
UNION ALL
SELECT 'Compliance records:', COUNT(*) FROM compliance_status
UNION ALL
SELECT 'Users loaded:', COUNT(*) FROM users
UNION ALL
SELECT 'Audit logs:', COUNT(*) FROM audit_logs;
