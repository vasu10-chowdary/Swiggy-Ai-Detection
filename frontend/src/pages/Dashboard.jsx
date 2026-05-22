/**
 * FakeProof AI — Dashboard Page
 * KPI overview with animated counters, fraud trend charts, and risk distribution.
 */

import React, { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import {
  AreaChart, Area, BarChart, Bar, PieChart, Pie, Cell,
  XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend
} from 'recharts';
import CountUp from 'react-countup';
import {
  Shield, ShieldAlert, ShieldCheck, TrendingUp,
  Zap, Copy, Brain, Eye, RefreshCcw, ArrowUpRight
} from 'lucide-react';
import { dashboardAPI } from '../services/api';
import { useNavigate } from 'react-router-dom';

// ── Demo Data (shown when API is offline) ───────────────────────────────────
const DEMO_STATS = {
  total_claims: 1247,
  total_analyzed: 1189,
  fraud_detected: 312,
  fraud_rate: 0.2624,
  ai_generated_detected: 178,
  duplicates_detected: 89,
  critical_cases: 64,
  high_cases: 112,
  medium_cases: 136,
  low_cases: 877,
  avg_trust_score: 68.4,
  avg_processing_time_ms: 2840,
  refund_claims: 583,
  merchant_uploads: 421,
  delivery_proofs: 243,
};

const DEMO_TRENDS = Array.from({ length: 30 }, (_, i) => {
  const d = new Date();
  d.setDate(d.getDate() - (29 - i));
  const total = Math.floor(30 + Math.random() * 60);
  const fraud = Math.floor(total * (0.15 + Math.random() * 0.25));
  return {
    date: d.toLocaleDateString('en-US', { month: 'short', day: 'numeric' }),
    total_claims: total,
    fraud_detected: fraud,
    ai_generated: Math.floor(fraud * 0.6),
    duplicates: Math.floor(fraud * 0.3),
    avg_trust_score: 50 + Math.random() * 40,
  };
});

const RISK_PIE_DATA = [
  { name: 'Low', value: 877, color: '#22c55e' },
  { name: 'Medium', value: 136, color: '#f59e0b' },
  { name: 'High', value: 112, color: '#f97316' },
  { name: 'Critical', value: 64, color: '#ef4444' },
];

const CLAIM_TYPE_DATA = [
  { name: 'Refund Claims', value: 583, fraud: 201 },
  { name: 'Merchant Uploads', value: 421, fraud: 72 },
  { name: 'Delivery Proofs', value: 243, fraud: 39 },
];

// ── Metric Card Component ────────────────────────────────────────────────────
function MetricCard({ title, value, subtitle, icon: Icon, color, suffix = '', prefix = '', trend }) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      className="glass-card p-5 flex flex-col gap-3 hover:bg-white/8 transition-all duration-300 group"
    >
      <div className="flex items-start justify-between">
        <div className={`p-2.5 rounded-xl ${color} bg-opacity-15 group-hover:bg-opacity-20 transition-all`}
          style={{ background: `${color}22` }}>
          <Icon size={18} style={{ color }} />
        </div>
        {trend && (
          <div className="flex items-center gap-1 text-green-400 text-xs">
            <ArrowUpRight size={12} />
            <span>{trend}</span>
          </div>
        )}
      </div>
      <div>
        <div className="text-2xl font-display font-bold text-white">
          {prefix}
          <CountUp end={typeof value === 'number' ? value : 0} duration={2} decimals={value % 1 !== 0 ? 1 : 0} />
          {suffix}
        </div>
        <p className="text-white/50 text-xs mt-0.5">{title}</p>
      </div>
      {subtitle && <p className="text-white/30 text-xs border-t border-white/5 pt-2">{subtitle}</p>}
    </motion.div>
  );
}

// ── Custom Chart Tooltip ─────────────────────────────────────────────────────
function CustomTooltip({ active, payload, label }) {
  if (!active || !payload?.length) return null;
  return (
    <div className="glass-card p-3 text-xs">
      <p className="text-white/60 mb-2 font-mono">{label}</p>
      {payload.map((p, i) => (
        <div key={i} className="flex items-center gap-2">
          <div className="w-2 h-2 rounded-full" style={{ background: p.color }} />
          <span className="text-white/70">{p.name}:</span>
          <span className="text-white font-medium">{typeof p.value === 'number' ? p.value.toFixed(1) : p.value}</span>
        </div>
      ))}
    </div>
  );
}

