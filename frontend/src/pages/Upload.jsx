/**
 * FakeProof AI — Upload Page
 * Drag-and-drop image upload with claim type selection and Framer Motion animations.
 */

import React, { useState, useCallback } from 'react';
import { useDropzone } from 'react-dropzone';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Upload as UploadIcon, Image, FileCheck, AlertCircle, X, Play,
  Shield, ShoppingBag, Truck, RefreshCcw, CheckCircle
} from 'lucide-react';

import { claimsAPI } from '../services/api';
import { useNavigate } from 'react-router-dom';
import toast from 'react-hot-toast';

const CLAIM_TYPES = [
  {
    id: 'refund_claim',
    label: 'Customer Refund Claim',
    icon: RefreshCcw,
    color: '#00d4ff',
    description: 'Verify images submitted with refund requests',
    example: 'Food quality complaints, wrong items, damaged packaging',
  },
  {
    id: 'merchant_upload',
    label: 'Merchant Food Upload',
    icon: ShoppingBag,
    color: '#a855f7',
    description: 'Validate menu item images from restaurant partners',
    example: 'Menu photos, dish presentations, promotional images',
  },
  {
    id: 'delivery_proof',
    label: 'Delivery Proof',
    icon: Truck,
    color: '#22c55e',
    description: 'Authenticate delivery confirmation images',
    example: 'Doorstep photos, handover pictures, drop-off evidence',
  },
];

const ACCEPTED_TYPES = {
  'image/jpeg': ['.jpg', '.jpeg'],
  'image/png': ['.png'],
  'image/webp': ['.webp'],
};

const MAX_FILE_SIZE = 20 * 1024 * 1024; // 20MB

