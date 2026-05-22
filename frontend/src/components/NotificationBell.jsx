/**
 * FakeProof AI — Notification Bell
 * Shows unread notification count with dropdown list.
 */

import React, { useState, useEffect, useRef } from 'react';
import { Bell, X, ShieldAlert, CheckCircle, AlertTriangle } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import { dashboardAPI } from '../services/api';
import { formatDistanceToNow } from 'date-fns';

const TYPE_ICONS = {
  critical: ShieldAlert,
  warning: AlertTriangle,
  success: CheckCircle,
  info: Bell,
};

const TYPE_COLORS = {
  critical: 'text-red-400',
  warning: 'text-orange-400',
  success: 'text-green-400',
  info: 'text-blue-400',
};

export default function NotificationBell() {
  const [notifications, setNotifications] = useState([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const [open, setOpen] = useState(false);
  const dropdownRef = useRef(null);

  useEffect(() => {
    fetchNotifications();
    const interval = setInterval(fetchNotifications, 30000); // Poll every 30s
    return () => clearInterval(interval);
  }, []);

  useEffect(() => {
    function handleClickOutside(e) {
      if (dropdownRef.current && !dropdownRef.current.contains(e.target)) {
        setOpen(false);
      }
    }
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const fetchNotifications = async () => {
    try {
      const { data } = await dashboardAPI.notifications();
      setNotifications(data.notifications || []);
      setUnreadCount(data.unread || 0);
    } catch {
      // Silent fail — demo mode
      setNotifications(DEMO_NOTIFICATIONS);
      setUnreadCount(2);
    }
  };

  return (
    <div className="relative" ref={dropdownRef}>
      <button
        id="notification-bell"
        onClick={() => setOpen(!open)}
        className="relative p-2 rounded-xl text-white/60 hover:text-white hover:bg-white/8 transition-all"
      >
        <Bell size={18} />
        {unreadCount > 0 && (
          <motion.span
            initial={{ scale: 0 }}
            animate={{ scale: 1 }}
            className="absolute -top-0.5 -right-0.5 w-4 h-4 rounded-full bg-red-500 text-white text-[9px] font-bold flex items-center justify-center"
          >
            {unreadCount > 9 ? '9+' : unreadCount}
          </motion.span>
        )}
      </button>

      <AnimatePresence>
        {open && (
          <motion.div
            initial={{ opacity: 0, y: 8, scale: 0.95 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 8, scale: 0.95 }}
            transition={{ duration: 0.15 }}
            className="absolute right-0 top-full mt-2 w-80 glass-card overflow-hidden z-50"
          >
            <div className="p-4 border-b border-white/10 flex items-center justify-between">
              <h3 className="font-semibold text-white text-sm">Notifications</h3>
              <button onClick={() => setOpen(false)} className="text-white/40 hover:text-white">
                <X size={14} />
              </button>
            </div>
            <div className="max-h-80 overflow-y-auto">
              {notifications.length === 0 ? (
                <div className="p-6 text-center text-white/40 text-sm">No notifications</div>
              ) : (
                notifications.map((n) => {
                  const Icon = TYPE_ICONS[n.type] || Bell;
                  return (
                    <div
                      key={n.id}
                      className={`p-4 border-b border-white/5 hover:bg-white/5 transition-colors ${!n.is_read ? 'bg-white/3' : ''}`}
                    >
                      <div className="flex gap-3">
                        <Icon size={16} className={`flex-shrink-0 mt-0.5 ${TYPE_COLORS[n.type] || 'text-blue-400'}`} />
                        <div className="flex-1 min-w-0">
                          <p className="text-white text-sm font-medium truncate">{n.title}</p>
                          <p className="text-white/50 text-xs mt-0.5 line-clamp-2">{n.message}</p>
                          <p className="text-white/30 text-[10px] mt-1">
                            {formatDistanceToNow(new Date(n.created_at), { addSuffix: true })}
                          </p>
                        </div>
                        {!n.is_read && (
                          <div className="w-2 h-2 rounded-full bg-neon-blue flex-shrink-0 mt-1.5" />
                        )}
                      </div>
                    </div>
                  );
                })
              )}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

// Demo notifications for when API is not running
const DEMO_NOTIFICATIONS = [
  {
    id: '1',
    title: '🚨 CRITICAL Risk Detected',
    message: 'Claim "Food delivery refund" scored Trust Score 12/100. Fraud Probability: 94.2%',
    type: 'critical',
    is_read: false,
    created_at: new Date(Date.now() - 5 * 60 * 1000).toISOString(),
  },
  {
    id: '2',
    title: '⚠️ HIGH Risk Detected',
    message: 'Merchant upload "Butter Chicken" shows AI generation artifacts. Score: 23/100',
    type: 'warning',
    is_read: false,
    created_at: new Date(Date.now() - 30 * 60 * 1000).toISOString(),
  },
  {
    id: '3',
    title: '✅ Analysis Complete',
    message: 'Delivery proof verified successfully. Trust Score: 87/100',
    type: 'success',
    is_read: true,
    created_at: new Date(Date.now() - 2 * 60 * 60 * 1000).toISOString(),
  },
];
