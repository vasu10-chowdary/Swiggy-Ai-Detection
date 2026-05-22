/**
 * FakeProof AI — Admin Panel
 * Flagged case review with approve/reject actions and audit log viewer.
 */

import React, { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  ShieldAlert, CheckCircle, XCircle, Eye, Filter, Search,
  Clock, User, RefreshCcw, ShoppingBag, Truck, Activity,
  ChevronDown, ChevronRight, AlertTriangle, Shield
} from 'lucide-react';
import { adminAPI } from '../services/api';
import { formatDistanceToNow } from 'date-fns';
import toast from 'react-hot-toast';

const RISK_CONFIG = {
  low: { color: '#22c55e', bg: 'rgba(34,197,94,0.1)', border: 'rgba(34,197,94,0.25)', badge: 'badge-low' },
  medium: { color: '#f59e0b', bg: 'rgba(245,158,11,0.1)', border: 'rgba(245,158,11,0.25)', badge: 'badge-medium' },
  high: { color: '#f97316', bg: 'rgba(249,115,22,0.1)', border: 'rgba(249,115,22,0.25)', badge: 'badge-high' },
  critical: { color: '#ef4444', bg: 'rgba(239,68,68,0.1)', border: 'rgba(239,68,68,0.3)', badge: 'badge-critical' },
};

const DEMO_FLAGS = Array.from({ length: 8 }, (_, i) => ({
  claim_id: `flag-${i + 1}`,
  claim_type: ['refund_claim', 'merchant_upload', 'delivery_proof'][i % 3],
  claim_title: [
    '🚨 AI-generated food photo submitted as delivery proof',
    '⚠️ Duplicate refund image detected (3rd submission)',
    '🔴 Heavily edited receipt image in refund claim',
    '⚠️ Merchant upload matches competitor image',
    '🚨 Stolen stock photo submitted as delivery proof',
    '⚠️ Double-compression artifacts in refund claim',
    '🔴 GAN-generated food image detected',
    '⚠️ Copy-paste cloning detected in delivery photo',
  ][i],
  claim_status: ['analyzed', 'under_review'][i % 2],
  user_email: `user${i + 1}@example.com`,
  user_name: `User ${i + 1}`,
  trust_score: Math.floor(5 + Math.random() * 35),
  fraud_probability: 0.7 + Math.random() * 0.25,
  risk_level: ['high', 'critical'][Math.floor(Math.random() * 2)],
  ai_generated_probability: 0.5 + Math.random() * 0.45,
  duplicate_probability: Math.random() * 0.4,
  explanation_text: 'Multiple fraud indicators detected. Image shows AI generation artifacts, compression anomalies, and spatial inconsistencies.',
  created_at: new Date(Date.now() - i * 3600000 * 6).toISOString(),
  analyzed_at: new Date(Date.now() - i * 3600000 * 5).toISOString(),
}));

const DEMO_STATS = { total_users: 847, total_claims: 3291, total_analyses: 3156, total_flagged: 412, fraud_rate: 0.1305 };

const DEMO_AUDIT = Array.from({ length: 20 }, (_, i) => ({
  id: `audit-${i}`,
  action: ['CLAIM_UPLOADED', 'ANALYSIS_COMPLETED', 'ADMIN_REJECT', 'USER_LOGIN', 'ADMIN_APPROVE'][i % 5],
  resource_type: ['claim', 'analysis', 'user'][i % 3],
  resource_id: `res-${i}`,
  ip_address: `192.168.1.${100 + i}`,
  success: 'true',
  created_at: new Date(Date.now() - i * 900000).toISOString(),
}));

