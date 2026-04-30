"""
GRC Platform - Compliance Monitor Lambda Function
GRC208 Capstone | ICDFA | Instructor: Aminu Idris

This Lambda function performs automated compliance monitoring by:
1. Querying AWS Config for resource compliance status
2. Scoring controls against framework requirements
3. Updating DynamoDB with compliance results
4. Writing evidence files to S3
5. Publishing SNS alerts for violations
"""

import json
import os
import boto3
import pymysql
import logging
from datetime import datetime, timezone
from typing import Dict, List, Any, Optional

# ── Logging ────────────────────────────────────────────
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

# ── Environment Variables ──────────────────────────────
DB_HOST     = os.environ.get('DB_HOST', '')
DB_NAME     = os.environ.get('DB_NAME', 'grcdb')
DB_USER     = os.environ.get('DB_USER', 'grcadmin')
DB_PASSWORD = os.environ.get('DB_PASSWORD', '')
EVIDENCE_BUCKET   = os.environ.get('EVIDENCE_BUCKET', '')
REPORTS_BUCKET    = os.environ.get('REPORTS_BUCKET', '')
COMPLIANCE_TABLE  = os.environ.get('COMPLIANCE_TABLE', 'grc-capstone-compliance-status')
RISK_TABLE        = os.environ.get('RISK_TABLE', 'grc-capstone-risk-register')
SNS_TOPIC_ARN     = os.environ.get('SNS_TOPIC_ARN', '')
AWS_REGION        = os.environ.get('AWS_DEFAULT_REGION', 'us-east-1')

# ── AWS Clients ────────────────────────────────────────
config_client   = boto3.client('config', region_name=AWS_REGION)
dynamodb        = boto3.resource('dynamodb', region_name=AWS_REGION)
s3_client       = boto3.client('s3', region_name=AWS_REGION)
sns_client      = boto3.client('sns', region_name=AWS_REGION)


# ══════════════════════════════════════════════════════
# DATABASE HELPERS
# ══════════════════════════════════════════════════════

def get_db_connection() -> Optional[pymysql.Connection]:
    """Establish connection to RDS MySQL."""
    try:
        conn = pymysql.connect(
            host=DB_HOST,
            user=DB_USER,
            password=DB_PASSWORD,
            database=DB_NAME,
            connect_timeout=10,
            cursorclass=pymysql.cursors.DictCursor
        )
        logger.info("Database connection established")
        return conn
    except Exception as e:
        logger.error(f"Database connection failed: {e}")
        return None


def get_active_controls(conn: pymysql.Connection) -> List[Dict]:
    """Retrieve all active controls from the database."""
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT c.id, c.control_id, c.title, c.description,
                       c.implementation_status, c.aws_service,
                       f.name as framework_name, f.version as framework_version
                FROM controls c
                JOIN frameworks f ON c.framework_id = f.id
                WHERE c.implementation_status IN ('implemented', 'partial')
                ORDER BY f.name, c.control_id
            """)
            controls = cursor.fetchall()
            logger.info(f"Retrieved {len(controls)} active controls")
            return controls
    except Exception as e:
        logger.error(f"Failed to retrieve controls: {e}")
        return []


def update_compliance_record(conn: pymysql.Connection, control_id: int,
                              status: str, score: float, evidence_url: str):
    """Update compliance status in RDS."""
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                INSERT INTO compliance_status
                    (control_id, status, compliance_score, evidence_url,
                     last_checked, checked_by)
                VALUES (%s, %s, %s, %s, %s, 'lambda-monitor')
                ON DUPLICATE KEY UPDATE
                    status = VALUES(status),
                    compliance_score = VALUES(compliance_score),
                    evidence_url = VALUES(evidence_url),
                    last_checked = VALUES(last_checked)
            """, (control_id, status, score, evidence_url, datetime.now()))
        conn.commit()
    except Exception as e:
        logger.error(f"Failed to update compliance record: {e}")
        conn.rollback()


# ══════════════════════════════════════════════════════
# AWS CONFIG INTEGRATION
# ══════════════════════════════════════════════════════

def get_config_compliance_summary() -> Dict[str, Any]:
    """Get overall compliance summary from AWS Config."""
    try:
        response = config_client.get_compliance_summary_by_config_rule()
        compliant     = response['ComplianceSummary'].get('CompliantResourceCount', {}).get('CappedCount', 0)
        non_compliant = response['ComplianceSummary'].get('NonCompliantResourceCount', {}).get('CappedCount', 0)
        total = compliant + non_compliant
        score = (compliant / total * 100) if total > 0 else 0
        return {
            'compliant': compliant,
            'non_compliant': non_compliant,
            'total': total,
            'score': round(score, 2),
            'timestamp': datetime.now(timezone.utc).isoformat()
        }
    except Exception as e:
        logger.error(f"Failed to get Config compliance summary: {e}")
        return {'compliant': 0, 'non_compliant': 0, 'total': 0, 'score': 0.0,
                'timestamp': datetime.now(timezone.utc).isoformat()}


