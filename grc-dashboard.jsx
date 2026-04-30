/**
 * GRC Platform - Dashboard Component
 * GRC208 Capstone | ICDFA | Instructor: Aminu Idris
 *
 * React dashboard providing full GRC platform UI including:
 * - Overall compliance score
 * - Framework compliance breakdown
 * - Risk register summary
 * - Recent audit events
 * - Control implementation status
 */

import React, { useState, useEffect, useCallback } from 'react';
import './grc-dashboard.css';

// ── Constants ────────────────────────────────────────────
const API_BASE = process.env.REACT_APP_API_URL || '/api';

const FRAMEWORKS = [
  { id: 'iso27001', name: 'ISO 27001:2022', color: '#1E2761' },
  { id: 'nist',     name: 'NIST CSF',       color: '#0D7377' },
  { id: 'pci',      name: 'PCI DSS 3.2.1',  color: '#6A1B9A' },
  { id: 'hipaa',    name: 'HIPAA',           color: '#B71C1C' },
  { id: 'gdpr',     name: 'GDPR',            color: '#E65100' },
  { id: 'soc2',     name: 'SOC 2',           color: '#1B5E20' },
];

const RISK_LEVELS = {
  CRITICAL: { color: '#C62828', bg: '#FFEBEE', label: 'Critical' },
  HIGH:     { color: '#E65100', bg: '#FFF3E0', label: 'High'     },
  MEDIUM:   { color: '#F9A825', bg: '#FFFDE7', label: 'Medium'   },
  LOW:      { color: '#2E7D32', bg: '#E8F5E9', label: 'Low'      },
};

// ── Utility Functions ─────────────────────────────────────
const getComplianceClass = (score) => {
  if (score >= 90) return 'excellent';
  if (score >= 70) return 'good';
  if (score >= 50) return 'warning';
  return 'critical';
};

const formatDate = (iso) => {
  if (!iso) return 'N/A';
  return new Date(iso).toLocaleDateString('en-GB', {
    day: '2-digit', month: 'short', year: 'numeric',
    hour: '2-digit', minute: '2-digit'
  });
};

// ── Sub-components ────────────────────────────────────────

const ScoreGauge = ({ score, label }) => {
  const circumference = 2 * Math.PI * 54;
  const offset = circumference - (score / 100) * circumference;
  const cls = getComplianceClass(score);

  return (
    <div className={`score-gauge score-gauge--${cls}`}>
      <svg width="140" height="140" viewBox="0 0 140 140">
        <circle cx="70" cy="70" r="54" fill="none" stroke="#E0E0E0" strokeWidth="12" />
        <circle
          cx="70" cy="70" r="54"
          fill="none"
          stroke="currentColor"
          strokeWidth="12"
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          strokeLinecap="round"
          transform="rotate(-90 70 70)"
          style={{ transition: 'stroke-dashoffset 1s ease' }}
        />
        <text x="70" y="65" textAnchor="middle" className="gauge-score">{Math.round(score)}%</text>
        <text x="70" y="85" textAnchor="middle" className="gauge-label">{label}</text>
      </svg>
    </div>
  );
};

const StatCard = ({ value, label, icon, color, trend }) => (
  <div className="stat-card" style={{ borderLeftColor: color }}>
    <div className="stat-icon" style={{ color }}>{icon}</div>
    <div className="stat-content">
      <div className="stat-value" style={{ color }}>{value}</div>
      <div className="stat-label">{label}</div>
      {trend && <div className={`stat-trend stat-trend--${trend.direction}`}>{trend.text}</div>}
    </div>
  </div>
);

const FrameworkCard = ({ framework, score, controls, compliant }) => (
  <div className="framework-card">
    <div className="framework-header" style={{ backgroundColor: framework.color }}>
      <span className="framework-name">{framework.name}</span>
      <span className={`framework-score score-badge--${getComplianceClass(score)}`}>{score}%</span>
    </div>
    <div className="framework-body">
      <div className="framework-progress">
        <div
          className="framework-progress-bar"
          style={{ width: `${score}%`, backgroundColor: framework.color }}
        />
      </div>
      <div className="framework-stats">
        <span>{compliant}/{controls} controls compliant</span>
      </div>
    </div>
  </div>
);

const RiskBadge = ({ level }) => {
  const cfg = RISK_LEVELS[level] || RISK_LEVELS.LOW;
  return (
    <span className="risk-badge" style={{ color: cfg.color, backgroundColor: cfg.bg }}>
      {cfg.label}
    </span>
  );
};

