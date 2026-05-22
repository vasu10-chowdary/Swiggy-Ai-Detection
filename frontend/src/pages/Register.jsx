/**
 * FakeProof AI — Register Page
 * Split-screen cybersecurity-themed registration page with:
 * - Left panel: animated branding, trust indicators, onboarding steps
 * - Right panel: glass card form with password strength indicator
 * - Full Name, Email, Password, Confirm Password, Department (optional)
 * - Animated password strength bar (Weak → Fair → Strong → Very Strong)
 * - Framer Motion animations on mount
 * - useAuth().register() for account creation
 * - react-hot-toast feedback
 */

import React, { useState, useMemo } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Shield,
  User,
  Mail,
  Lock,
  Eye,
  EyeOff,
  AlertCircle,
  ArrowRight,
  CheckCircle2,
  Loader2,
  Building2,
  Sparkles,
  ShieldCheck,
  Users,
  FileText,
  BadgeCheck,
  ChevronRight,
  Zap,
} from 'lucide-react';
import toast from 'react-hot-toast';
import { useAuth } from '../context/AuthContext';

// ─── Animation Variants ──────────────────────────────────────────────────────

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
  hidden: { opacity: 0, y: 20 },
  visible: (delay = 0) => ({
    opacity: 1,
    y: 0,
    transition: { duration: 0.45, ease: 'easeOut', delay },
  }),
};

const containerVariants = {
  hidden: { opacity: 0 },
  visible: {
    opacity: 1,
    transition: { staggerChildren: 0.1, delayChildren: 0.15 },
  },
};

const itemVariants = {
  hidden: { opacity: 0, y: 16 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.4, ease: 'easeOut' } },
};

// ─── Constants ────────────────────────────────────────────────────────────────

const DEPARTMENTS = [
  'Security Operations',
  'Forensics & Investigation',
  'Journalism & Media',
  'Legal & Compliance',
  'Government / Intelligence',
  'Research & Development',
  'Executive Leadership',
  'Other',
];

const ONBOARDING_STEPS = [
  { icon: User,       label: 'Create account',       desc: 'Fill in your details below'       },
  { icon: Mail,       label: 'Verify your email',     desc: 'Check your inbox for a link'      },
  { icon: ShieldCheck,label: 'Complete setup',         desc: 'Configure your workspace'         },
  { icon: Sparkles,   label: 'Start analyzing',        desc: 'Upload media for instant results' },
];

const TRUST_BADGES = [
  { label: 'SOC 2 Type II' },
  { label: 'GDPR Compliant' },
  { label: 'ISO 27001' },
  { label: 'HIPAA Ready' },
];

// ─── Password Strength Utilities ─────────────────────────────────────────────

/**
 * Evaluates password strength.
 * Returns: { score: 0-4, label, color, bgColor, percent }
 */
function evaluatePassword(pw) {
  if (!pw) return { score: 0, label: '', color: '', bgColor: '', percent: 0, checks: [] };

  const checks = [
    { test: pw.length >= 8,          label: 'At least 8 characters'  },
    { test: /[A-Z]/.test(pw),        label: 'Uppercase letter'        },
    { test: /[a-z]/.test(pw),        label: 'Lowercase letter'        },
    { test: /[0-9]/.test(pw),        label: 'Number'                  },
    { test: /[^A-Za-z0-9]/.test(pw), label: 'Special character'       },
  ];

  const passed = checks.filter(c => c.test).length;

  const levels = [
    { score: 0, label: '',           color: 'bg-white/10',        percent: 0   },
    { score: 1, label: 'Very Weak',  color: 'bg-red-500',         percent: 20  },
    { score: 2, label: 'Weak',       color: 'bg-orange-400',      percent: 40  },
    { score: 3, label: 'Fair',       color: 'bg-yellow-400',      percent: 60  },
    { score: 4, label: 'Strong',     color: 'bg-emerald-400',     percent: 80  },
    { score: 5, label: 'Very Strong',color: 'bg-green-400',       percent: 100 },
  ];

  const level = levels[passed] || levels[0];
  return { ...level, checks, passed };
}

