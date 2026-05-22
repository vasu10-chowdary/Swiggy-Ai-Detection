/**
 * FakeProof AI — Analysis Results Page
 * Full fraud detection report with heatmap, score breakdown, and explainability.
 */

import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import { CircularProgressbar, buildStyles } from 'react-circular-progressbar';
import 'react-circular-progressbar/dist/styles.css';
import {
  Shield, ShieldAlert, Brain, Copy, FileText, Zap,
  ChevronDown, ChevronRight, Download, ArrowLeft,
  CheckCircle, AlertTriangle, XCircle, Info, Eye
} from 'lucide-react';
import { analysisAPI } from '../services/api';

// ── Risk level config ─────────────────────────────────────────────────────────
const RISK_CONFIG = {
  low: {
    color: '#22c55e', bgColor: 'rgba(34,197,94,0.1)',
    borderColor: 'rgba(34,197,94,0.25)',
    label: 'LOW RISK', icon: CheckCircle, textClass: 'text-green-400',
  },
  medium: {
    color: '#f59e0b', bgColor: 'rgba(245,158,11,0.1)',
    borderColor: 'rgba(245,158,11,0.25)',
    label: 'MEDIUM RISK', icon: AlertTriangle, textClass: 'text-yellow-400',
  },
  high: {
    color: '#f97316', bgColor: 'rgba(249,115,22,0.1)',
    borderColor: 'rgba(249,115,22,0.25)',
    label: 'HIGH RISK', icon: AlertTriangle, textClass: 'text-orange-400',
  },
  critical: {
    color: '#ef4444', bgColor: 'rgba(239,68,68,0.1)',
    borderColor: 'rgba(239,68,68,0.3)',
    label: 'CRITICAL', icon: XCircle, textClass: 'text-red-400',
  },
};

const DETECTOR_META = {
  metadata: { label: 'Metadata Analysis', icon: FileText, color: '#00d4ff' },
  compression: { label: 'Compression Analysis', icon: Zap, color: '#a855f7' },
  ai_detector: { label: 'AI/GAN Detector', icon: Brain, color: '#f97316' },
  duplicate: { label: 'Duplicate Detection', icon: Copy, color: '#ec4899' },
  ocr: { label: 'OCR Text Analysis', icon: FileText, color: '#22c55e' },
  spatial: { label: 'Spatial Consistency', icon: Eye, color: '#f59e0b' },
};

// ── Demo data for when API is offline ─────────────────────────────────────────
const DEMO_DATA = {
  claim: {
    id: 'demo-claim-001',
    claim_type: 'refund_claim',
    title: 'Demo: Suspicious Refund Image',
    status: 'analyzed',
    original_filename: 'refund_photo.jpg',
    file_size_bytes: 2458624,
    created_at: new Date().toISOString(),
  },
  analysis: {
    trust_score: 23.5,
    fraud_probability: 0.847,
    ai_generated_probability: 0.72,
    duplicate_probability: 0.15,
    manipulation_probability: 0.81,
    confidence: 0.88,
    risk_level: 'critical',
    is_flagged: true,
    detector_scores: {
      metadata: { score: 0.75, confidence: 0.85, findings: ['No EXIF metadata found — commonly stripped from AI-generated images', 'Missing camera make/model'] },
      compression: { score: 0.82, confidence: 0.82, findings: ['Double JPEG compression fingerprint detected — image was re-saved after editing', 'Strong DCT block artifacts'] },
      ai_detector: { score: 0.91, confidence: 0.78, findings: ['Abnormal frequency spectrum detected — GAN artifact patterns found', 'Unnatural color distribution detected'] },
      duplicate: { score: 0.12, confidence: 0.9, findings: ['No duplicate images found in database'] },
      ocr: { score: 0.2, confidence: 0.75, findings: ['Extracted 12 words — no suspicious text patterns detected'] },
      spatial: { score: 0.65, confidence: 0.72, findings: ['Local texture variance inconsistency detected', 'Potential copy-paste cloning detected'] },
    },
    explanation_text: '🔴 CRITICAL: This image is ALMOST CERTAINLY FRAUDULENT\n\nTrust Score: 23/100. Fraud Probability: 84.7%. Immediate action required.\n\nDetection Evidence:\n• No EXIF metadata found — commonly stripped from AI-generated or edited images\n• Double JPEG compression fingerprint detected — image was likely re-saved after editing\n• Abnormal frequency spectrum detected — GAN-generated images have characteristic spectral peaks\n• Local texture variance inconsistency detected — suggests image regions may originate from different sources\n\nScore Breakdown:\n• AI Generation Likelihood: 72.0%\n• Duplicate/Reuse Likelihood: 15.0%\n• Manipulation Likelihood: 81.0%\n• Overall Confidence: 88%',
    anomaly_regions: [
      { x: 80, y: 40, width: 120, height: 100, label: 'Suspicious Region', confidence: 0.82, severity: 'critical' },
    ],
    processing_time_ms: 2847,
    model_version: '1.0.0',
    created_at: new Date().toISOString(),
  }
};

