/**
 * FakeProof AI — Login Page
 * Split-screen cybersecurity-themed authentication page with:
 * - Left panel: animated shield branding + feature bullets
 * - Right panel: glass card login form with cyber-input styling
 * - Framer Motion slide/fade animations on mount
 * - react-hot-toast error handling
 * - useAuth() for authentication actions
 */

import React, { useState, useEffect } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Shield,
  Mail,
  Lock,
  Eye,
  EyeOff,
  AlertCircle,
  ArrowRight,
  Zap,
  Brain,
  BarChart3,
  Globe,
  ChevronRight,
  Loader2,
} from 'lucide-react';
import toast from 'react-hot-toast';
import { useAuth } from '../context/AuthContext';

// ─── Animation Variants ──────────────────────────────────────────────────────

const containerVariants = {
  hidden: { opacity: 0 },
  visible: {
    opacity: 1,
    transition: { staggerChildren: 0.12, delayChildren: 0.1 },
  },
};

const slideInLeft = {
  hidden: { opacity: 0, x: -60 },
  visible: {
    opacity: 1,
    x: 0,
    transition: { duration: 0.7, ease: [0.25, 0.46, 0.45, 0.94] },
  },
};

const slideInRight = {
  hidden: { opacity: 0, x: 60 },
  visible: {
    opacity: 1,
    x: 0,
    transition: { duration: 0.7, ease: [0.25, 0.46, 0.45, 0.94] },
  },
};

const fadeInUp = {
  hidden: { opacity: 0, y: 24 },
  visible: {
    opacity: 1,
    y: 0,
    transition: { duration: 0.5, ease: 'easeOut' },
  },
};

const shieldPulse = {
  animate: {
    scale: [1, 1.06, 1],
    filter: [
      'drop-shadow(0 0 12px rgba(0,212,255,0.5))',
      'drop-shadow(0 0 28px rgba(0,212,255,0.9))',
      'drop-shadow(0 0 12px rgba(0,212,255,0.5))',
    ],
    transition: {
      duration: 3,
      repeat: Infinity,
      ease: 'easeInOut',
    },
  },
};

// ─── Feature Bullets ─────────────────────────────────────────────────────────

const features = [
  {
    icon: Brain,
    title: 'AI-Powered Detection',
    desc: 'Multi-modal deepfake analysis with 99.4% accuracy',
  },
  {
    icon: Zap,
    title: 'Real-Time Analysis',
    desc: 'Sub-second processing for images, video, and audio',
  },
  {
    icon: BarChart3,
    title: 'Forensic Reporting',
    desc: 'Court-admissible evidence reports with confidence scores',
  },
  {
    icon: Globe,
    title: 'Enterprise Scale',
    desc: 'Handles millions of media files with zero downtime',
  },
];

// ─── Floating Particle (decorative) ──────────────────────────────────────────

function FloatingOrb({ cx, cy, size, color, delay = 0 }) {
  return (
    <motion.div
      className="absolute rounded-full pointer-events-none"
      style={{
        left: cx,
        top: cy,
        width: size,
        height: size,
        background: `radial-gradient(circle, ${color} 0%, transparent 70%)`,
        filter: 'blur(1px)',
      }}
      animate={{
        y: [0, -20, 0],
        opacity: [0.3, 0.7, 0.3],
      }}
      transition={{
        duration: 5 + delay,
        repeat: Infinity,
        ease: 'easeInOut',
        delay,
      }}
    />
  );
}

// ─── Scan Line Component ──────────────────────────────────────────────────────

function ScanLine() {
  return (
    <div className="absolute inset-0 overflow-hidden rounded-full pointer-events-none">
      <div className="scan-line" />
    </div>
  );
}

// ─── Main Login Component ─────────────────────────────────────────────────────