// ─── Floating Orb ─────────────────────────────────────────────────────────────

function FloatingOrb({ cx, cy, size, color, delay = 0 }) {
  return (
    <motion.div
      className="absolute rounded-full pointer-events-none"
      style={{
        left: cx, top: cy, width: size, height: size,
        background: `radial-gradient(circle, ${color} 0%, transparent 70%)`,
        filter: 'blur(1px)',
      }}
      animate={{ y: [0, -18, 0], opacity: [0.3, 0.65, 0.3] }}
      transition={{ duration: 5 + delay, repeat: Infinity, ease: 'easeInOut', delay }}
    />
  );
}

// ─── Password Strength Bar ────────────────────────────────────────────────────

function PasswordStrengthBar({ password }) {
  const strength = useMemo(() => evaluatePassword(password), [password]);

  if (!password) return null;

  return (
    <motion.div
      className="mt-3 space-y-2"
      initial={{ opacity: 0, y: -8 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, y: -8 }}
      transition={{ duration: 0.25 }}
    >
      {/* Bar */}
      <div className="flex items-center gap-2">
        <div className="flex-1 neon-progress">
          <motion.div
            className={`h-full rounded-full transition-all duration-500 ${strength.color}`}
            style={{
              boxShadow: strength.percent >= 60
                ? '0 0 8px rgba(52,211,153,0.5)'
                : strength.percent >= 40
                  ? '0 0 8px rgba(251,191,36,0.4)'
                  : '0 0 8px rgba(239,68,68,0.4)',
            }}
            animate={{ width: `${strength.percent}%` }}
            transition={{ duration: 0.5, ease: 'easeOut' }}
          />
        </div>
        <span className={`text-xs font-semibold min-w-[72px] text-right
          ${strength.percent >= 80 ? 'text-emerald-400' :
            strength.percent >= 60 ? 'text-yellow-400' :
            strength.percent >= 40 ? 'text-orange-400' :
            'text-red-400'}`}>
          {strength.label}
        </span>
      </div>

      {/* Checklist */}
      <div className="grid grid-cols-2 gap-1">
        {strength.checks.map(({ test, label }) => (
          <motion.div
            key={label}
            className={`flex items-center gap-1.5 text-xs transition-colors duration-300 ${
              test ? 'text-emerald-400' : 'text-white/30'
            }`}
            animate={{ opacity: 1 }}
          >
            <CheckCircle2 className={`w-3 h-3 shrink-0 transition-all duration-300 ${
              test ? 'text-emerald-400 scale-110' : 'text-white/20'
            }`} />
            {label}
          </motion.div>
        ))}
      </div>
    </motion.div>
  );
}

// ─── Field Error Message ──────────────────────────────────────────────────────

function FieldError({ message }) {
  return (
    <AnimatePresence>
      {message && (
        <motion.p
          className="flex items-center gap-1.5 text-red-400 text-xs mt-1.5"
          initial={{ opacity: 0, y: -6 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0, y: -6 }}
          transition={{ duration: 0.2 }}
        >
          <AlertCircle className="w-3 h-3 shrink-0" />
          {message}
        </motion.p>
      )}
    </AnimatePresence>
  );
}

// ─── Labelled Input Wrapper ───────────────────────────────────────────────────

function InputLabel({ children }) {
  return (
    <label className="block text-xs font-semibold text-white/60
                      uppercase tracking-widest mb-2">
      {children}
    </label>
  );
}

// ─── Main Register Component ──────────────────────────────────────────────────

