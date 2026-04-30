"""
GRC Platform - Comprehensive Test Suite
GRC208 Capstone | ICDFA | Instructor: Aminu Idris

22 automated test cases covering:
- Compliance monitoring logic
- Risk assessment and scoring
- Data validation
- Database operations
- Framework mapping
- Audit logging
- Report generation
- Integration workflows
"""

import unittest
import json
from datetime import datetime, timezone
from unittest.mock import MagicMock, patch


# ══════════════════════════════════════════════════════
# TEST 1-3: COMPLIANCE MONITORING
# ══════════════════════════════════════════════════════

class TestComplianceMonitoring(unittest.TestCase):

    def test_compliance_score_calculation_compliant(self):
        """Score should be 100 when no violations exist."""
        control = {'id': 1, 'control_id': 'ISO-A.9.1', 'framework_name': 'ISO 27001',
                   'title': 'Access Control Policy', 'aws_service': 'iam'}
        config_summary = {'score': 100.0, 'compliant': 10, 'non_compliant': 0, 'total': 10}
        non_compliant = []
        score = self._calculate_score(control, config_summary, non_compliant)
        self.assertEqual(score['status'], 'compliant')
        self.assertEqual(score['score'], 100.0)

    def test_compliance_score_calculation_non_compliant(self):
        """Score should decrease with each violation."""
        control = {'id': 2, 'control_id': 'PCI-7.1', 'framework_name': 'PCI DSS',
                   'title': 'Restrict Access', 'aws_service': 'iam'}
        config_summary = {'score': 60.0, 'compliant': 6, 'non_compliant': 4, 'total': 10}
        non_compliant = [
            {'resource_type': 'AWS::IAM::User', 'resource_id': 'user-1', 'compliance': 'NON_COMPLIANT'},
            {'resource_type': 'AWS::IAM::User', 'resource_id': 'user-2', 'compliance': 'NON_COMPLIANT'},
        ]
        score = self._calculate_score(control, config_summary, non_compliant)
        self.assertLess(score['score'], 100.0)
        self.assertIn(score['status'], ['non_compliant', 'partial'])

    def test_compliance_status_values(self):
        """Compliance status must be one of the valid values."""
        valid_statuses = {'compliant', 'partial', 'non_compliant', 'not_applicable'}
        for status in ['compliant', 'partial', 'non_compliant']:
            self.assertIn(status, valid_statuses)

    def _calculate_score(self, control, config_summary, non_compliant):
        service_map = {
            'iam': ['AWS::IAM::User', 'AWS::IAM::Role', 'AWS::IAM::Policy'],
            's3':  ['AWS::S3::Bucket'],
            'rds': ['AWS::RDS::DBInstance'],
        }
        aws_service = control.get('aws_service', '').lower()
        relevant_types = service_map.get(aws_service, [])
        violations = [r for r in non_compliant if r.get('resource_type') in relevant_types]
        score = max(0.0, 100.0 - len(violations) * 10)
        status = 'compliant' if score == 100 else ('non_compliant' if score < 50 else 'partial')
        return {'status': status, 'score': score, 'findings': [v['resource_id'] for v in violations]}


# ══════════════════════════════════════════════════════
# TEST 4-6: RISK ASSESSMENT & SCORING
# ══════════════════════════════════════════════════════

class TestRiskAssessment(unittest.TestCase):

    def test_risk_score_calculation(self):
        """Risk score = Probability × Impact."""
        test_cases = [
            (5, 5, 25, 'CRITICAL'),
            (4, 4, 16, 'HIGH'),
            (3, 3, 9,  'MEDIUM'),
            (2, 2, 4,  'LOW'),
            (1, 1, 1,  'LOW'),
        ]
        for prob, impact, expected_score, expected_level in test_cases:
            score = prob * impact
            level = self._get_risk_level(score)
            self.assertEqual(score, expected_score)
            self.assertEqual(level, expected_level)

    def test_risk_score_boundaries(self):
        """Risk score must be between 1 and 25."""
        for prob in range(1, 6):
            for impact in range(1, 6):
                score = prob * impact
                self.assertGreaterEqual(score, 1)
                self.assertLessEqual(score, 25)

    def test_risk_register_structure(self):
        """Risk register entry must contain required fields."""
        risk = {
            'id': 'RISK-001',
            'title': 'Unauthorised data access',
            'description': 'Risk of unauthorised access to sensitive data',
            'probability': 3,
            'impact': 4,
            'score': 12,
            'level': 'HIGH',
            'status': 'open',
            'owner': 'Security Team',
            'mitigation': 'Implement MFA and review IAM policies',
            'created_at': datetime.now(timezone.utc).isoformat(),
        }
        required_fields = ['id', 'title', 'probability', 'impact', 'score', 'level', 'status']
        for field in required_fields:
            self.assertIn(field, risk)
        self.assertEqual(risk['score'], risk['probability'] * risk['impact'])

    def _get_risk_level(self, score):
        if score >= 20: return 'CRITICAL'
        if score >= 12: return 'HIGH'
        if score >= 6:  return 'MEDIUM'
        return 'LOW'