export default function Login() {
  const navigate = useNavigate();
  const { login } = useAuth();

  // ── Form State ──────────────────────────────────────────────────────────────
  const [email, setEmail]         = useState('');
  const [password, setPassword]   = useState('');
  const [showPass, setShowPass]   = useState(false);
  const [loading, setLoading]     = useState(false);
  const [fieldErrors, setFieldErrors] = useState({});
  const [shakeForm, setShakeForm] = useState(false);

  // ── Validation ──────────────────────────────────────────────────────────────
  const validate = () => {
    const errs = {};
    if (!email.trim())           errs.email    = 'Email is required';
    else if (!/\S+@\S+\.\S+/.test(email)) errs.email = 'Enter a valid email';
    if (!password)               errs.password = 'Password is required';
    else if (password.length < 6) errs.password = 'Password must be ≥ 6 characters';
    setFieldErrors(errs);
    return Object.keys(errs).length === 0;
  };

  // ── Submit Handler ──────────────────────────────────────────────────────────
  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!validate()) {
      setShakeForm(true);
      setTimeout(() => setShakeForm(false), 600);
      return;
    }

    setLoading(true);
    try {
      await login(email, password);
      navigate('/dashboard', { replace: true });
    } catch (err) {
      const msg =
        err?.response?.data?.detail ||
        err?.response?.data?.message ||
        err?.message ||
        'Login failed. Please check your credentials.';
      toast.error(msg, { icon: '🔒' });
      setShakeForm(true);
      setTimeout(() => setShakeForm(false), 600);
    } finally {
      setLoading(false);
    }
  };

  // ── Demo Credentials Fill ───────────────────────────────────────────────────
  const fillDemo = () => {
    setEmail('admin@fakeproof.ai');
    setPassword('Admin123');
    setFieldErrors({});
    toast('Demo credentials filled ✨', { icon: '🧪' });
  };

  // ── Render ──────────────────────────────────────────────────────────────────
  return (
    <div className="min-h-screen flex bg-cyber-900 overflow-hidden">
      {/* ── Background ambient orbs ── */}
      <div className="fixed inset-0 pointer-events-none z-0">
        <FloatingOrb cx="5%"  cy="15%"  size={300} color="rgba(0,212,255,0.08)"   delay={0} />
        <FloatingOrb cx="75%" cy="60%"  size={400} color="rgba(168,85,247,0.07)"  delay={2} />
        <FloatingOrb cx="40%" cy="80%"  size={250} color="rgba(0,212,255,0.06)"   delay={1} />
      </div>

      {/* ═══════════════════════════════════════════════════════════════════════
          LEFT PANEL — Branding + Feature Bullets
      ═══════════════════════════════════════════════════════════════════════ */}
      <motion.div
        className="hidden lg:flex flex-col justify-between w-[52%] relative z-10
                   bg-gradient-to-br from-cyber-900 via-[#05102a] to-cyber-900
                   border-r border-white/5 px-14 py-12 overflow-hidden"
        variants={slideInLeft}
        initial="hidden"
        animate="visible"
      >
        {/* Cyber grid overlay */}
        <div className="absolute inset-0 cyber-grid-bg opacity-60 pointer-events-none" />

        {/* Top — Logo wordmark */}
        <div className="relative z-10">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-cyan-500 to-blue-600
                            flex items-center justify-center shadow-[0_0_20px_rgba(0,212,255,0.4)]">
              <Shield className="w-6 h-6 text-white" strokeWidth={2} />
            </div>
            <span className="text-xl font-bold tracking-tight">
              <span className="text-gradient-cyber">FakeProof</span>
              <span className="text-white/60 ml-1 font-normal">AI</span>
            </span>
          </div>
        </div>

        {/* Middle — Shield hero + headline */}
        <motion.div
          className="relative z-10 flex flex-col items-center text-center"
          variants={containerVariants}
          initial="hidden"
          animate="visible"
        >
          {/* Animated shield */}
          <motion.div
            className="relative mb-8"
            variants={shieldPulse}
            animate="animate"
          >
            {/* Outer glow ring */}
            <div className="absolute inset-0 scale-150 rounded-full
                            bg-gradient-to-br from-cyan-500/10 to-purple-500/10
                            blur-2xl" />
            {/* Shield icon */}
            <div className="relative w-36 h-36 rounded-3xl
                            bg-gradient-to-br from-cyan-500/20 to-blue-600/20
                            border border-cyan-500/30 flex items-center justify-center
                            backdrop-blur-sm">
              <Shield
                className="w-20 h-20 text-cyan-400"
                strokeWidth={1.5}
                style={{ filter: 'drop-shadow(0 0 16px rgba(0,212,255,0.7))' }}
              />
              {/* Inner scan line */}
              <div className="absolute inset-0 rounded-3xl overflow-hidden">
                <div className="scan-line" />
              </div>
            </div>
            {/* Rotating border ring */}
            <motion.div
              className="absolute -inset-3 rounded-[2.5rem] border border-cyan-500/20"
              animate={{ rotate: 360 }}
              transition={{ duration: 12, repeat: Infinity, ease: 'linear' }}
            />
            <motion.div
              className="absolute -inset-6 rounded-[3rem] border border-purple-500/10"
              animate={{ rotate: -360 }}
              transition={{ duration: 18, repeat: Infinity, ease: 'linear' }}
            />
          </motion.div>

          {/* Headline */}
          <motion.h1
            className="text-4xl font-extrabold leading-tight mb-3"
            variants={fadeInUp}
          >
            <span className="text-gradient-cyber">Detect Deepfakes.</span>
            <br />
            <span className="text-white">Protect Truth.</span>
          </motion.h1>

          <motion.p
            className="text-white/50 text-base leading-relaxed max-w-sm"
            variants={fadeInUp}
          >
            Enterprise-grade AI forensics platform for verifying media authenticity
            in real time — built for security teams, journalists, and legal professionals.
          </motion.p>

          {/* Stats row */}
          <motion.div
            className="flex gap-8 mt-8"
            variants={fadeInUp}
          >
            {[
              { value: '99.4%', label: 'Accuracy' },
              { value: '<1s',   label: 'Latency'  },
              { value: '10M+',  label: 'Analyzed' },
            ].map(({ value, label }) => (
              <div key={label} className="text-center">
                <div className="text-2xl font-bold text-gradient-blue">{value}</div>
                <div className="text-xs text-white/40 mt-0.5">{label}</div>
              </div>
            ))}
          </motion.div>
        </motion.div>

        {/* Bottom — Feature bullets */}
        <motion.div
          className="relative z-10 space-y-3"
          variants={containerVariants}
          initial="hidden"
          animate="visible"
        >
          {features.map(({ icon: Icon, title, desc }) => (
            <motion.div
              key={title}
              className="flex items-start gap-4 glass-card px-5 py-4 group
                         hover:border-cyan-500/30 transition-all duration-300"
              variants={fadeInUp}
              whileHover={{ x: 4 }}
            >
              <div className="w-9 h-9 rounded-xl bg-cyan-500/10 border border-cyan-500/20
                              flex items-center justify-center shrink-0 mt-0.5
                              group-hover:bg-cyan-500/20 transition-colors duration-300">
                <Icon className="w-4 h-4 text-cyan-400" />
              </div>
              <div>
                <div className="text-sm font-semibold text-white/90">{title}</div>
                <div className="text-xs text-white/45 mt-0.5 leading-relaxed">{desc}</div>
              </div>
              <ChevronRight className="w-4 h-4 text-white/20 ml-auto self-center
                                       group-hover:text-cyan-400/50 transition-colors duration-300 shrink-0" />
            </motion.div>
          ))}
        </motion.div>
      </motion.div>

      {/* ═══════════════════════════════════════════════════════════════════════
          RIGHT PANEL — Login Form
      ═══════════════════════════════════════════════════════════════════════ */}
      <motion.div
        className="flex-1 flex items-center justify-center px-6 py-12 relative z-10"
        variants={slideInRight}
        initial="hidden"
        animate="visible"
      >
        <div className="w-full max-w-md">
          {/* Mobile logo (visible only on small screens) */}
          <motion.div
            className="flex items-center gap-3 mb-8 lg:hidden justify-center"
            variants={fadeInUp}
            initial="hidden"
            animate="visible"
          >
            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-cyan-500 to-blue-600
                            flex items-center justify-center shadow-[0_0_20px_rgba(0,212,255,0.4)]">
              <Shield className="w-6 h-6 text-white" strokeWidth={2} />
            </div>
            <span className="text-xl font-bold">
              <span className="text-gradient-cyber">FakeProof</span>
              <span className="text-white/60 ml-1 font-normal">AI</span>
            </span>
          </motion.div>

          {/* Glass card form wrapper */}
          <motion.div
            className="glass-card p-8 relative overflow-hidden"
            initial={{ opacity: 0, y: 40, scale: 0.97 }}
            animate={shakeForm ? {
              x: [0, -10, 10, -10, 10, -5, 5, 0],
              opacity: 1, y: 0, scale: 1,
              transition: { duration: 0.5 },
            } : { opacity: 1, y: 0, scale: 1 }}
            transition={{ duration: 0.6, ease: [0.25, 0.46, 0.45, 0.94], delay: 0.2 }}
          >
            {/* Card scan line */}
            <div className="absolute inset-0 overflow-hidden rounded-2xl pointer-events-none">
              <div className="scan-line" />
            </div>

            {/* Corner accent */}
            <div className="absolute top-0 right-0 w-32 h-32 pointer-events-none">
              <div className="absolute top-4 right-4 w-16 h-16 rounded-full
                              bg-cyan-500/5 blur-xl" />
            </div>

            {/* Header */}
            <div className="mb-8 relative z-10">
              <div className="flex items-center gap-2 mb-1">
                <div className="w-2 h-2 rounded-full bg-cyan-400 animate-pulse" />
                <span className="text-xs text-cyan-400/70 font-mono tracking-widest uppercase">
                  Secure Access Portal
                </span>
              </div>
              <h2 className="text-2xl font-bold text-white mt-2">Welcome back</h2>
              <p className="text-white/45 text-sm mt-1">
                Sign in to your FakeProof AI workspace
              </p>
            </div>

            {/* Form */}
            <form onSubmit={handleSubmit} noValidate className="space-y-5 relative z-10">

              {/* Email field */}
              <motion.div variants={fadeInUp} initial="hidden" animate="visible"
                           transition={{ delay: 0.35 }}>
                <label className="block text-xs font-semibold text-white/60
                                   uppercase tracking-widest mb-2">
                  Email Address
                </label>
                <div className="relative">
                  <Mail className="absolute left-4 top-1/2 -translate-y-1/2
                                   w-4 h-4 text-white/30 pointer-events-none" />
                  <input
                    type="email"
                    autoComplete="email"
                    placeholder="you@company.com"
                    value={email}
                    onChange={(e) => {
                      setEmail(e.target.value);
                      if (fieldErrors.email) setFieldErrors(p => ({ ...p, email: '' }));
                    }}
                    className={`cyber-input pl-11 ${
                      fieldErrors.email ? 'border-red-500/60 focus:border-red-500/80' : ''
                    }`}
                  />
                </div>
                <AnimatePresence>
                  {fieldErrors.email && (
                    <motion.p
                      className="flex items-center gap-1.5 text-red-400 text-xs mt-1.5"
                      initial={{ opacity: 0, y: -6 }}
                      animate={{ opacity: 1, y: 0 }}
                      exit={{ opacity: 0, y: -6 }}
                    >
                      <AlertCircle className="w-3 h-3 shrink-0" />
                      {fieldErrors.email}
                    </motion.p>
                  )}
                </AnimatePresence>
              </motion.div>

              {/* Password field */}
              <motion.div variants={fadeInUp} initial="hidden" animate="visible"
                           transition={{ delay: 0.45 }}>
                <label className="block text-xs font-semibold text-white/60
                                   uppercase tracking-widest mb-2">
                  Password
                </label>
                <div className="relative">
                  <Lock className="absolute left-4 top-1/2 -translate-y-1/2
                                   w-4 h-4 text-white/30 pointer-events-none" />
                  <input
                    type={showPass ? 'text' : 'password'}
                    autoComplete="current-password"
                    placeholder="••••••••"
                    value={password}
                    onChange={(e) => {
                      setPassword(e.target.value);
                      if (fieldErrors.password) setFieldErrors(p => ({ ...p, password: '' }));
                    }}
                    className={`cyber-input pl-11 pr-12 ${
                      fieldErrors.password ? 'border-red-500/60 focus:border-red-500/80' : ''
                    }`}
                  />
                  <button
                    type="button"
                    onClick={() => setShowPass(v => !v)}
                    className="absolute right-4 top-1/2 -translate-y-1/2
                               text-white/30 hover:text-white/70 transition-colors duration-200
                               focus:outline-none"
                    tabIndex={-1}
                    aria-label={showPass ? 'Hide password' : 'Show password'}
                  >
                    {showPass ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                  </button>
                </div>
                <AnimatePresence>
                  {fieldErrors.password && (
                    <motion.p
                      className="flex items-center gap-1.5 text-red-400 text-xs mt-1.5"
                      initial={{ opacity: 0, y: -6 }}
                      animate={{ opacity: 1, y: 0 }}
                      exit={{ opacity: 0, y: -6 }}
                    >
                      <AlertCircle className="w-3 h-3 shrink-0" />
                      {fieldErrors.password}
                    </motion.p>
                  )}
                </AnimatePresence>
              </motion.div>

              {/* Remember / Forgot row */}
              <motion.div
                className="flex items-center justify-between"
                variants={fadeInUp}
                initial="hidden"
                animate="visible"
                transition={{ delay: 0.52 }}
              >
                <label className="flex items-center gap-2 cursor-pointer group">
                  <input
                    type="checkbox"
                    className="w-4 h-4 rounded bg-white/5 border border-white/20
                               accent-cyan-500 cursor-pointer"
                  />
                  <span className="text-xs text-white/50 group-hover:text-white/70
                                   transition-colors duration-200">
                    Remember me
                  </span>
                </label>
                <button
                  type="button"
                  className="text-xs text-cyan-400/70 hover:text-cyan-400
                             transition-colors duration-200"
                >
                  Forgot password?
                </button>
              </motion.div>

              {/* Submit button */}
              <motion.div
                variants={fadeInUp}
                initial="hidden"
                animate="visible"
                transition={{ delay: 0.58 }}
              >
                <button
                  type="submit"
                  disabled={loading}
                  className="btn-neon w-full flex items-center justify-center gap-2
                             disabled:opacity-60 disabled:cursor-not-allowed
                             disabled:hover:scale-100 disabled:hover:shadow-none"
                >
                  {loading ? (
                    <>
                      <Loader2 className="w-4 h-4 animate-spin" />
                      <span>Authenticating…</span>
                    </>
                  ) : (
                    <>
                      <span>Sign In</span>
                      <ArrowRight className="w-4 h-4" />
                    </>
                  )}
                </button>
              </motion.div>
            </form>

            {/* Divider */}
            <div className="flex items-center gap-3 my-6 relative z-10">
              <div className="flex-1 h-px bg-white/10" />
              <span className="text-xs text-white/30">or</span>
              <div className="flex-1 h-px bg-white/10" />
            </div>

            {/* Demo credentials */}
            <motion.button
              type="button"
              onClick={fillDemo}
              className="relative z-10 w-full group flex items-center gap-3
                         bg-white/3 hover:bg-white/6 border border-white/10
                         hover:border-cyan-500/30 rounded-xl px-4 py-3
                         transition-all duration-300"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ delay: 0.7 }}
              whileHover={{ scale: 1.01 }}
              whileTap={{ scale: 0.99 }}
            >
              <div className="w-8 h-8 rounded-lg bg-cyan-500/10 border border-cyan-500/20
                              flex items-center justify-center shrink-0">
                <Zap className="w-4 h-4 text-cyan-400" />
              </div>
              <div className="text-left">
                <div className="text-xs font-semibold text-white/70
                                group-hover:text-white transition-colors duration-200">
                  Use Demo Credentials
                </div>
                <div className="text-xs text-white/35 font-mono mt-0.5">
                  admin@fakeproof.ai · Admin123
                </div>
              </div>
              <ArrowRight className="w-4 h-4 text-white/20 ml-auto
                                    group-hover:text-cyan-400/60 group-hover:translate-x-1
                                    transition-all duration-300 shrink-0" />
            </motion.button>

            {/* Register link */}
            <motion.p
              className="text-center text-sm text-white/40 mt-6 relative z-10"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ delay: 0.75 }}
            >
              Don't have an account?{' '}
              <Link
                to="/register"
                className="text-cyan-400 hover:text-cyan-300 font-semibold
                           transition-colors duration-200 hover:underline
                           underline-offset-2"
              >
                Create account
              </Link>
            </motion.p>
          </motion.div>

          {/* Footer note */}
          <motion.p
            className="text-center text-xs text-white/25 mt-6"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 0.85 }}
          >
            🔒 256-bit AES encrypted · SOC 2 Type II certified · GDPR compliant
          </motion.p>
        </div>
      </motion.div>
    </div>
  );
}