export default function Register() {
  const navigate = useNavigate();
  const { register } = useAuth();

  // ── Form State ──────────────────────────────────────────────────────────────
  const [form, setForm] = useState({
    fullName:   '',
    email:      '',
    password:   '',
    confirmPw:  '',
    department: '',
  });
  const [showPass,    setShowPass]    = useState(false);
  const [showConfirm, setShowConfirm] = useState(false);
  const [loading,     setLoading]     = useState(false);
  const [fieldErrors, setFieldErrors] = useState({});
  const [agreed,      setAgreed]      = useState(false);

  // ── Field Update Helper ─────────────────────────────────────────────────────
  const update = (field) => (e) => {
    setForm(prev => ({ ...prev, [field]: e.target.value }));
    if (fieldErrors[field]) setFieldErrors(prev => ({ ...prev, [field]: '' }));
  };

  // ── Validation ──────────────────────────────────────────────────────────────
  const validate = () => {
    const errs = {};
    if (!form.fullName.trim())
      errs.fullName = 'Full name is required';
    else if (form.fullName.trim().split(' ').length < 2)
      errs.fullName = 'Please enter your first and last name';

    if (!form.email.trim())
      errs.email = 'Email is required';
    else if (!/\S+@\S+\.\S+/.test(form.email))
      errs.email = 'Enter a valid email address';

    if (!form.password)
      errs.password = 'Password is required';
    else if (form.password.length < 8)
      errs.password = 'Password must be at least 8 characters';
    else if (evaluatePassword(form.password).passed < 3)
      errs.password = 'Password is too weak — add uppercase, numbers, or symbols';

    if (!form.confirmPw)
      errs.confirmPw = 'Please confirm your password';
    else if (form.password !== form.confirmPw)
      errs.confirmPw = 'Passwords do not match';

    if (!agreed)
      errs.agreed = 'You must accept the terms to continue';

    setFieldErrors(errs);
    return Object.keys(errs).length === 0;
  };

  // ── Submit ──────────────────────────────────────────────────────────────────
  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!validate()) {
      toast.error('Please fix the errors below', { icon: '⚠️' });
      return;
    }

    setLoading(true);
    try {
      await register({
        full_name:  form.fullName.trim(),
        email:      form.email.trim().toLowerCase(),
        password:   form.password,
        department: form.department || undefined,
      });
      // AuthContext already shows toast.success on success
      navigate('/login', { replace: true });
    } catch (err) {
      const msg =
        err?.response?.data?.detail ||
        err?.response?.data?.message ||
        err?.message ||
        'Registration failed. Please try again.';
      toast.error(msg, { icon: '❌' });
    } finally {
      setLoading(false);
    }
  };

  // ── Password Strength ───────────────────────────────────────────────────────
  const strength = useMemo(() => evaluatePassword(form.password), [form.password]);

  // ── Render ──────────────────────────────────────────────────────────────────
  return (
    <div className="min-h-screen flex bg-cyber-900 overflow-hidden">
      {/* Ambient orbs */}
      <div className="fixed inset-0 pointer-events-none z-0">
        <FloatingOrb cx="10%"  cy="10%"  size={320} color="rgba(168,85,247,0.08)"  delay={0} />
        <FloatingOrb cx="70%"  cy="55%"  size={380} color="rgba(0,212,255,0.07)"   delay={2} />
        <FloatingOrb cx="30%"  cy="85%"  size={260} color="rgba(168,85,247,0.05)"  delay={1} />
      </div>

      {/* ═══════════════════════════════════════════════════════════════════════
          LEFT PANEL — Branding + Onboarding Steps
      ═══════════════════════════════════════════════════════════════════════ */}
      <motion.div
        className="hidden lg:flex flex-col justify-between w-[48%] relative z-10
                   bg-gradient-to-br from-[#06092e] via-cyber-900 to-[#090520]
                   border-r border-white/5 px-14 py-12 overflow-hidden"
        variants={slideInLeft}
        initial="hidden"
        animate="visible"
      >
        <div className="absolute inset-0 cyber-grid-bg opacity-50 pointer-events-none" />

        {/* Logo */}
        <div className="relative z-10 flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-purple-500 to-cyan-500
                          flex items-center justify-center shadow-[0_0_20px_rgba(168,85,247,0.4)]">
            <Shield className="w-6 h-6 text-white" strokeWidth={2} />
          </div>
          <span className="text-xl font-bold tracking-tight">
            <span className="text-gradient-cyber">FakeProof</span>
            <span className="text-white/60 ml-1 font-normal">AI</span>
          </span>
        </div>

        {/* Center — Hero */}
        <motion.div
          className="relative z-10 text-center"
          variants={containerVariants}
          initial="hidden"
          animate="visible"
        >
          {/* Animated shield with purple tint */}
          <motion.div
            className="relative mb-10 flex justify-center"
            animate={{
              filter: [
                'drop-shadow(0 0 12px rgba(168,85,247,0.5))',
                'drop-shadow(0 0 28px rgba(168,85,247,0.9))',
                'drop-shadow(0 0 12px rgba(168,85,247,0.5))',
              ],
            }}
            transition={{ duration: 3.5, repeat: Infinity, ease: 'easeInOut' }}
          >
            <div className="relative w-32 h-32 rounded-3xl
                            bg-gradient-to-br from-purple-500/20 to-cyan-500/20
                            border border-purple-500/30 flex items-center justify-center
                            backdrop-blur-sm">
              <Users
                className="w-16 h-16 text-purple-400"
                strokeWidth={1.5}
                style={{ filter: 'drop-shadow(0 0 14px rgba(168,85,247,0.8))' }}
              />
              <div className="absolute inset-0 rounded-3xl overflow-hidden">
                <div className="scan-line" />
              </div>
            </div>
            <motion.div
              className="absolute -inset-3 rounded-[2.5rem] border border-purple-500/20"
              animate={{ rotate: 360 }}
              transition={{ duration: 14, repeat: Infinity, ease: 'linear' }}
            />
            <motion.div
              className="absolute -inset-6 rounded-[3rem] border border-cyan-500/10"
              animate={{ rotate: -360 }}
              transition={{ duration: 20, repeat: Infinity, ease: 'linear' }}
            />
          </motion.div>

          {/* Headline */}
          <motion.h1
            className="text-4xl font-extrabold leading-tight mb-3"
            variants={itemVariants}
          >
            <span className="text-gradient-purple">Join the Defence.</span>
            <br />
            <span className="text-white">Fight Misinformation.</span>
          </motion.h1>

          <motion.p
            className="text-white/50 text-sm leading-relaxed max-w-xs mx-auto"
            variants={itemVariants}
          >
            Create your free workspace and start detecting AI-generated media
            in seconds. No credit card required.
          </motion.p>

          {/* Stats */}
          <motion.div className="flex justify-center gap-8 mt-8" variants={itemVariants}>
            {[
              { value: '50K+', label: 'Analysts'   },
              { value: '180+', label: 'Countries'  },
              { value: 'Free', label: 'To Start'   },
            ].map(({ value, label }) => (
              <div key={label} className="text-center">
                <div className="text-2xl font-bold text-gradient-purple">{value}</div>
                <div className="text-xs text-white/40 mt-0.5">{label}</div>
              </div>
            ))}
          </motion.div>
        </motion.div>

        {/* Bottom — Onboarding steps */}
        <motion.div
          className="relative z-10 space-y-3"
          variants={containerVariants}
          initial="hidden"
          animate="visible"
        >
          <p className="text-xs font-semibold text-white/40 uppercase tracking-widest mb-4">
            Getting started is easy
          </p>
          {ONBOARDING_STEPS.map(({ icon: Icon, label, desc }, idx) => (
            <motion.div
              key={label}
              className="flex items-center gap-4 glass-card px-5 py-3.5 group
                         hover:border-purple-500/30 transition-all duration-300"
              variants={itemVariants}
              whileHover={{ x: 4 }}
            >
              {/* Step number */}
              <div className="w-8 h-8 rounded-full bg-purple-500/10 border border-purple-500/25
                              flex items-center justify-center shrink-0 text-xs font-bold
                              text-purple-400 group-hover:bg-purple-500/20 transition-colors">
                {idx + 1}
              </div>
              <Icon className="w-4 h-4 text-purple-400/70 shrink-0" />
              <div className="flex-1 min-w-0">
                <div className="text-sm font-semibold text-white/85">{label}</div>
                <div className="text-xs text-white/40 truncate">{desc}</div>
              </div>
              <ChevronRight className="w-4 h-4 text-white/15
                                       group-hover:text-purple-400/50 transition-colors shrink-0" />
            </motion.div>
          ))}

          {/* Trust badges */}
          <div className="flex flex-wrap gap-2 pt-2">
            {TRUST_BADGES.map(({ label }) => (
              <span
                key={label}
                className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full
                           bg-white/5 border border-white/10 text-xs text-white/40"
              >
                <BadgeCheck className="w-3 h-3 text-emerald-400/60" />
                {label}
              </span>
            ))}
          </div>
        </motion.div>
      </motion.div>

      {/* ═══════════════════════════════════════════════════════════════════════
          RIGHT PANEL — Register Form
      ═══════════════════════════════════════════════════════════════════════ */}
      <motion.div
        className="flex-1 flex items-center justify-center px-6 py-10 relative z-10
                   overflow-y-auto"
        variants={slideInRight}
        initial="hidden"
        animate="visible"
      >
        <div className="w-full max-w-lg">
          {/* Mobile logo */}
          <motion.div
            className="flex items-center gap-3 mb-8 lg:hidden justify-center"
            custom={0}
            variants={fadeInUp}
            initial="hidden"
            animate="visible"
          >
            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-purple-500 to-cyan-500
                            flex items-center justify-center
                            shadow-[0_0_20px_rgba(168,85,247,0.4)]">
              <Shield className="w-6 h-6 text-white" strokeWidth={2} />
            </div>
            <span className="text-xl font-bold">
              <span className="text-gradient-cyber">FakeProof</span>
              <span className="text-white/60 ml-1 font-normal">AI</span>
            </span>
          </motion.div>

          {/* Glass card */}
          <motion.div
            className="glass-card p-8 relative overflow-hidden"
            initial={{ opacity: 0, y: 40, scale: 0.97 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            transition={{ duration: 0.6, ease: [0.25, 0.46, 0.45, 0.94], delay: 0.2 }}
          >
            {/* Card scan line */}
            <div className="absolute inset-0 overflow-hidden rounded-2xl pointer-events-none">
              <div className="scan-line" />
            </div>

            {/* Corner accent */}
            <div className="absolute top-0 right-0 w-32 h-32 pointer-events-none">
              <div className="absolute top-4 right-4 w-20 h-20 rounded-full
                              bg-purple-500/5 blur-xl" />
            </div>

            {/* Header */}
            <div className="mb-7 relative z-10">
              <div className="flex items-center gap-2 mb-1">
                <div className="w-2 h-2 rounded-full bg-purple-400 animate-pulse" />
                <span className="text-xs text-purple-400/70 font-mono tracking-widest uppercase">
                  New Account Registration
                </span>
              </div>
              <h2 className="text-2xl font-bold text-white mt-2">Create your account</h2>
              <p className="text-white/45 text-sm mt-1">
                Join 50,000+ security professionals on FakeProof AI
              </p>
            </div>

            {/* Form */}
            <form onSubmit={handleSubmit} noValidate className="space-y-4 relative z-10">

              {/* ── Full Name ── */}
              <motion.div custom={0.35} variants={fadeInUp} initial="hidden" animate="visible">
                <InputLabel>Full Name <span className="text-red-400/70">*</span></InputLabel>
                <div className="relative">
                  <User className="absolute left-4 top-1/2 -translate-y-1/2
                                   w-4 h-4 text-white/30 pointer-events-none" />
                  <input
                    type="text"
                    autoComplete="name"
                    placeholder="Jane Smith"
                    value={form.fullName}
                    onChange={update('fullName')}
                    className={`cyber-input pl-11 ${
                      fieldErrors.fullName ? 'border-red-500/60' : ''
                    }`}
                  />
                </div>
                <FieldError message={fieldErrors.fullName} />
              </motion.div>

              {/* ── Email ── */}
              <motion.div custom={0.42} variants={fadeInUp} initial="hidden" animate="visible">
                <InputLabel>Email Address <span className="text-red-400/70">*</span></InputLabel>
                <div className="relative">
                  <Mail className="absolute left-4 top-1/2 -translate-y-1/2
                                   w-4 h-4 text-white/30 pointer-events-none" />
                  <input
                    type="email"
                    autoComplete="email"
                    placeholder="you@company.com"
                    value={form.email}
                    onChange={update('email')}
                    className={`cyber-input pl-11 ${
                      fieldErrors.email ? 'border-red-500/60' : ''
                    }`}
                  />
                </div>
                <FieldError message={fieldErrors.email} />
              </motion.div>

              {/* ── Department (optional) ── */}
              <motion.div custom={0.48} variants={fadeInUp} initial="hidden" animate="visible">
                <InputLabel>
                  Department{' '}
                  <span className="text-white/25 normal-case font-normal tracking-normal">
                    (optional)
                  </span>
                </InputLabel>
                <div className="relative">
                  <Building2 className="absolute left-4 top-1/2 -translate-y-1/2
                                        w-4 h-4 text-white/30 pointer-events-none" />
                  <select
                    value={form.department}
                    onChange={update('department')}
                    className="cyber-input pl-11 appearance-none cursor-pointer
                               [&>option]:bg-cyber-800 [&>option]:text-white"
                  >
                    <option value="">Select department…</option>
                    {DEPARTMENTS.map(d => (
                      <option key={d} value={d}>{d}</option>
                    ))}
                  </select>
                  <ChevronRight className="absolute right-4 top-1/2 -translate-y-1/2
                                           w-4 h-4 text-white/25 pointer-events-none rotate-90" />
                </div>
              </motion.div>

              {/* ── Password ── */}
              <motion.div custom={0.55} variants={fadeInUp} initial="hidden" animate="visible">
                <InputLabel>Password <span className="text-red-400/70">*</span></InputLabel>
                <div className="relative">
                  <Lock className="absolute left-4 top-1/2 -translate-y-1/2
                                   w-4 h-4 text-white/30 pointer-events-none" />
                  <input
                    type={showPass ? 'text' : 'password'}
                    autoComplete="new-password"
                    placeholder="Min. 8 characters"
                    value={form.password}
                    onChange={update('password')}
                    className={`cyber-input pl-11 pr-12 ${
                      fieldErrors.password ? 'border-red-500/60' : ''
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
                <FieldError message={fieldErrors.password} />
                {/* Password strength */}
                <AnimatePresence>
                  {form.password && <PasswordStrengthBar password={form.password} />}
                </AnimatePresence>
              </motion.div>

              {/* ── Confirm Password ── */}
              <motion.div custom={0.62} variants={fadeInUp} initial="hidden" animate="visible">
                <InputLabel>Confirm Password <span className="text-red-400/70">*</span></InputLabel>
                <div className="relative">
                  <Lock className="absolute left-4 top-1/2 -translate-y-1/2
                                   w-4 h-4 text-white/30 pointer-events-none" />
                  <input
                    type={showConfirm ? 'text' : 'password'}
                    autoComplete="new-password"
                    placeholder="Re-enter password"
                    value={form.confirmPw}
                    onChange={update('confirmPw')}
                    className={`cyber-input pl-11 pr-12 ${
                      fieldErrors.confirmPw
                        ? 'border-red-500/60'
                        : form.confirmPw && form.confirmPw === form.password
                          ? 'border-emerald-500/50'
                          : ''
                    }`}
                  />
                  <div className="absolute right-4 top-1/2 -translate-y-1/2 flex items-center gap-2">
                    {form.confirmPw && form.confirmPw === form.password && (
                      <motion.div
                        initial={{ scale: 0 }}
                        animate={{ scale: 1 }}
                        transition={{ type: 'spring', stiffness: 400 }}
                      >
                        <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                      </motion.div>
                    )}
                    <button
                      type="button"
                      onClick={() => setShowConfirm(v => !v)}
                      className="text-white/30 hover:text-white/70 transition-colors duration-200
                                 focus:outline-none"
                      tabIndex={-1}
                      aria-label={showConfirm ? 'Hide password' : 'Show password'}
                    >
                      {showConfirm ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                    </button>
                  </div>
                </div>
                <FieldError message={fieldErrors.confirmPw} />
              </motion.div>

              {/* ── Terms & Conditions ── */}
              <motion.div custom={0.68} variants={fadeInUp} initial="hidden" animate="visible">
                <label className="flex items-start gap-3 cursor-pointer group">
                  <div className="relative mt-0.5 shrink-0">
                    <input
                      type="checkbox"
                      checked={agreed}
                      onChange={e => {
                        setAgreed(e.target.checked);
                        if (fieldErrors.agreed) setFieldErrors(p => ({ ...p, agreed: '' }));
                      }}
                      className="sr-only peer"
                    />
                    <div className={`w-4 h-4 rounded border-2 transition-all duration-200 flex items-center justify-center
                      ${agreed
                        ? 'bg-cyan-500 border-cyan-500'
                        : 'bg-white/5 border-white/25 group-hover:border-white/40'
                      }`}>
                      {agreed && (
                        <motion.div
                          initial={{ scale: 0 }}
                          animate={{ scale: 1 }}
                          transition={{ type: 'spring', stiffness: 500 }}
                        >
                          <CheckCircle2 className="w-3 h-3 text-white" />
                        </motion.div>
                      )}
                    </div>
                  </div>
                  <span className="text-xs text-white/50 leading-relaxed
                                   group-hover:text-white/70 transition-colors duration-200">
                    I agree to the{' '}
                    <button type="button" className="text-cyan-400 hover:text-cyan-300
                                                     hover:underline underline-offset-2 transition-colors">
                      Terms of Service
                    </button>
                    {' '}and{' '}
                    <button type="button" className="text-cyan-400 hover:text-cyan-300
                                                     hover:underline underline-offset-2 transition-colors">
                      Privacy Policy
                    </button>
                    {' '}— including storage and processing of media for analysis.
                  </span>
                </label>
                <FieldError message={fieldErrors.agreed} />
              </motion.div>

              {/* ── Submit ── */}
              <motion.div custom={0.74} variants={fadeInUp} initial="hidden" animate="visible">
                <button
                  type="submit"
                  disabled={loading}
                  className="btn-neon w-full flex items-center justify-center gap-2 mt-2
                             disabled:opacity-60 disabled:cursor-not-allowed
                             disabled:hover:scale-100 disabled:hover:shadow-none
                             bg-gradient-to-r from-purple-600 to-cyan-500"
                >
                  {loading ? (
                    <>
                      <Loader2 className="w-4 h-4 animate-spin" />
                      <span>Creating account…</span>
                    </>
                  ) : (
                    <>
                      <Sparkles className="w-4 h-4" />
                      <span>Create Free Account</span>
                      <ArrowRight className="w-4 h-4" />
                    </>
                  )}
                </button>
              </motion.div>
            </form>

            {/* Feature highlight strip */}
            <motion.div
              className="relative z-10 mt-6 flex items-center justify-center gap-6
                         text-xs text-white/30"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ delay: 0.85 }}
            >
              {[
                { icon: ShieldCheck, label: 'No credit card' },
                { icon: FileText,    label: 'Free 14-day trial' },
                { icon: Zap,         label: 'Instant access' },
              ].map(({ icon: Icon, label }) => (
                <div key={label} className="flex items-center gap-1.5">
                  <Icon className="w-3 h-3 text-emerald-400/60" />
                  {label}
                </div>
              ))}
            </motion.div>

            {/* Login link */}
            <motion.p
              className="text-center text-sm text-white/40 mt-5 relative z-10"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ delay: 0.9 }}
            >
              Already have an account?{' '}
              <Link
                to="/login"
                className="text-cyan-400 hover:text-cyan-300 font-semibold
                           transition-colors duration-200 hover:underline underline-offset-2"
              >
                Sign in
              </Link>
            </motion.p>
          </motion.div>

          {/* Footer note */}
          <motion.p
            className="text-center text-xs text-white/20 mt-5"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 1 }}
          >
            🔒 Your data is encrypted end-to-end · We never sell your information
          </motion.p>
        </div>
      </motion.div>
    </div>
  );
}