def get_non_compliant_resources() -> List[Dict]:
    """Get list of non-compliant resources from AWS Config."""
    non_compliant = []
    try:
        paginator = config_client.get_paginator('describe_compliance_by_resource')
        for page in paginator.paginate(ComplianceTypes=['NON_COMPLIANT']):
            for resource in page.get('ComplianceByResources', []):
                non_compliant.append({
                    'resource_type': resource.get('ResourceType'),
                    'resource_id':   resource.get('ResourceId'),
                    'compliance':    resource.get('Compliance', {}).get('ComplianceType'),
                })
        logger.info(f"Found {len(non_compliant)} non-compliant resources")
    except Exception as e:
        logger.error(f"Failed to retrieve non-compliant resources: {e}")
    return non_compliant


# ══════════════════════════════════════════════════════
# COMPLIANCE SCORING
# ══════════════════════════════════════════════════════

def calculate_control_compliance_score(control: Dict, config_summary: Dict,
                                        non_compliant_resources: List[Dict]) -> Dict[str, Any]:
    """
    Calculate compliance score for a single control.
    Maps AWS service resource types to control compliance.
    """
    aws_service = control.get('aws_service', '').lower()
    status      = 'compliant'
    score       = 100.0
    findings    = []

    service_resource_map = {
        'iam':        ['AWS::IAM::User', 'AWS::IAM::Role', 'AWS::IAM::Policy'],
        's3':         ['AWS::S3::Bucket'],
        'rds':        ['AWS::RDS::DBInstance'],
        'ec2':        ['AWS::EC2::Instance', 'AWS::EC2::SecurityGroup'],
        'cloudtrail': ['AWS::CloudTrail::Trail'],
        'config':     ['AWS::Config::ConfigRule'],
        'lambda':     ['AWS::Lambda::Function'],
        'dynamodb':   ['AWS::DynamoDB::Table'],
        'kms':        ['AWS::KMS::Key'],
    }

    relevant_types = service_resource_map.get(aws_service, [])
    violations = [r for r in non_compliant_resources
                  if r.get('resource_type') in relevant_types]

    if violations:
        violation_count = len(violations)
        score = max(0.0, 100.0 - (violation_count * 10))
        status = 'non_compliant' if score < 50 else 'partial'
        findings = [f"Non-compliant resource: {v['resource_type']} / {v['resource_id']}"
                    for v in violations[:5]]

    return {
        'control_id':    control['id'],
        'control_ref':   control['control_id'],
        'framework':     control['framework_name'],
        'status':        status,
        'score':         round(score, 2),
        'findings':      findings,
        'checked_at':    datetime.now(timezone.utc).isoformat(),
        'config_score':  config_summary.get('score', 0),
    }


# ══════════════════════════════════════════════════════
# EVIDENCE STORAGE
# ══════════════════════════════════════════════════════

def write_evidence_to_s3(evidence: Dict, control_ref: str) -> str:
    """Write compliance evidence JSON to S3 evidence bucket."""
    if not EVIDENCE_BUCKET:
        return ''
    try:
        timestamp  = datetime.now(timezone.utc).strftime('%Y/%m/%d')
        key        = f"compliance-evidence/{timestamp}/{control_ref}-{datetime.now().strftime('%H%M%S')}.json"
        s3_client.put_object(
            Bucket=EVIDENCE_BUCKET,
            Key=key,
            Body=json.dumps(evidence, indent=2, default=str),
            ContentType='application/json',
            Metadata={
                'control-ref': control_ref,
                'checked-by':  'grc-compliance-monitor',
                'timestamp':   datetime.now(timezone.utc).isoformat(),
            }
        )
        url = f"s3://{EVIDENCE_BUCKET}/{key}"
        logger.info(f"Evidence written to {url}")
        return url
    except Exception as e:
        logger.error(f"Failed to write evidence to S3: {e}")
        return ''


def write_compliance_report(report: Dict) -> str:
    """Write full compliance report to S3 reports bucket."""
    if not REPORTS_BUCKET:
        return ''
    try:
        timestamp = datetime.now(timezone.utc).strftime('%Y-%m-%d-%H%M%S')
        key       = f"reports/{timestamp}-compliance-report.json"
        s3_client.put_object(
            Bucket=REPORTS_BUCKET,
            Key=key,
            Body=json.dumps(report, indent=2, default=str),
            ContentType='application/json'
        )
        return f"s3://{REPORTS_BUCKET}/{key}"
    except Exception as e:
        logger.error(f"Failed to write compliance report: {e}")
        return ''


# ══════════════════════════════════════════════════════
# DYNAMODB UPDATES
# ══════════════════════════════════════════════════════

def update_dynamodb_compliance(result: Dict):
    """Update compliance status in DynamoDB."""
    try:
        table = dynamodb.Table(COMPLIANCE_TABLE)
        table.put_item(Item={
            'controlId':   result['control_ref'],
            'timestamp':   result['checked_at'],
            'status':      result['status'],
            'score':       str(result['score']),
            'framework':   result['framework'],
            'findings':    result.get('findings', []),
            'configScore': str(result.get('config_score', 0)),
            'ttl':         int(datetime.now(timezone.utc).timestamp()) + (90 * 86400),
        })
    except Exception as e:
        logger.error(f"Failed to update DynamoDB: {e}")