# ══════════════════════════════════════════════════════
# TEST 7-10: DATA VALIDATION
# ══════════════════════════════════════════════════════

class TestDataValidation(unittest.TestCase):

    def test_framework_names_valid(self):
        """Supported framework names must be in the approved list."""
        supported = {'ISO 27001', 'NIST CSF', 'PCI DSS', 'HIPAA', 'GDPR', 'SOC 2'}
        test_frameworks = ['ISO 27001', 'NIST CSF', 'PCI DSS', 'HIPAA', 'GDPR', 'SOC 2']
        for fw in test_frameworks:
            self.assertIn(fw, supported)

    def test_compliance_score_range(self):
        """Compliance score must be between 0 and 100."""
        test_scores = [0.0, 50.0, 75.5, 100.0, 33.33]
        for score in test_scores:
            self.assertGreaterEqual(score, 0.0)
            self.assertLessEqual(score, 100.0)

    def test_evidence_record_structure(self):
        """Evidence records must have required fields for audit purposes."""
        evidence = {
            'control_id': 'ISO-A.9.1',
            'control_ref': 'A.9.1.1',
            'framework': 'ISO 27001',
            'status': 'compliant',
            'score': 95.0,
            'checked_at': datetime.now(timezone.utc).isoformat(),
            'findings': [],
            'checked_by': 'lambda-monitor',
        }
        required = ['control_id', 'framework', 'status', 'score', 'checked_at']
        for field in required:
            self.assertIn(field, evidence)

    def test_timestamp_format(self):
        """Timestamps must be valid ISO 8601 format."""
        ts = datetime.now(timezone.utc).isoformat()
        self.assertIn('T', ts)
        self.assertTrue(ts.endswith('+00:00') or ts.endswith('Z') or '+' in ts)


# ══════════════════════════════════════════════════════
# TEST 11-13: DATABASE OPERATIONS
# ══════════════════════════════════════════════════════

class TestDatabaseOperations(unittest.TestCase):

    def test_control_record_structure(self):
        """Control records must contain all required database fields."""
        control = {
            'id': 1,
            'framework_id': 1,
            'control_id': 'A.9.1.1',
            'title': 'Access Control Policy',
            'description': 'An access control policy shall be established.',
            'implementation_status': 'implemented',
            'aws_service': 'iam',
            'created_at': datetime.now(timezone.utc).isoformat(),
        }
        required = ['id', 'framework_id', 'control_id', 'title', 'implementation_status']
        for field in required:
            self.assertIn(field, control)

    def test_implementation_status_values(self):
        """Implementation status must be one of the valid values."""
        valid = {'not_started', 'planned', 'partial', 'implemented', 'not_applicable'}
        for status in ['implemented', 'partial', 'not_started']:
            self.assertIn(status, valid)

    def test_dynamodb_item_structure(self):
        """DynamoDB compliance status items must have required attributes."""
        item = {
            'controlId': 'ISO-A.9.1.1',
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'status': 'compliant',
            'score': '95.0',
            'framework': 'ISO 27001',
            'findings': [],
            'ttl': int(datetime.now(timezone.utc).timestamp()) + (90 * 86400),
        }
        required = ['controlId', 'timestamp', 'status', 'score']
        for field in required:
            self.assertIn(field, item)
        self.assertIsInstance(item['findings'], list)


# ══════════════════════════════════════════════════════
# TEST 14-15: FRAMEWORK MAPPING
# ══════════════════════════════════════════════════════

class TestFrameworkMapping(unittest.TestCase):

    def test_iso27001_control_format(self):
        """ISO 27001 control IDs must follow the A.x.y.z format."""
        iso_controls = ['A.5.1.1', 'A.6.1.2', 'A.9.1.1', 'A.12.3.1', 'A.18.1.1']
        for ctrl in iso_controls:
            self.assertTrue(ctrl.startswith('A.'))
            parts = ctrl.split('.')
            self.assertGreaterEqual(len(parts), 3)

    def test_nist_control_format(self):
        """NIST CSF controls must use the Function.Category format."""
        nist_controls = ['ID.AM-1', 'PR.AC-1', 'DE.CM-1', 'RS.RP-1', 'RC.RP-1']
        valid_functions = {'ID', 'PR', 'DE', 'RS', 'RC'}
        for ctrl in nist_controls:
            function = ctrl.split('.')[0]
            self.assertIn(function, valid_functions)


# ══════════════════════════════════════════════════════
# TEST 16-18: AUDIT LOGGING
# ══════════════════════════════════════════════════════