// Case review modal
function CaseReviewModal({ item, onClose, onAction }) {
  const [action, setAction] = useState('');
  const [notes, setNotes] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const riskCfg = RISK_CONFIG[item.risk_level] || RISK_CONFIG.high;

  const handleSubmit = async () => {
    if (!action) { toast.error('Select an action'); return; }
    setSubmitting(true);
    try {
      await adminAPI.updateFlag(item.claim_id, { action, notes });
      toast.success(`Claim ${action}d successfully`);
      onAction(item.claim_id, action);
      onClose();
    } catch {
      setSubmitting(false);
    }
  };

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      className="fixed inset-0 bg-black/70 backdrop-blur-sm z-50 flex items-center justify-center p-4"
      onClick={(e) => e.target === e.currentTarget && onClose()}
    >
      <motion.div
        initial={{ scale: 0.9, opacity: 0 }}
        animate={{ scale: 1, opacity: 1 }}
        exit={{ scale: 0.9, opacity: 0 }}
        className="glass-card p-6 max-w-lg w-full max-h-[90vh] overflow-y-auto"
      >
        <div className="flex items-start justify-between mb-4">
          <div>
            <h2 className="font-display font-bold text-white">{item.claim_title}</h2>
            <p className="text-white/40 text-xs mt-1">{item.user_email}</p>
          </div>
          <span className={`px-2.5 py-0.5 rounded-full text-xs font-bold border`}
            style={{ color: riskCfg.color, borderColor: riskCfg.border, background: riskCfg.bg }}>
            {item.risk_level?.toUpperCase()}
          </span>
        </div>

        {/* Score bars */}
        <div className="space-y-3 mb-5">
          {[
            { label: 'Trust Score', value: item.trust_score, max: 100, color: riskCfg.color, invert: true },
            { label: 'Fraud Probability', value: item.fraud_probability * 100, max: 100, color: '#ef4444' },
            { label: 'AI Generated', value: item.ai_generated_probability * 100, max: 100, color: '#a855f7' },
          ].map(({ label, value, max, color }) => (
            <div key={label}>
              <div className="flex justify-between text-xs mb-1">
                <span className="text-white/60">{label}</span>
                <span className="font-mono font-medium" style={{ color }}>{value.toFixed(1)}{label === 'Trust Score' ? '/100' : '%'}</span>
              </div>
              <div className="h-1.5 bg-white/10 rounded-full overflow-hidden">
                <div className="h-full rounded-full" style={{ width: `${value}%`, background: color }} />
              </div>
            </div>
          ))}
        </div>

        {/* Explanation */}
        <div className="bg-white/3 rounded-xl p-3 mb-4">
          <p className="text-white/60 text-xs">{item.explanation_text}</p>
        </div>

        {/* Action selector */}
        <div className="space-y-3 mb-4">
          <p className="text-white/60 text-sm font-medium">Take Action</p>
          {[
            { value: 'approve', label: '✅ Approve — Mark as legitimate', color: '#22c55e' },
            { value: 'reject', label: '🚫 Reject — Confirm as fraud', color: '#ef4444' },
            { value: 'escalate', label: '⬆️ Escalate to senior review', color: '#a855f7' },
            { value: 'under_review', label: '🔍 Place under review', color: '#f59e0b' },
          ].map((opt) => (
            <button
              key={opt.value}
              onClick={() => setAction(opt.value)}
              className={`w-full p-3 rounded-xl border text-left text-sm transition-all ${
                action === opt.value
                  ? 'bg-white/8 border-opacity-50'
                  : 'bg-white/3 border-white/8 hover:bg-white/5'
              }`}
              style={action === opt.value ? { borderColor: `${opt.color}50` } : {}}
            >
              {opt.label}
            </button>
          ))}
        </div>

        <textarea
          value={notes}
          onChange={(e) => setNotes(e.target.value)}
          placeholder="Review notes (optional)..."
          className="cyber-input resize-none mb-4 text-sm"
          rows={3}
        />

        <div className="flex gap-3">
          <button onClick={onClose} className="btn-ghost flex-1">Cancel</button>
          <button
            onClick={handleSubmit}
            disabled={!action || submitting}
            className={`flex-1 py-2.5 rounded-xl font-semibold transition-all ${
              action && !submitting
                ? 'bg-gradient-to-r from-cyan-500 to-blue-600 text-white hover:shadow-neon-blue'
                : 'bg-white/10 text-white/40 cursor-not-allowed'
            }`}
          >
            {submitting ? 'Submitting...' : 'Confirm Action'}
          </button>
        </div>
      </motion.div>
    </motion.div>
  );
}