# ══════════════════════════════════════════════════════
# ALERTING
# ══════════════════════════════════════════════════════

def send_violation_alert(violations: List[Dict]):
    """Send SNS alert for compliance violations."""
    if not SNS_TOPIC_ARN or not violations:
        return
    try:
        summary = f"GRC Compliance Alert: {len(violations)} control(s) non-compliant\n\n"
        for v in violations[:10]:
            summary += f"• {v['framework']} — {v['control_ref']}: Score {v['score']}%\n"
        sns_client.publish(
            TopicArn=SNS_TOPIC_ARN,
            Subject=f"[GRC Alert] {len(violations)} Compliance Violations Detected",
            Message=summary
        )
        logger.info(f"Sent SNS alert for {len(violations)} violations")
    except Exception as e:
        logger.error(f"Failed to send SNS alert: {e}")


# ══════════════════════════════════════════════════════
# MAIN HANDLER
# ══════════════════════════════════════════════════════

def lambda_handler(event: Dict, context: Any) -> Dict:
    """
    Main Lambda entry point.

    Supports both scheduled invocation (EventBridge) and manual invocation.
    Returns a summary of compliance check results.
    """
    logger.info(f"Compliance monitor invoked. Event: {json.dumps(event, default=str)}")
    start_time = datetime.now(timezone.utc)

    results = {
        'invocation_time': start_time.isoformat(),
        'controls_checked': 0,
        'compliant':        0,
        'partial':          0,
        'non_compliant':    0,
        'overall_score':    0.0,
        'violations':       [],
        'report_url':       '',
        'status':           'success',
        'errors':           []
    }

    # Step 1: Get AWS Config compliance summary
    logger.info("Step 1: Fetching AWS Config compliance summary...")
    config_summary = get_config_compliance_summary()
    logger.info(f"Config score: {config_summary['score']}%")

    # Step 2: Get non-compliant resources
    logger.info("Step 2: Fetching non-compliant resources...")
    non_compliant_resources = get_non_compliant_resources()

    # Step 3: Connect to database and get controls
    logger.info("Step 3: Connecting to database...")
    conn = get_db_connection()
    controls = []
    if conn:
        controls = get_active_controls(conn)
    else:
        logger.warning("Database unavailable — running Config-only checks")
        results['errors'].append('Database connection failed — partial results only')

    # Step 4: Score each control
    logger.info(f"Step 4: Scoring {len(controls)} controls...")
    all_results = []

    for control in controls:
        try:
            result = calculate_control_compliance_score(
                control, config_summary, non_compliant_resources)

            evidence = {**result, 'config_summary': config_summary,
                        'non_compliant_resources': non_compliant_resources[:20]}
            result['evidence_url'] = write_evidence_to_s3(evidence, result['control_ref'])

            # Update DynamoDB
            update_dynamodb_compliance(result)

            # Update RDS if connected
            if conn:
                update_compliance_record(
                    conn, control['id'], result['status'],
                    result['score'], result['evidence_url'])

            # Tally results
            results['controls_checked'] += 1
            if result['status'] == 'compliant':
                results['compliant'] += 1
            elif result['status'] == 'partial':
                results['partial'] += 1
            else:
                results['non_compliant'] += 1
                results['violations'].append({
                    'control_ref': result['control_ref'],
                    'framework':   result['framework'],
                    'score':       result['score'],
                    'findings':    result['findings']
                })

            all_results.append(result)

        except Exception as e:
            logger.error(f"Error processing control {control.get('control_id')}: {e}")
            results['errors'].append(str(e))

    # Step 5: Calculate overall score
    if results['controls_checked'] > 0:
        results['overall_score'] = round(
            results['compliant'] / results['controls_checked'] * 100, 2)

    # Step 6: Write compliance report
    logger.info("Step 6: Writing compliance report to S3...")
    report = {
        'report_metadata': {
            'generated_at':     start_time.isoformat(),
            'generated_by':     'grc-compliance-monitor',
            'aws_account':      boto3.client('sts').get_caller_identity()['Account'],
            'aws_region':       AWS_REGION,
        },
        'summary':  results,
        'controls': all_results,
        'config_summary': config_summary,
    }
    results['report_url'] = write_compliance_report(report)

    # Step 7: Send alerts for violations
    if results['violations']:
        logger.info(f"Step 7: Sending alerts for {len(results['violations'])} violations...")
        send_violation_alert(results['violations'])

    # Step 8: Close database connection
    if conn:
        conn.close()

    duration = (datetime.now(timezone.utc) - start_time).total_seconds()
    results['duration_seconds'] = round(duration, 2)
    logger.info(f"Compliance check complete in {duration:.2f}s. "
                f"Score: {results['overall_score']}% | "
                f"Checked: {results['controls_checked']} | "
                f"Violations: {results['non_compliant']}")

    return {
        'statusCode': 200,
        'body': json.dumps(results, default=str)
    }
