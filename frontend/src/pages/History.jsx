/**
 * FakeProof AI — History Page
 * Searchable, filterable analysis history with status badges.
 */

import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  Search, Filter, ChevronRight, Shield, ShieldAlert,
  RefreshCcw, ShoppingBag, Truck, Clock, ArrowUpDown
} from 'lucide-react';
import { analysisAPI } from '../services/api';
import { formatDistanceToNow } from 'date-fns';

const RISK_BADGES = {
  low: 'badge-low',
  medium: 'badge-medium',
  high: 'badge-high',
  critical: 'badge-critical',
};

const CLAIM_TYPE_ICONS = {
  refund_claim: RefreshCcw,
  merchant_upload: ShoppingBag,
  delivery_proof: Truck,
};

// Demo data
const DEMO_ITEMS = Array.from({ length: 15 }, (_, i) => ({
  claim_id: `claim-${i + 1}`,
  claim_type: ['refund_claim', 'merchant_upload', 'delivery_proof'][i % 3],
  claim_title: [
    'Damaged food package claim', 'Chicken Tikka Masala photo',
    'Delivery confirmation #4521', 'Wrong item received',
    'Biryani menu image', 'Order delivery at doorstep',
    'Missing items complaint', 'Paneer dish upload',
    'Late delivery proof image', 'Suspicious refund request',
  ][i % 10],
  trust_score: Math.floor(20 + Math.random() * 75),
  fraud_probability: Math.random() * 0.9,
  risk_level: ['low', 'medium', 'high', 'critical'][Math.floor(Math.random() * 4)],
  is_flagged: Math.random() > 0.6,
  created_at: new Date(Date.now() - i * 3600000 * 12).toISOString(),
}));