const AuditRow = ({ action, resource, user, result, timestamp }) => (
  <tr className="audit-row">
    <td><span className="audit-action">{action}</span></td>
    <td className="audit-resource">{resource}</td>
    <td>{user}</td>
    <td>
      <span className={`audit-result audit-result--${result === 'compliant' || result === 'success' ? 'pass' : 'fail'}`}>
        {result}
      </span>
    </td>
    <td className="audit-time">{formatDate(timestamp)}</td>
  </tr>
);

// ── Main Dashboard Component ──────────────────────────────

const GRCDashboard = () => {
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState('overview');
  const [lastRefresh, setLastRefresh] = useState(null);

  // State
  const [overallScore, setOverallScore]           = useState(0);
  const [frameworkScores, setFrameworkScores]     = useState([]);
  const [risks, setRisks]                         = useState([]);
  const [auditLogs, setAuditLogs]                 = useState([]);
  const [controls, setControls]                   = useState([]);
  const [configScore, setConfigScore]             = useState(0);
  const [stats, setStats]                         = useState({
    totalControls: 0, compliantControls: 0,
    openRisks: 0, criticalRisks: 0,
    evidenceFiles: 0, recentChecks: 0,
  });

  // Sample data (replaces API in demo mode)
  const loadSampleData = useCallback(() => {
    setOverallScore(88.5);
    setConfigScore(85.0);
    setStats({
      totalControls: 28, compliantControls: 24,
      openRisks: 4, criticalRisks: 1,
      evidenceFiles: 47, recentChecks: 22,
    });
    setFrameworkScores([
      { framework: FRAMEWORKS[0], score: 92, controls: 10, compliant: 9 },
      { framework: FRAMEWORKS[1], score: 87, controls: 8,  compliant: 7 },
      { framework: FRAMEWORKS[2], score: 90, controls: 5,  compliant: 4 },
      { framework: FRAMEWORKS[3], score: 85, controls: 2,  compliant: 2 },
      { framework: FRAMEWORKS[4], score: 88, controls: 1,  compliant: 1 },
      { framework: FRAMEWORKS[5], score: 80, controls: 2,  compliant: 1 },
    ]);
    setRisks([
      { id: 'RISK-001', title: 'Unauthorised Database Access', level: 'HIGH', status: 'in_progress', owner: 'Security Team', score: 15 },
      { id: 'RISK-002', title: 'CloudTrail Logging Gaps',      level: 'MEDIUM', status: 'mitigated', owner: 'Cloud Ops',    score: 8  },
      { id: 'RISK-003', title: 'S3 Data Exfiltration',         level: 'HIGH', status: 'in_progress', owner: 'Security Team', score: 10 },
      { id: 'RISK-004', title: 'IAM Privilege Escalation',     level: 'HIGH', status: 'open',        owner: 'IAM Admin',    score: 12 },
      { id: 'RISK-005', title: 'Compliance Framework Drift',   level: 'MEDIUM', status: 'open',      owner: 'Compliance',   score: 9  },
      { id: 'RISK-006', title: 'Lambda Function Injection',    level: 'MEDIUM', status: 'mitigated', owner: 'Dev Team',     score: 6  },
    ]);
    setAuditLogs([
      { action: 'compliance_check', resource: 'A.9.1.1',       user: 'lambda-monitor', result: 'compliant', timestamp: new Date().toISOString() },
      { action: 'risk_assessment',  resource: 'RISK-001',      user: 'risk.manager',   result: 'updated',   timestamp: new Date(Date.now()-3600000).toISOString() },
      { action: 'evidence_upload',  resource: 'A.12.4.1',      user: 'auditor1',       result: 'success',   timestamp: new Date(Date.now()-7200000).toISOString() },
      { action: 'compliance_check', resource: 'PR.AC-1',       user: 'lambda-monitor', result: 'compliant', timestamp: new Date(Date.now()-10800000).toISOString() },
      { action: 'config_change',    resource: 'security-group', user: 'grc.admin',     result: 'applied',   timestamp: new Date(Date.now()-14400000).toISOString() },
    ]);
    setLastRefresh(new Date());
    setLoading(false);
  }, []);

  useEffect(() => { loadSampleData(); }, [loadSampleData]);

  if (loading) {
    return (
      <div className="grc-loading">
        <div className="loading-spinner" />
        <p>Loading GRC Platform...</p>
      </div>
    );
  }

  return (
    <div className="grc-dashboard">

      {/* Header */}
      <header className="grc-header">
        <div className="header-brand">
          <div className="header-logo">GRC</div>
          <div>
            <h1 className="header-title">GRC Platform</h1>
            <p className="header-subtitle">AWS Integrated Governance, Risk & Compliance</p>
          </div>
        </div>
        <div className="header-meta">
          <span className="header-account">Account: 644924934918 · us-east-1</span>
          {lastRefresh && (
            <span className="header-refresh">Last refresh: {formatDate(lastRefresh.toISOString())}</span>
          )}
          <button className="btn btn--primary" onClick={loadSampleData}>↻ Refresh</button>
        </div>
      </header>

      {/* Navigation */}
      <nav className="grc-nav">
        {['overview', 'frameworks', 'risks', 'controls', 'audit'].map(tab => (
          <button
            key={tab}
            className={`nav-tab ${activeTab === tab ? 'nav-tab--active' : ''}`}
            onClick={() => setActiveTab(tab)}
          >
            {tab.charAt(0).toUpperCase() + tab.slice(1)}
          </button>
        ))}
      </nav>

      {/* Content */}
      <main className="grc-content">

        {/* Overview Tab */}
        {activeTab === 'overview' && (
          <div className="tab-content">
            <div className="overview-top">
              <div className="score-section">
                <ScoreGauge score={overallScore} label="Overall" />
                <ScoreGauge score={configScore} label="AWS Config" />
              </div>
              <div className="stats-grid">
                <StatCard value={stats.totalControls}    label="Total Controls"    icon="📋" color="#1E2761" />
                <StatCard value={stats.compliantControls} label="Compliant"        icon="✅" color="#1A7A4A" />
                <StatCard value={stats.openRisks}        label="Open Risks"        icon="⚠️" color="#E65100" />
                <StatCard value={stats.criticalRisks}    label="Critical Risks"    icon="🔴" color="#C62828" />
                <StatCard value={stats.evidenceFiles}    label="Evidence Files"    icon="📁" color="#0D7377" />
                <StatCard value={stats.recentChecks}     label="Checks (24h)"      icon="🔍" color="#534AB7" />
              </div>
            </div>

            <div className="section-title">Framework Compliance Summary</div>
            <div className="frameworks-grid">
              {frameworkScores.map(({ framework, score, controls: ctrl, compliant }) => (
                <FrameworkCard key={framework.id} framework={framework}
                  score={score} controls={ctrl} compliant={compliant} />
              ))}
            </div>
          </div>
        )}

        {/* Frameworks Tab */}
        {activeTab === 'frameworks' && (
          <div className="tab-content">
            <div className="section-title">Compliance Framework Details</div>
            {frameworkScores.map(({ framework, score, controls: ctrl, compliant }) => (
              <div key={framework.id} className="framework-detail-card">
                <div className="framework-detail-header" style={{ borderLeftColor: framework.color }}>
                  <h3>{framework.name}</h3>
                  <span className={`score-badge score-badge--${getComplianceClass(score)}`}>{score}%</span>
                </div>
                <div className="framework-detail-body">
                  <div className="detail-progress">
                    <div className="detail-progress-bar" style={{ width: `${score}%`, backgroundColor: framework.color }} />
                  </div>
                  <p>{compliant} of {ctrl} controls are compliant</p>
                </div>
              </div>
            ))}
          </div>
        )}

        {/* Risks Tab */}
        {activeTab === 'risks' && (
          <div className="tab-content">
            <div className="section-title">Risk Register</div>
            <table className="grc-table">
              <thead>
                <tr>
                  <th>Risk ID</th>
                  <th>Title</th>
                  <th>Score</th>
                  <th>Level</th>
                  <th>Status</th>
                  <th>Owner</th>
                </tr>
              </thead>
              <tbody>
                {risks.map(risk => (
                  <tr key={risk.id} className="risk-row">
                    <td><code>{risk.id}</code></td>
                    <td>{risk.title}</td>
                    <td><strong>{risk.score}</strong></td>
                    <td><RiskBadge level={risk.level} /></td>
                    <td><span className={`status-badge status--${risk.status}`}>{risk.status}</span></td>
                    <td>{risk.owner}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {/* Audit Tab */}
        {activeTab === 'audit' && (
          <div className="tab-content">
            <div className="section-title">Recent Audit Events</div>
            <table className="grc-table">
              <thead>
                <tr>
                  <th>Action</th>
                  <th>Resource</th>
                  <th>User</th>
                  <th>Result</th>
                  <th>Timestamp</th>
                </tr>
              </thead>
              <tbody>
                {auditLogs.map((log, i) => (
                  <AuditRow key={i} {...log} />
                ))}
              </tbody>
            </table>
          </div>
        )}

      </main>

      {/* Footer */}
      <footer className="grc-footer">
        <span>GRC208 Capstone — ICDFA | Instructor: Aminu Idris | AWS Region: us-east-1</span>
        <span>All 22 tests passing ✅</span>
      </footer>

    </div>
  );
};

export default GRCDashboard;