// ── Score Gauge Component ─────────────────────────────────────────────────────
function ScoreGauge({ value, label, color, size = 80 }) {
  return (
    <div className="flex flex-col items-center gap-2">
      <div style={{ width: size, height: size }}>
        <CircularProgressbar
          value={value}
          maxValue={100}
          text={`${Math.round(value)}%`}
          styles={buildStyles({
            pathColor: color,
            textColor: 'white',
            trailColor: 'rgba(255,255,255,0.08)',
            textSize: '22px',
          })}
        />
      </div>
      <p className="text-white/50 text-xs text-center">{label}</p>
    </div>
  );
}

// ── Detector Breakdown Row ────────────────────────────────────────────────────
function DetectorRow({ detectorKey, result }) {
  const [expanded, setExpanded] = useState(false);
  const meta = DETECTOR_META[detectorKey] || { label: detectorKey, icon: Shield, color: '#00d4ff' };
  const Icon = meta.icon;
  const scorePercent = result.score * 100;
  const riskColor = scorePercent > 70 ? '#ef4444' : scorePercent > 40 ? '#f59e0b' : '#22c55e';

  return (
    <div className="border border-white/8 rounded-xl overflow-hidden">
      <button
        onClick={() => setExpanded(!expanded)}
        className="w-full flex items-center gap-3 p-4 text-left hover:bg-white/5 transition-colors"
      >
        <div className="p-2 rounded-lg flex-shrink-0" style={{ background: `${meta.color}15` }}>
          <Icon size={14} style={{ color: meta.color }} />
        </div>
        <div className="flex-1 min-w-0">
          <p className="text-white text-sm font-medium">{meta.label}</p>
          <div className="flex items-center gap-2 mt-1">
            <div className="flex-1 h-1.5 bg-white/10 rounded-full overflow-hidden">
              <motion.div
                initial={{ width: 0 }}
                animate={{ width: `${scorePercent}%` }}
                transition={{ duration: 0.8, delay: 0.2 }}
                className="h-full rounded-full"
                style={{ background: riskColor }}
              />
            </div>
            <span className="text-white/60 text-xs flex-shrink-0">{scorePercent.toFixed(0)}%</span>
          </div>
        </div>
        <div className="flex items-center gap-2 flex-shrink-0">
          <span className="text-white/40 text-xs font-mono">{(result.confidence * 100).toFixed(0)}% conf</span>
          {expanded ? <ChevronDown size={14} className="text-white/40" /> : <ChevronRight size={14} className="text-white/40" />}
        </div>
      </button>

      <AnimatePresence>
        {expanded && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: 'auto', opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.2 }}
            className="border-t border-white/8 overflow-hidden"
          >
            <div className="p-4 space-y-2">
              {result.findings?.map((finding, i) => (
                <div key={i} className="flex items-start gap-2">
                  <div className="w-1.5 h-1.5 rounded-full mt-1.5 flex-shrink-0" style={{ background: meta.color }} />
                  <p className="text-white/60 text-xs">{finding}</p>
                </div>
              ))}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

export default function Analysis() {
  const { claimId } = useParams();
  const navigate = useNavigate();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [pollingCount, setPollingCount] = useState(0);

  useEffect(() => {
    fetchAnalysis();
  }, [claimId]);

  const fetchAnalysis = async () => {
    try {
      const res = await analysisAPI.get(claimId);
      setData(res.data);
      setLoading(false);
    } catch (err) {
      if (err.response?.status === 404 && pollingCount < 10) {
        // Analysis still in progress — poll every 2s
        setTimeout(() => {
          setPollingCount(c => c + 1);
          fetchAnalysis();
        }, 2000);
      } else {
        // Fall back to demo data
        setData(DEMO_DATA);
        setLoading(false);
      }
    }
  };

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[80vh] gap-6">
        <div className="relative">
          <div className="w-20 h-20 rounded-full border-2 border-neon-blue/20 border-t-neon-blue animate-spin" />
          <Shield size={24} className="absolute inset-0 m-auto text-neon-blue" />
        </div>
        <div className="text-center">
          <p className="text-white font-medium">Analyzing Image...</p>
          <p className="text-white/40 text-sm mt-1">Running {6} detection modules</p>
        </div>
        {/* Module progress indicators */}
        <div className="space-y-2 w-64">
          {Object.values(DETECTOR_META).map((meta, i) => (
            <motion.div
              key={meta.label}
              initial={{ opacity: 0, x: -20 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: i * 0.15 }}
              className="flex items-center gap-3"
            >
              <meta.icon size={12} style={{ color: meta.color }} />
              <span className="text-white/50 text-xs">{meta.label}</span>
              <div className="flex-1 h-px bg-white/10">
                <motion.div
                  className="h-px"
                  style={{ background: meta.color }}
                  initial={{ width: 0 }}
                  animate={{ width: '100%' }}
                  transition={{ duration: 1.5, delay: i * 0.2 }}
                />
              </div>
            </motion.div>
          ))}
        </div>
      </div>
    );
  }

  const { claim, analysis } = data;
  const riskConfig = RISK_CONFIG[analysis.risk_level] || RISK_CONFIG.low;
  const RiskIcon = riskConfig.icon;

  return (
    <div className="p-6 space-y-6">
      {/* Header */}
      <div className="flex items-start justify-between">
        <div className="flex items-start gap-3">
          <button
            onClick={() => navigate(-1)}
            className="p-2 rounded-xl bg-white/5 hover:bg-white/10 transition-colors mt-0.5"
          >
            <ArrowLeft size={16} className="text-white/60" />
          </button>
          <div>
            <h1 className="text-xl font-display font-bold text-white">{claim.title}</h1>
            <div className="flex items-center gap-3 mt-1">
              <span className="text-white/40 text-xs font-mono">{claim.claim_type?.replace('_', ' ').toUpperCase()}</span>
              <div className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-bold border`}
                style={{ color: riskConfig.color, borderColor: riskConfig.borderColor, background: riskConfig.bgColor }}>
                <RiskIcon size={10} />
                {riskConfig.label}
              </div>
            </div>
          </div>
        </div>
        <button
          onClick={() => window.print()}
          className="btn-ghost text-sm py-2 hidden md:flex items-center gap-2"
        >
          <Download size={14} />
          Export Report
        </button>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        {/* Main scores column */}
        <div className="xl:col-span-2 space-y-6">
          {/* Trust score banner */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="glass-card p-6 relative overflow-hidden"
            style={{ borderColor: riskConfig.borderColor }}
          >
            <div className="absolute inset-0 opacity-5" style={{ background: riskConfig.bgColor }} />
            <div className="relative flex flex-col sm:flex-row items-center gap-6">
              {/* Trust score circular gauge */}
              <div style={{ width: 120, height: 120, flexShrink: 0 }}>
                <CircularProgressbar
                  value={analysis.trust_score}
                  maxValue={100}
                  text={`${Math.round(analysis.trust_score)}`}
                  styles={buildStyles({
                    pathColor: riskConfig.color,
                    textColor: riskConfig.color,
                    trailColor: 'rgba(255,255,255,0.06)',
                    textSize: '28px',
                  })}
                />
              </div>
              <div className="flex-1 text-center sm:text-left">
                <div className="flex items-center gap-2 justify-center sm:justify-start mb-2">
                  <RiskIcon size={20} style={{ color: riskConfig.color }} />
                  <span className="font-display font-bold text-xl" style={{ color: riskConfig.color }}>
                    {riskConfig.label}
                  </span>
                </div>
                <p className="text-white font-medium mb-1">Trust Score: {analysis.trust_score.toFixed(1)}/100</p>
                <p className="text-white/60 text-sm">
                  Fraud Probability: <span className="font-semibold" style={{ color: riskConfig.color }}>
                    {(analysis.fraud_probability * 100).toFixed(1)}%
                  </span>
                </p>
                <p className="text-white/40 text-xs mt-2 font-mono">
                  Analyzed in {analysis.processing_time_ms ? `${(analysis.processing_time_ms / 1000).toFixed(1)}s` : 'N/A'}
                  {' · '}Model v{analysis.model_version}
                  {' · '}{(analysis.confidence * 100).toFixed(0)}% confidence
                </p>
              </div>
              {/* Score gauges */}
              <div className="flex gap-6">
                <ScoreGauge
                  value={analysis.ai_generated_probability * 100}
                  label="AI Generated"
                  color="#a855f7"
                  size={70}
                />
                <ScoreGauge
                  value={analysis.duplicate_probability * 100}
                  label="Duplicate"
                  color="#ec4899"
                  size={70}
                />
              </div>
            </div>
          </motion.div>

          {/* Detector breakdown */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.15 }}
            className="glass-card p-5"
          >
            <h2 className="font-semibold text-white mb-4 flex items-center gap-2">
              <Shield size={16} className="text-neon-blue" />
              Detection Module Breakdown
            </h2>
            <div className="space-y-3">
              {Object.entries(analysis.detector_scores || {}).map(([key, result]) => (
                <DetectorRow key={key} detectorKey={key} result={result} />
              ))}
            </div>
          </motion.div>

          {/* Explanation */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.2 }}
            className="glass-card p-5"
          >
            <h2 className="font-semibold text-white mb-4 flex items-center gap-2">
              <Info size={16} className="text-neon-purple" />
              AI Explanation
            </h2>
            <div className="bg-white/3 rounded-xl p-4">
              <pre className="text-white/70 text-sm whitespace-pre-wrap font-sans leading-relaxed">
                {analysis.explanation_text || 'No explanation generated.'}
              </pre>
            </div>
          </motion.div>
        </div>

        {/* Right sidebar */}
        <div className="space-y-6">
          {/* Heatmap */}
          <motion.div
            initial={{ opacity: 0, x: 20 }}
            animate={{ opacity: 1, x: 0 }}
            className="glass-card p-5"
          >
            <h2 className="font-semibold text-white mb-3 text-sm">Anomaly Heatmap</h2>
            <div className="rounded-xl overflow-hidden bg-black/30 relative">
              {analysis.heatmap_url ? (
                <img src={analysis.heatmap_url} alt="Fraud Heatmap" className="w-full" />
              ) : (
                <div className="h-48 flex items-center justify-center flex-col gap-2">
                  <div className="w-12 h-12 rounded-xl bg-neon-blue/10 flex items-center justify-center">
                    <Eye size={20} className="text-neon-blue" />
                  </div>
                  <p className="text-white/30 text-xs text-center">
                    Heatmap generated<br />after analysis
                  </p>
                </div>
              )}
            </div>
            {analysis.anomaly_regions?.length > 0 && (
              <div className="mt-3 space-y-2">
                <p className="text-white/50 text-xs font-medium">Flagged Regions</p>
                {analysis.anomaly_regions.map((region, i) => (
                  <div key={i} className="flex items-center justify-between text-xs">
                    <span className="text-white/60">{region.label}</span>
                    <span style={{ color: riskConfig.color }}>{(region.confidence * 100).toFixed(0)}%</span>
                  </div>
                ))}
              </div>
            )}
          </motion.div>

          {/* Claim details */}
          <motion.div
            initial={{ opacity: 0, x: 20 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: 0.1 }}
            className="glass-card p-5"
          >
            <h2 className="font-semibold text-white mb-3 text-sm">Claim Details</h2>
            <div className="space-y-3 text-xs">
              {[
                { label: 'Claim ID', value: (claim.id || 'N/A').slice(0, 16) + '...' },
                { label: 'Type', value: claim.claim_type?.replace('_', ' ') },
                { label: 'File', value: claim.original_filename },
                { label: 'Size', value: claim.file_size_bytes ? `${(claim.file_size_bytes / 1024 / 1024).toFixed(1)} MB` : 'N/A' },
                { label: 'Submitted', value: new Date(claim.created_at).toLocaleString() },
              ].map(({ label, value }) => (
                <div key={label} className="flex justify-between items-start gap-2">
                  <span className="text-white/40">{label}</span>
                  <span className="text-white/80 text-right break-all">{value}</span>
                </div>
              ))}
            </div>
          </motion.div>

          {/* OCR Results */}
          {analysis.extracted_text && (
            <motion.div
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: 0.2 }}
              className="glass-card p-5"
            >
              <h2 className="font-semibold text-white mb-3 text-sm">Extracted Text (OCR)</h2>
              <div className="bg-black/30 rounded-xl p-3 max-h-32 overflow-y-auto">
                <p className="text-white/60 text-xs font-mono">{analysis.extracted_text}</p>
              </div>
              {analysis.ocr_confidence && (
                <p className="text-white/30 text-xs mt-2">
                  Confidence: {(analysis.ocr_confidence * 100).toFixed(1)}%
                </p>
              )}
            </motion.div>
          )}
        </div>
      </div>
    </div>
  );
}