export default function History() {
  const [items, setItems] = useState([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState('');
  const [riskFilter, setRiskFilter] = useState('');
  const [flaggedOnly, setFlaggedOnly] = useState(false);
  const navigate = useNavigate();
  const PAGE_SIZE = 10;

  useEffect(() => {
    fetchHistory();
  }, [page, riskFilter, flaggedOnly]);

  const fetchHistory = async () => {
    setLoading(true);
    try {
      const { data } = await analysisAPI.history({
        page,
        page_size: PAGE_SIZE,
        risk_level: riskFilter || undefined,
        is_flagged: flaggedOnly || undefined,
      });
      setItems(data.items);
      setTotal(data.total);
    } catch {
      setItems(DEMO_ITEMS);
      setTotal(DEMO_ITEMS.length);
    } finally {
      setLoading(false);
    }
  };

  const filtered = search
    ? items.filter(i =>
        i.claim_title?.toLowerCase().includes(search.toLowerCase()) ||
        i.claim_type?.includes(search.toLowerCase())
      )
    : items;

  const totalPages = Math.ceil(total / PAGE_SIZE);

  return (
    <div className="p-6 space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-display font-bold text-white">
            Analysis <span className="text-gradient-blue">History</span>
          </h1>
          <p className="text-white/50 text-sm mt-1">{total} analyses · {items.filter(i => i.is_flagged).length} flagged</p>
        </div>
      </div>

      {/* Filters */}
      <div className="glass-card p-4 flex flex-col sm:flex-row gap-3">
        <div className="relative flex-1">
          <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-white/30" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search claims..."
            className="cyber-input pl-9 text-sm py-2.5"
          />
        </div>
        <select
          value={riskFilter}
          onChange={(e) => { setRiskFilter(e.target.value); setPage(1); }}
          className="cyber-input text-sm py-2.5 w-full sm:w-auto"
        >
          <option value="">All Risk Levels</option>
          <option value="low">Low</option>
          <option value="medium">Medium</option>
          <option value="high">High</option>
          <option value="critical">Critical</option>
        </select>
        <button
          onClick={() => { setFlaggedOnly(!flaggedOnly); setPage(1); }}
          className={`flex items-center gap-2 px-4 py-2.5 rounded-xl border text-sm transition-all ${
            flaggedOnly
              ? 'bg-red-500/15 border-red-500/30 text-red-400'
              : 'bg-white/5 border-white/10 text-white/60 hover:text-white'
          }`}
        >
          <ShieldAlert size={14} />
          Flagged Only
        </button>
      </div>

      {/* Table */}
      <div className="glass-card overflow-hidden">
        {loading ? (
          <div className="p-12 flex items-center justify-center">
            <div className="w-8 h-8 border-2 border-neon-blue/30 border-t-neon-blue rounded-full animate-spin" />
          </div>
        ) : filtered.length === 0 ? (
          <div className="p-12 text-center">
            <Shield size={32} className="text-white/20 mx-auto mb-3" />
            <p className="text-white/50">No analyses found</p>
          </div>
        ) : (
          <div>
            {/* Table header */}
            <div className="grid grid-cols-12 gap-2 px-4 py-3 border-b border-white/8 text-white/40 text-xs font-medium uppercase tracking-wider">
              <div className="col-span-5">Claim</div>
              <div className="col-span-2 text-center">Trust Score</div>
              <div className="col-span-2 text-center">Risk Level</div>
              <div className="col-span-2 hidden md:block">Submitted</div>
              <div className="col-span-1 text-right">View</div>
            </div>

            {filtered.map((item, i) => {
              const ClaimIcon = CLAIM_TYPE_ICONS[item.claim_type] || RefreshCcw;
              const trustColor = item.trust_score > 70 ? '#22c55e' : item.trust_score > 40 ? '#f59e0b' : '#ef4444';

              return (
                <motion.div
                  key={item.claim_id}
                  initial={{ opacity: 0, y: 8 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: i * 0.03 }}
                  onClick={() => navigate(`/analysis/${item.claim_id}`)}
                  className="grid grid-cols-12 gap-2 items-center px-4 py-3.5 border-b border-white/5 hover:bg-white/5 cursor-pointer group transition-colors"
                >
                  <div className="col-span-5 flex items-center gap-3 min-w-0">
                    <div className="w-7 h-7 rounded-lg bg-white/8 flex items-center justify-center flex-shrink-0">
                      <ClaimIcon size={13} className="text-neon-blue" />
                    </div>
                    <div className="min-w-0">
                      <p className="text-white text-sm font-medium truncate group-hover:text-neon-blue transition-colors">
                        {item.claim_title}
                      </p>
                      <p className="text-white/30 text-xs">{item.claim_type?.replace('_', ' ')}</p>
                    </div>
                    {item.is_flagged && (
                      <div className="w-1.5 h-1.5 rounded-full bg-red-500 flex-shrink-0 animate-pulse" />
                    )}
                  </div>

                  <div className="col-span-2 text-center">
                    <span className="font-mono font-bold text-sm" style={{ color: trustColor }}>
                      {Math.round(item.trust_score)}/100
                    </span>
                  </div>

                  <div className="col-span-2 text-center">
                    <span className={RISK_BADGES[item.risk_level] || 'badge-low'}>
                      {item.risk_level?.toUpperCase()}
                    </span>
                  </div>

                  <div className="col-span-2 hidden md:flex items-center gap-1 text-white/40 text-xs">
                    <Clock size={11} />
                    {formatDistanceToNow(new Date(item.created_at), { addSuffix: true })}
                  </div>

                  <div className="col-span-1 flex justify-end">
                    <ChevronRight size={16} className="text-white/30 group-hover:text-neon-blue transition-colors" />
                  </div>
                </motion.div>
              );
            })}
          </div>
        )}
      </div>

      {/* Pagination */}
      {totalPages > 1 && (
        <div className="flex items-center justify-between">
          <p className="text-white/40 text-sm">
            Page {page} of {totalPages}
          </p>
          <div className="flex gap-2">
            <button
              onClick={() => setPage(p => Math.max(1, p - 1))}
              disabled={page === 1}
              className="px-3 py-1.5 rounded-lg bg-white/5 border border-white/10 text-white/60 hover:text-white disabled:opacity-40 disabled:cursor-not-allowed text-sm"
            >
              Previous
            </button>
            <button
              onClick={() => setPage(p => Math.min(totalPages, p + 1))}
              disabled={page === totalPages}
              className="px-3 py-1.5 rounded-lg bg-white/5 border border-white/10 text-white/60 hover:text-white disabled:opacity-40 disabled:cursor-not-allowed text-sm"
            >
              Next
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