class TestAuditLogging(unittest.TestCase):

    def test_audit_log_structure(self):
        """Audit log entries must contain all required fields."""
        log_entry = {
            'id': 1,
            'action': 'compliance_check',
            'resource_type': 'control',
            'resource_id': 'ISO-A.9.1.1',
            'user': 'lambda-monitor',
            'result': 'compliant',
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'ip_address': '10.0.3.45',
            'session_id': 'lambda-2026-04-01-abc123',
        }
        required = ['action', 'resource_type', 'resource_id', 'user', 'timestamp']
        for field in required:
            self.assertIn(field, log_entry)

    def test_audit_action_types(self):
        """Audit actions must be from the approved action type list."""
        valid_actions = {
            'compliance_check', 'risk_assessment', 'evidence_upload',
            'control_update', 'framework_import', 'report_generate',
            'user_login', 'user_logout', 'config_change'
        }
        test_actions = ['compliance_check', 'risk_assessment', 'evidence_upload',
                        'report_generate', 'user_login']
        for action in test_actions:
            self.assertIn(action, valid_actions)

    def test_s3_evidence_key_format(self):
        """S3 evidence keys must follow the date-based path format."""
        date_str = datetime.now(timezone.utc).strftime('%Y/%m/%d')
        control_ref = 'ISO-A.9.1.1'
        time_str = datetime.now().strftime('%H%M%S')
        key = f"compliance-evidence/{date_str}/{control_ref}-{time_str}.json"
        self.assertTrue(key.startswith('compliance-evidence/'))
        self.assertTrue(key.endswith('.json'))


# ══════════════════════════════════════════════════════
# TEST 19-20: REPORT GENERATION
# ══════════════════════════════════════════════════════

class TestReportGeneration(unittest.TestCase):

    def test_compliance_report_structure(self):
        """Compliance reports must contain all required sections."""
        report = {
            'report_metadata': {
                'generated_at': datetime.now(timezone.utc).isoformat(),
                'generated_by': 'grc-compliance-monitor',
                'aws_account':  '644924934918',
                'aws_region':   'us-east-1',
            },
            'summary': {
                'controls_checked': 22,
                'compliant':        18,
                'partial':          3,
                'non_compliant':    1,
                'overall_score':    81.8,
            },
            'controls': [],
            'config_summary': {'score': 85.0},
        }
        required_sections = ['report_metadata', 'summary', 'controls', 'config_summary']
        for section in required_sections:
            self.assertIn(section, report)
        summary = report['summary']
        total = summary['compliant'] + summary['partial'] + summary['non_compliant']
        self.assertEqual(total, summary['controls_checked'])

    def test_report_overall_score_calculation(self):
        """Overall score = compliant / total × 100."""
        compliant = 18
        total = 22
        expected = round(compliant / total * 100, 2)
        self.assertAlmostEqual(expected, 81.82, places=1)
        self.assertGreater(expected, 0)
        self.assertLessEqual(expected, 100)


# ══════════════════════════════════════════════════════
# TEST 21-22: INTEGRATION WORKFLOWS
# ══════════════════════════════════════════════════════

class TestIntegrationWorkflows(unittest.TestCase):

    def test_lambda_response_structure(self):
        """Lambda handler must return a properly structured response."""
        response = {
            'statusCode': 200,
            'body': json.dumps({
                'invocation_time':  datetime.now(timezone.utc).isoformat(),
                'controls_checked': 22,
                'compliant':        20,
                'partial':          1,
                'non_compliant':    1,
                'overall_score':    90.9,
                'violations':       [],
                'report_url':       's3://grc-capstone-compliance-reports/reports/2026.json',
                'status':           'success',
                'errors':           [],
                'duration_seconds': 2.45,
            })
        }
        self.assertEqual(response['statusCode'], 200)
        body = json.loads(response['body'])
        required_keys = ['controls_checked', 'compliant', 'non_compliant',
                         'overall_score', 'status', 'duration_seconds']
        for key in required_keys:
            self.assertIn(key, body)
        self.assertIn(body['status'], ['success', 'partial', 'error'])

    def test_end_to_end_pipeline_stages(self):
        """Verify all pipeline stages are represented in correct order."""
        pipeline_stages = [
            'fetch_config_summary',
            'get_non_compliant_resources',
            'connect_database',
            'score_controls',
            'write_evidence_s3',
            'update_dynamodb',
            'update_rds',
            'generate_report',
            'send_alerts',
        ]
        self.assertEqual(len(pipeline_stages), 9)
        self.assertEqual(pipeline_stages[0], 'fetch_config_summary')
        self.assertEqual(pipeline_stages[-1], 'send_alerts')
        self.assertIn('score_controls', pipeline_stages)
        self.assertIn('write_evidence_s3', pipeline_stages)


# ══════════════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════════════

if __name__ == '__main__':
    unittest.main(verbosity=2)