// Tab component
function Tab({ label, active, onClick, badge }) {
  return (
    <button
      onClick={onClick}
      className={`px-4 py-2 rounded-xl text-sm font-medium transition-all flex items-center gap-2 ${
        active
          ? 'bg-neon-blue/15 text-neon-blue border border-neon-blue/25'
          : 'text-white/50 hover:text-white hover:bg-white/5'
      }`}
    >
      {label}
      {badge && (
        <span className="px-1.5 py-0.5 rounded-full bg-red-500 text-white text-[10px] font-bold">{badge}</span>
      )}
    </button>
  );
}

export default function Admin() {
  const [activeTab, setActiveTab] = useState('flagged');
  const [flags, setFlags] = useState([]);
  const [auditLogs, setAuditLogs] = useState([]);
  const [sysStats, setSysStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [selectedItem, setSelectedItem] = useState(null);
  const [riskFilter, setRiskFilter] = useState('');
  const [searchAudit, setSearchAudit] = useState('');

  useEffect(() => {
    fetchData();
  }, [activeTab, riskFilter]);

  const fetchData = async () => {
    setLoading(true);
    try {
      if (activeTab === 'flagged') {
        const { data } = await adminAPI.getFlagged({ risk_level: riskFilter || undefined });
        setFlags(data.items);
      } else if (activeTab === 'audit') {
        const { data } = await adminAPI.auditLogs();
        setAuditLogs(data.items);
      } else {
        const { data } = await adminAPI.systemStats();
        setSysStats(data);
      }
    } catch {
      setFlags(DEMO_FLAGS);
      setAuditLogs(DEMO_AUDIT);
      setSysStats(DEMO_STATS);
    } finally {
      setLoading(false);
    }
  };

  const handleAction = (claimId, action) => {
    setFlags(prev => prev.filter(f => f.claim_id !== claimId));
  };

  return (
    <div className="p-6 space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-display font-bold text-white">
            Admin <span className="text-gradient-blue">Panel</span>
          </h1>
          <p className="text-white/50 text-sm mt-1">Case review, audit logs, and system management</p>
        </div>
      </div>

      {/* System Stats */}
      {(sysStats || DEMO_STATS) && (
        <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
          {[
            { label: 'Total Users', value: (sysStats || DEMO_STATS).total_users, color: '#00d4ff' },
            { label: 'Total Claims', value: (sysStats || DEMO_STATS).total_claims, color: '#a855f7' },
            { label: 'Analyses Run', value: (sysStats || DEMO_STATS).total_analyses, color: '#22c55e' },
            { label: 'Total Flagged', value: (sysStats || DEMO_STATS).total_flagged, color: '#ef4444' },
            { label: 'Fraud Rate', value: `${((sysStats || DEMO_STATS).fraud_rate * 100).toFixed(1)}%`, color: '#f97316' },
          ].map((s) => (
            <div key={s.label} className="glass-card p-4 text-center">
              <p className="text-2xl font-display font-bold" style={{ color: s.color }}>{s.value}</p>
              <p className="text-white/40 text-xs mt-1">{s.label}</p>
            </div>
          ))}
        </div>
      )}

      {/* Tabs */}
      <div className="flex gap-2">
        <Tab label="Flagged Cases" active={activeTab === 'flagged'} onClick={() => setActiveTab('flagged')} badge={flags.length || DEMO_FLAGS.length} />
        <Tab label="Audit Logs" active={activeTab === 'audit'} onClick={() => setActiveTab('audit')} />
      </div>

      {activeTab === 'flagged' && (
        <>
          <div className="flex gap-3">
            <select
              value={riskFilter}
              onChange={(e) => setRiskFilter(e.target.value)}
              className="cyber-input text-sm py-2.5 w-auto"
            >
              <option value="">All Risk Levels</option>
              <option value="medium">Medium</option>
              <option value="high">High</option>
              <option value="critical">Critical</option>
            </select>
          </div>

          <div className="space-y-3">
            {loading ? (
              <div className="glass-card p-12 flex items-center justify-center">
                <div className="w-8 h-8 border-2 border-neon-blue/30 border-t-neon-blue rounded-full animate-spin" />
              </div>
            ) : (
              (flags.length ? flags : DEMO_FLAGS).map((item, i) => {
                const riskCfg = RISK_CONFIG[item.risk_level] || RISK_CONFIG.high;
                return (
                  <motion.div
                    key={item.claim_id}
                    initial={{ opacity: 0, y: 12 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: i * 0.04 }}
                    className="glass-card p-4 hover:bg-white/8 transition-colors"
                  >
                    <div className="flex items-start justify-between gap-3">
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-2 mb-1">
                          <span className={`px-2 py-0.5 rounded-full text-xs font-bold border`}
                            style={{ color: riskCfg.color, borderColor: riskCfg.border, background: riskCfg.bg }}>
                            {item.risk_level?.toUpperCase()}
                          </span>
                          <span className="text-white/30 text-xs">{item.claim_type?.replace('_', ' ')}</span>
                        </div>
                        <p className="text-white font-medium text-sm">{item.claim_title}</p>
                        <div className="flex items-center gap-4 mt-2 text-xs text-white/40">
                          <span className="flex items-center gap-1"><User size={11} />{item.user_email}</span>
                          <span className="flex items-center gap-1"><Clock size={11} />{formatDistanceToNow(new Date(item.created_at), { addSuffix: true })}</span>
                        </div>
                      </div>
                      <div className="flex flex-col items-end gap-2">
                        <span className="font-mono font-bold text-sm" style={{ color: riskCfg.color }}>
                          Trust: {Math.round(item.trust_score)}/100
                        </span>
                        <span className="text-white/50 text-xs">
                          Fraud: {(item.fraud_probability * 100).toFixed(1)}%
                        </span>
                        <button
                          onClick={() => setSelectedItem(item)}
                          id={`review-case-${i}`}
                          className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-neon-blue/15 text-neon-blue text-xs hover:bg-neon-blue/25 transition-colors"
                        >
                          <Eye size={12} />
                          Review
                        </button>
                      </div>
                    </div>
                  </motion.div>
                );
              })
            )}
          </div>
        </>
      )}

      {activeTab === 'audit' && (
        <div className="glass-card overflow-hidden">
          <div className="p-4 border-b border-white/8 flex gap-3">
            <div className="relative flex-1">
              <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-white/30" />
              <input
                type="text"
                value={searchAudit}
                onChange={(e) => setSearchAudit(e.target.value)}
                placeholder="Filter audit logs..."
                className="cyber-input pl-9 text-sm py-2.5"
              />
            </div>
          </div>
          <div>
            {(auditLogs.length ? auditLogs : DEMO_AUDIT)
              .filter(l => !searchAudit || l.action?.includes(searchAudit.toUpperCase()))
              .map((log, i) => (
                <div
                  key={log.id}
                  className="flex items-center gap-3 px-4 py-3 border-b border-white/5 hover:bg-white/3 transition-colors"
                >
                  <Activity size={12} className="text-neon-blue flex-shrink-0" />
                  <div className="flex-1 min-w-0">
                    <p className="text-white text-xs font-mono font-medium">{log.action}</p>
                    <p className="text-white/30 text-xs">{log.resource_type} · {log.resource_id}</p>
                  </div>
                  <div className="text-right flex-shrink-0">
                    <p className="text-white/30 text-xs">{log.ip_address}</p>
                    <p className="text-white/20 text-[10px]">
                      {formatDistanceToNow(new Date(log.created_at), { addSuffix: true })}
                    </p>
                  </div>
                  <div className={`w-1.5 h-1.5 rounded-full ${log.success === 'true' ? 'bg-green-500' : 'bg-red-500'}`} />
                </div>
              ))}
          </div>
        </div>
      )}

      {/* Review Modal */}
      <AnimatePresence>
        {selectedItem && (
          <CaseReviewModal
            item={selectedItem}
            onClose={() => setSelectedItem(null)}
            onAction={handleAction}
          />
        )}
      </AnimatePresence>
    </div>
  );
}