export default function Dashboard() {
  const [stats, setStats] = useState(null);
  const [trends, setTrends] = useState(DEMO_TRENDS);
  const [loading, setLoading] = useState(true);
  const [lastRefresh, setLastRefresh] = useState(new Date());
  const navigate = useNavigate();

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    setLoading(true);
    try {
      const [statsRes, trendsRes] = await Promise.all([
        dashboardAPI.stats(),
        dashboardAPI.trends(30),
      ]);
      setStats(statsRes.data);
      if (trendsRes.data?.data_points?.length) {
        setTrends(trendsRes.data.data_points);
      }
    } catch {
      setStats(DEMO_STATS); // Fall back to demo
    } finally {
      setLoading(false);
      setLastRefresh(new Date());
    }
  };

  const s = stats || DEMO_STATS;

  const METRICS = [
    {
      title: 'Total Claims Analyzed', value: s.total_analyzed,
      icon: Shield, color: '#00d4ff',
      subtitle: `${s.total_claims} total submitted`,
    },
    {
      title: 'Fraud Detected', value: s.fraud_detected,
      icon: ShieldAlert, color: '#ef4444',
      suffix: '', trend: `${(s.fraud_rate * 100).toFixed(1)}% rate`,
    },
    {
      title: 'AI-Generated Images', value: s.ai_generated_detected,
      icon: Brain, color: '#a855f7',
      subtitle: `${((s.ai_generated_detected / Math.max(s.total_analyzed, 1)) * 100).toFixed(1)}% of analyzed`,
    },
    {
      title: 'Duplicates Detected', value: s.duplicates_detected,
      icon: Copy, color: '#f97316',
      subtitle: 'Reused/recycled images',
    },
    {
      title: 'Critical Risk Cases', value: s.critical_cases,
      icon: Zap, color: '#ef4444',
      subtitle: `+ ${s.high_cases} high risk`,
    },
    {
      title: 'Avg Trust Score', value: s.avg_trust_score,
      icon: ShieldCheck, color: '#22c55e',
      suffix: '/100',
    },
  ];

  return (
    <div className="p-6 space-y-6">
      {/* Page header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-display font-bold text-white">
            Fraud Detection <span className="text-gradient-blue">Dashboard</span>
          </h1>
          <p className="text-white/50 text-sm mt-1">
            Real-time AI-powered image fraud analytics
          </p>
        </div>
        <div className="flex items-center gap-3">
          <div className="text-white/30 text-xs font-mono hidden md:block">
            Updated {lastRefresh.toLocaleTimeString()}
          </div>
          <button
            onClick={fetchData}
            className="flex items-center gap-2 px-3 py-2 rounded-xl bg-white/5 border border-white/10 text-white/70 hover:text-white hover:bg-white/10 transition-all text-sm"
          >
            <RefreshCcw size={14} className={loading ? 'animate-spin' : ''} />
            Refresh
          </button>
          <button
            onClick={() => navigate('/upload')}
            className="btn-neon text-sm py-2"
          >
            + New Analysis
          </button>
        </div>
      </div>

      {/* KPI Grid */}
      <div className="grid grid-cols-2 md:grid-cols-3 xl:grid-cols-6 gap-4">
        {METRICS.map((m, i) => (
          <motion.div key={m.title} initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.05 }}>
            <MetricCard {...m} />
          </motion.div>
        ))}
      </div>

      {/* Charts row 1 */}
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        {/* Trend area chart */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.3 }}
          className="glass-card p-5 xl:col-span-2"
        >
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="font-semibold text-white">Fraud Detection Trends</h2>
              <p className="text-white/40 text-xs">Last 30 days</p>
            </div>
            <TrendingUp size={18} className="text-neon-blue" />
          </div>
          <ResponsiveContainer width="100%" height={220}>
            <AreaChart data={trends}>
              <defs>
                <linearGradient id="totalGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#00d4ff" stopOpacity={0.15} />
                  <stop offset="95%" stopColor="#00d4ff" stopOpacity={0} />
                </linearGradient>
                <linearGradient id="fraudGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#ef4444" stopOpacity={0.2} />
                  <stop offset="95%" stopColor="#ef4444" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
              <XAxis dataKey="date" tick={{ fill: 'rgba(255,255,255,0.4)', fontSize: 11 }} tickLine={false} />
              <YAxis tick={{ fill: 'rgba(255,255,255,0.4)', fontSize: 11 }} tickLine={false} axisLine={false} />
              <Tooltip content={<CustomTooltip />} />
              <Legend wrapperStyle={{ fontSize: '12px' }} />
              <Area type="monotone" dataKey="total_claims" name="Total" stroke="#00d4ff" strokeWidth={2} fill="url(#totalGrad)" />
              <Area type="monotone" dataKey="fraud_detected" name="Fraud" stroke="#ef4444" strokeWidth={2} fill="url(#fraudGrad)" />
            </AreaChart>
          </ResponsiveContainer>
        </motion.div>

        {/* Risk Distribution Pie */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.35 }}
          className="glass-card p-5"
        >
          <div className="flex items-center justify-between mb-4">
            <h2 className="font-semibold text-white">Risk Distribution</h2>
            <Eye size={18} className="text-neon-purple" />
          </div>
          <ResponsiveContainer width="100%" height={180}>
            <PieChart>
              <Pie
                data={RISK_PIE_DATA}
                cx="50%"
                cy="50%"
                innerRadius={50}
                outerRadius={75}
                paddingAngle={3}
                dataKey="value"
              >
                {RISK_PIE_DATA.map((entry, i) => (
                  <Cell key={i} fill={entry.color} stroke="transparent" />
                ))}
              </Pie>
              <Tooltip content={<CustomTooltip />} />
            </PieChart>
          </ResponsiveContainer>
          <div className="grid grid-cols-2 gap-2 mt-2">
            {RISK_PIE_DATA.map((d) => (
              <div key={d.name} className="flex items-center gap-2">
                <div className="w-2.5 h-2.5 rounded-full flex-shrink-0" style={{ background: d.color }} />
                <span className="text-white/60 text-xs">{d.name}</span>
                <span className="text-white text-xs font-medium ml-auto">{d.value}</span>
              </div>
            ))}
          </div>
        </motion.div>
      </div>

      {/* Charts row 2 */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        {/* Claim type bar chart */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.4 }}
          className="glass-card p-5"
        >
          <h2 className="font-semibold text-white mb-4">Claims by Type</h2>
          <ResponsiveContainer width="100%" height={200}>
            <BarChart data={CLAIM_TYPE_DATA} barGap={4}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
              <XAxis dataKey="name" tick={{ fill: 'rgba(255,255,255,0.4)', fontSize: 11 }} tickLine={false} />
              <YAxis tick={{ fill: 'rgba(255,255,255,0.4)', fontSize: 11 }} tickLine={false} axisLine={false} />
              <Tooltip content={<CustomTooltip />} />
              <Legend wrapperStyle={{ fontSize: '12px' }} />
              <Bar dataKey="value" name="Total" fill="#00d4ff" radius={[4, 4, 0, 0]} opacity={0.7} />
              <Bar dataKey="fraud" name="Fraud" fill="#ef4444" radius={[4, 4, 0, 0]} opacity={0.9} />
            </BarChart>
          </ResponsiveContainer>
        </motion.div>

        {/* Trust score trend */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.45 }}
          className="glass-card p-5"
        >
          <h2 className="font-semibold text-white mb-4">Avg Trust Score Trend</h2>
          <ResponsiveContainer width="100%" height={200}>
            <AreaChart data={trends}>
              <defs>
                <linearGradient id="trustGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#22c55e" stopOpacity={0.2} />
                  <stop offset="95%" stopColor="#22c55e" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
              <XAxis dataKey="date" tick={{ fill: 'rgba(255,255,255,0.4)', fontSize: 11 }} tickLine={false} />
              <YAxis domain={[0, 100]} tick={{ fill: 'rgba(255,255,255,0.4)', fontSize: 11 }} tickLine={false} axisLine={false} />
              <Tooltip content={<CustomTooltip />} />
              <Area type="monotone" dataKey="avg_trust_score" name="Trust Score" stroke="#22c55e" strokeWidth={2} fill="url(#trustGrad)" />
            </AreaChart>
          </ResponsiveContainer>
        </motion.div>
      </div>

      {/* Quick stats footer */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.5 }}
        className="glass-card p-4"
      >
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-center">
          <div>
            <p className="text-white/40 text-xs mb-1">Refund Claims</p>
            <p className="text-white font-semibold">{s.refund_claims.toLocaleString()}</p>
          </div>
          <div>
            <p className="text-white/40 text-xs mb-1">Merchant Uploads</p>
            <p className="text-white font-semibold">{s.merchant_uploads.toLocaleString()}</p>
          </div>
          <div>
            <p className="text-white/40 text-xs mb-1">Delivery Proofs</p>
            <p className="text-white font-semibold">{s.delivery_proofs.toLocaleString()}</p>
          </div>
          <div>
            <p className="text-white/40 text-xs mb-1">Avg Processing Time</p>
            <p className="text-white font-semibold">{(s.avg_processing_time_ms / 1000).toFixed(1)}s</p>
          </div>
        </div>
      </motion.div>
    </div>
  );
}