export default function Upload() {
  const [selectedType, setSelectedType] = useState('refund_claim');
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState(null);
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [orderId, setOrderId] = useState('');
  const [uploadProgress, setUploadProgress] = useState(0);
  const [uploading, setUploading] = useState(false);
  const [uploadedClaimId, setUploadedClaimId] = useState(null);
  const navigate = useNavigate();

  const onDrop = useCallback((accepted, rejected) => {
    if (rejected.length) {
      const err = rejected[0].errors[0];
      if (err.code === 'file-too-large') {
        toast.error('File too large. Maximum size is 20MB');
      } else if (err.code === 'file-invalid-type') {
        toast.error('Invalid file type. Please upload JPG, PNG, or WebP');
      } else {
        toast.error(err.message);
      }
      return;
    }
    if (accepted.length) {
      const f = accepted[0];
      setFile(f);
      // Generate preview URL
      const url = URL.createObjectURL(f);
      setPreview(url);
      // Auto-fill title from filename
      if (!title) {
        setTitle(f.name.replace(/\.[^.]+$/, '').replace(/[-_]/g, ' '));
      }
    }
  }, [title]);

  const { getRootProps, getInputProps, isDragActive, isDragReject } = useDropzone({
    onDrop,
    accept: ACCEPTED_TYPES,
    maxSize: MAX_FILE_SIZE,
    multiple: false,
  });

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!file) { toast.error('Please select an image'); return; }
    if (!title.trim()) { toast.error('Please enter a title'); return; }

    const formData = new FormData();
    formData.append('file', file);
    formData.append('claim_type', selectedType);
    formData.append('title', title.trim());
    if (description) formData.append('description', description);
    if (orderId) formData.append('order_id', orderId);

    setUploading(true);
    setUploadProgress(0);

    try {
      const { data } = await claimsAPI.upload(formData, setUploadProgress);
      setUploadedClaimId(data.data?.claim_id);
      setUploadProgress(100);
      toast.success('Image uploaded! Analysis started 🔍');
    } catch (err) {
      setUploading(false);
      setUploadProgress(0);
    }
  };

  const removeFile = () => {
    setFile(null);
    if (preview) URL.revokeObjectURL(preview);
    setPreview(null);
    setUploadProgress(0);
    setUploadedClaimId(null);
    setUploading(false);
  };

  const selectedTypeInfo = CLAIM_TYPES.find(t => t.id === selectedType);

  if (uploadedClaimId) {
    return (
      <div className="p-6 flex items-center justify-center min-h-[80vh]">
        <motion.div
          initial={{ scale: 0.8, opacity: 0 }}
          animate={{ scale: 1, opacity: 1 }}
          className="glass-card p-10 text-center max-w-md w-full"
        >
          <motion.div
            initial={{ scale: 0 }}
            animate={{ scale: 1 }}
            transition={{ delay: 0.2, type: 'spring', stiffness: 300 }}
            className="w-20 h-20 rounded-full bg-green-500/20 flex items-center justify-center mx-auto mb-6"
          >
            <CheckCircle size={36} className="text-green-400" />
          </motion.div>
          <h2 className="text-2xl font-display font-bold text-white mb-2">Analysis Started!</h2>
          <p className="text-white/60 mb-2">Your image is being analyzed by the AI fraud detection pipeline.</p>
          <p className="text-white/40 text-sm mb-8 font-mono">Claim ID: {uploadedClaimId.slice(0, 8)}...</p>
          <div className="space-y-3">
            <button
              onClick={() => navigate(`/analysis/${uploadedClaimId}`)}
              className="btn-neon w-full"
            >
              View Analysis Results
            </button>
            <button
              onClick={() => {
                removeFile();
                setTitle('');
                setDescription('');
                setOrderId('');
              }}
              className="btn-ghost w-full"
            >
              Upload Another Image
            </button>
          </div>
        </motion.div>
      </div>
    );
  }

  return (
    <div className="p-6 max-w-5xl mx-auto">
      <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }}>
        <h1 className="text-2xl font-display font-bold text-white mb-1">
          Upload Image for <span className="text-gradient-blue">Fraud Analysis</span>
        </h1>
        <p className="text-white/50 text-sm mb-6">Submit an image to run the complete AI-powered detection pipeline</p>
      </motion.div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Left: Claim type + file upload */}
        <div className="space-y-6">
          {/* Claim type selector */}
          <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.1 }}>
            <label className="text-white/70 text-sm font-medium block mb-3">Select Claim Type</label>
            <div className="space-y-3">
              {CLAIM_TYPES.map((type) => (
                <button
                  key={type.id}
                  id={`claim-type-${type.id}`}
                  onClick={() => setSelectedType(type.id)}
                  className={`w-full p-4 rounded-xl border text-left transition-all duration-200 ${
                    selectedType === type.id
                      ? 'bg-white/8 border-opacity-50'
                      : 'bg-white/3 border-white/10 hover:bg-white/5'
                  }`}
                  style={selectedType === type.id ? {
                    borderColor: `${type.color}50`,
                    boxShadow: `0 0 15px ${type.color}15`,
                  } : {}}
                >
                  <div className="flex items-start gap-3">
                    <div
                      className="p-2 rounded-lg flex-shrink-0 mt-0.5"
                      style={{ background: `${type.color}20`, color: type.color }}
                    >
                      <type.icon size={16} />
                    </div>
                    <div>
                      <div className="flex items-center gap-2">
                        <p className="text-white font-medium text-sm">{type.label}</p>
                        {selectedType === type.id && (
                          <motion.div
                            initial={{ scale: 0 }}
                            animate={{ scale: 1 }}
                            className="w-1.5 h-1.5 rounded-full"
                            style={{ background: type.color }}
                          />
                        )}
                      </div>
                      <p className="text-white/50 text-xs mt-0.5">{type.description}</p>
                    </div>
                  </div>
                </button>
              ))}
            </div>
          </motion.div>

          {/* File dropzone */}
          <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.2 }}>
            <label className="text-white/70 text-sm font-medium block mb-3">
              Upload Image <span className="text-white/30">(JPG, PNG, WebP · Max 20MB)</span>
            </label>

            <AnimatePresence mode="wait">
              {!file ? (
                <motion.div
                  key="dropzone"
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  exit={{ opacity: 0 }}
                  {...getRootProps()}
                  className={`
                    relative border-2 border-dashed rounded-2xl p-8 text-center cursor-pointer transition-all duration-200
                    ${isDragActive && !isDragReject ? 'border-neon-blue/60 bg-neon-blue/5' : ''}
                    ${isDragReject ? 'border-red-500/60 bg-red-500/5' : ''}
                    ${!isDragActive ? 'border-white/20 hover:border-neon-blue/40 hover:bg-white/3' : ''}
                  `}
                >
                  <input {...getInputProps()} id="file-upload" />
                  <motion.div
                    animate={{ y: isDragActive ? -4 : 0 }}
                    transition={{ type: 'spring', stiffness: 400 }}
                  >
                    <div className={`w-14 h-14 rounded-2xl mx-auto mb-4 flex items-center justify-center ${
                      isDragReject ? 'bg-red-500/20' : 'bg-neon-blue/10'
                    }`}>
                      {isDragReject ? (
                        <AlertCircle size={24} className="text-red-400" />
                      ) : (
                        <UploadIcon size={24} className="text-neon-blue" />
                      )}
                    </div>
                    <p className="text-white font-medium mb-1">
                      {isDragActive
                        ? (isDragReject ? 'Invalid file type' : 'Drop to upload')
                        : 'Drag & drop image here'
                      }
                    </p>
                    <p className="text-white/40 text-sm">or click to browse files</p>
                  </motion.div>
                </motion.div>
              ) : (
                <motion.div
                  key="preview"
                  initial={{ opacity: 0, scale: 0.95 }}
                  animate={{ opacity: 1, scale: 1 }}
                  exit={{ opacity: 0 }}
                  className="relative rounded-2xl overflow-hidden border border-white/10"
                >
                  <img
                    src={preview}
                    alt="Preview"
                    className="w-full h-48 object-cover"
                  />
                  <div className="absolute inset-0 bg-gradient-to-t from-black/70 to-transparent" />
                  <div className="absolute bottom-0 left-0 right-0 p-3 flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <FileCheck size={14} className="text-green-400" />
                      <span className="text-white text-xs truncate max-w-[150px]">{file.name}</span>
                      <span className="text-white/50 text-xs">({(file.size / 1024 / 1024).toFixed(1)}MB)</span>
                    </div>
                    <button
                      onClick={(e) => { e.preventDefault(); removeFile(); }}
                      className="w-6 h-6 rounded-full bg-red-500/80 flex items-center justify-center hover:bg-red-500 transition-colors"
                    >
                      <X size={12} className="text-white" />
                    </button>
                  </div>
                  {uploading && (
                    <motion.div
                      className="absolute bottom-0 left-0 h-1 bg-gradient-to-r from-cyan-500 to-blue-500"
                      initial={{ width: 0 }}
                      animate={{ width: `${uploadProgress}%` }}
                      transition={{ ease: 'easeOut' }}
                    />
                  )}
                </motion.div>
              )}
            </AnimatePresence>
          </motion.div>
        </div>

        {/* Right: Form fields */}
        <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.3 }}>
          <form onSubmit={handleSubmit} className="glass-card p-6 space-y-5 h-full">
            <h2 className="font-semibold text-white">Claim Details</h2>

            <div>
              <label className="text-white/70 text-sm block mb-1.5">
                Title <span className="text-red-400">*</span>
              </label>
              <input
                id="claim-title"
                type="text"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="e.g., Missing item from Order #SWG123456"
                className="cyber-input"
                maxLength={500}
                required
              />
            </div>

            <div>
              <label className="text-white/70 text-sm block mb-1.5">Order ID (Optional)</label>
              <input
                id="claim-order-id"
                type="text"
                value={orderId}
                onChange={(e) => setOrderId(e.target.value)}
                placeholder="e.g., SWG20241122001"
                className="cyber-input"
                maxLength={100}
              />
            </div>

            <div>
              <label className="text-white/70 text-sm block mb-1.5">Description (Optional)</label>
              <textarea
                id="claim-description"
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="Additional context about this image submission..."
                className="cyber-input resize-none"
                rows={4}
                maxLength={2000}
              />
              <p className="text-white/30 text-xs mt-1 text-right">{description.length}/2000</p>
            </div>

            {/* Detection pipeline preview */}
            <div className="rounded-xl bg-white/3 border border-white/8 p-4">
              <p className="text-white/60 text-xs font-medium mb-3">Detection Pipeline</p>
              <div className="space-y-1.5">
                {[
                  'EXIF Metadata Analysis',
                  'Compression Artifact Detection',
                  'AI/GAN Generation Analysis',
                  'CLIP Duplicate Detection',
                  'OCR Text Extraction',
                  'Spatial Consistency Check',
                ].map((step, i) => (
                  <div key={step} className="flex items-center gap-2">
                    <div className="w-5 h-5 rounded flex items-center justify-center bg-neon-blue/10 text-neon-blue text-[10px] font-mono font-bold flex-shrink-0">
                      {i + 1}
                    </div>
                    <span className="text-white/50 text-xs">{step}</span>
                  </div>
                ))}
              </div>
            </div>

            <button
              id="submit-analysis"
              type="submit"
              disabled={!file || !title.trim() || uploading}
              className={`w-full py-3 rounded-xl font-semibold transition-all duration-300 flex items-center justify-center gap-2
                ${file && title.trim() && !uploading
                  ? 'bg-gradient-to-r from-cyan-500 to-blue-600 text-white hover:shadow-neon-blue hover:scale-[1.02] active:scale-[0.98]'
                  : 'bg-white/10 text-white/40 cursor-not-allowed'
                }
              `}
            >
              {uploading ? (
                <>
                  <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                  Uploading... {uploadProgress}%
                </>
              ) : (
                <>
                  <Play size={16} />
                  Start Fraud Analysis
                </>
              )}
            </button>
          </form>
        </motion.div>
      </div>
    </div>
  );
}
