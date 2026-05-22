# 🛡️ FakeProof AI

**AI-powered image fraud detection platform for Swiggy Builders Club**

FakeProof AI is a production-grade system that detects AI-generated, manipulated, or reused images submitted across three Swiggy contexts: customer refund claims, merchant food uploads, and delivery proof images.

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────┐
│                    FRONTEND (React)                   │
│   Dashboard · Upload · Analysis · History · Admin     │
│        Framer Motion · TailwindCSS · Recharts         │
└────────────────────┬────────────────────────────────┘
                     │ REST API (JWT)
┌────────────────────▼────────────────────────────────┐
│                  BACKEND (FastAPI)                    │
│   Auth · Claims · Analysis · Dashboard · Admin        │
│          Rate Limiting · JWT · CORS · Logging         │
└─────┬──────────────┬────────────────┬───────────────┘
      │              │                │
┌─────▼─────┐  ┌─────▼─────┐  ┌─────▼──────────────┐
│ PostgreSQL │  │   FAISS   │  │   ML Pipeline      │
│  (Users,  │  │  Vector   │  │  Metadata · DCT    │
│  Claims,  │  │   Index   │  │  AI/GAN · OCR      │
│  Analysis)│  │           │  │  Duplicate · Grad- │
└───────────┘  └───────────┘  │  CAM Heatmaps      │
                               └────────────────────┘
```

---

## ✨ Features

### 🔍 Detection Pipeline (6 Modules)
| Module | Technique | Weight |
|--------|-----------|--------|
| **Metadata Analyzer** | EXIF parsing, GPS check, timestamp anomaly | 15% |
| **Compression Analyzer** | DCT block analysis, double-JPEG fingerprint | 20% |
| **AI/GAN Detector** | FFT frequency analysis, texture statistics | 25% |
| **Duplicate Detector** | CLIP embeddings + FAISS ANN | 20% |
| **OCR Analyzer** | Tesseract, regex text mismatch | 10% |
| **Spatial Consistency** | Edge coherence, cloning detection | 10% |

### 📊 Fraud Scoring
- **Trust Score** (0–100): Inverse of fraud probability
- **Fraud Probability** (0–100%): Weighted detection score
- **AI Generation Probability**: GAN/diffusion model likelihood
- **Duplicate Probability**: Semantic image reuse score
- **Risk Level**: Low / Medium / High / Critical

### 🎨 Frontend
- Dark cybersecurity aesthetic with glassmorphism cards
- Animated Grad-CAM heatmap overlays
- Real-time fraud metric counters with Framer Motion
- Recharts trend visualization dashboards
- Drag-and-drop upload with progress animations
- Admin panel with case review and audit logs

---

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- Node.js 18+
- PostgreSQL 14+
- (Optional) Tesseract OCR — `sudo apt install tesseract-ocr`
- (Optional) Docker + Docker Compose

---

### Option 1: Docker Compose (Recommended)

```bash
# Clone repository
cd FakeProof-AI

# Copy environment file
cp backend/.env.example backend/.env
# IMPORTANT: Edit backend/.env and set a strong SECRET_KEY

# Start all services
docker-compose up -d

# Services will start at:
# Frontend:  http://localhost:80
# Backend:   http://localhost:8000
# API Docs:  http://localhost:8000/docs
# PostgreSQL: localhost:5432
```

---

### Option 2: Manual Setup

#### Backend

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your PostgreSQL connection and a strong SECRET_KEY

# Start PostgreSQL and create database
createdb fakeproofdb
psql fakeproofdb < ../database/init.sql

# Run backend
uvicorn app.main:app --reload --port 8000
```

#### Frontend

```bash
cd frontend

# Install dependencies
npm install

# Start development server
npm run dev
# Runs at http://localhost:5173
```

---

## 🔑 Default Credentials

| Role | Email | Password |
|------|-------|----------|
| Admin | `admin@fakeproof.ai` | `Admin123` |

> ⚠️ **Change these immediately in production!**

---

## 📡 API Reference

Base URL: `http://localhost:8000/api/v1`

Interactive docs: `http://localhost:8000/docs`

### Authentication
```
POST /auth/register    Register new user
POST /auth/login       Login (returns JWT tokens)
POST /auth/refresh     Refresh access token
GET  /auth/me          Get current user profile
```

### Claims
```
POST   /claims/upload    Upload image for analysis
GET    /claims           List user's claims
GET    /claims/{id}      Get claim details
DELETE /claims/{id}      Delete claim
```

### Analysis
```
GET /analysis/{claim_id}     Get fraud analysis results
GET /analysis/heatmap/{fn}   Download heatmap image
GET /analysis/history/all    Get analysis history
```

### Dashboard
```
GET /dashboard/stats         KPI statistics
GET /dashboard/trends        Trend data (30-day default)
GET /dashboard/notifications User notifications
```

### Admin
```
GET   /admin/flagged          Flagged cases list
PATCH /admin/flagged/{id}     Approve/reject/escalate
GET   /admin/audit-logs       System audit trail
GET   /admin/stats/system     System-wide statistics
```

---

## 🧠 ML Pipeline Details

### AI/GAN Detection Approach
FakeProof AI uses classical computer vision features without requiring a pretrained GAN classifier:

1. **FFT Frequency Analysis** — GAN upsampling creates periodic spectral peaks
2. **Color Statistics** — Kurtosis and uniformity analysis per channel
3. **Texture Analysis** — Gradient noise level and smooth region detection
4. **Edge Coherence** — Over-sharp or unnaturally smooth object boundaries

### Duplicate Detection
1. **SHA-256 Hash** — Instant exact match
2. **Perceptual Hash (pHash/dHash)** — Near-duplicate pre-filter
3. **CLIP Embeddings + FAISS** — Semantic similarity search across all submitted images

### Explainability
- **Plain-language verdicts** — "CRITICAL: This image is ALMOST CERTAINLY FRAUDULENT"
- **Grad-CAM heatmap** — Visual anomaly overlay on original image
- **Per-detector reasoning** — Expandable findings for each detection module
- **Annotated regions** — Bounding boxes around suspicious areas

---

## 🐳 Docker Services

| Service | Image | Port | Description |
|---------|-------|------|-------------|
| `postgres` | postgres:16-alpine | 5432 | Main database |
| `backend` | Custom (Python 3.11) | 8000 | FastAPI app |
| `frontend` | Custom (Node 20 + Nginx) | 80 | React SPA |

---

## 🔧 Environment Variables

See [`backend/.env.example`](./backend/.env.example) for full documentation.

Key variables:
```bash
SECRET_KEY=<strong-random-32-byte-hex>
DATABASE_URL=postgresql+asyncpg://user:pass@host:5432/db
CLIP_MODEL_NAME=openai/clip-vit-base-patch32
FRAUD_HIGH_THRESHOLD=0.75
FRAUD_MEDIUM_THRESHOLD=0.45
```

---

## 📁 Project Structure

```
FakeProof-AI/
├── backend/
│   ├── app/
│   │   ├── api/routes/         # FastAPI route handlers
│   │   │   ├── auth.py         # Authentication endpoints
│   │   │   ├── claims.py       # Image upload & CRUD
│   │   │   ├── analysis.py     # Fraud results retrieval
│   │   │   ├── dashboard.py    # Statistics & trends
│   │   │   └── admin.py        # Admin panel endpoints
│   │   ├── core/
│   │   │   ├── config.py       # Pydantic settings
│   │   │   ├── database.py     # Async SQLAlchemy
│   │   │   └── security.py     # JWT & bcrypt
│   │   ├── models/             # SQLAlchemy ORM models
│   │   ├── schemas/            # Pydantic request/response
│   │   ├── services/           # Business logic layer
│   │   │   ├── claim_service.py    # Analysis orchestration
│   │   │   ├── faiss_service.py    # Vector index CRUD
│   │   │   └── report_service.py   # PDF generation
│   │   └── ml/                 # AI/ML pipeline
│   │       ├── pipeline.py         # Main orchestrator
│   │       ├── metadata_analyzer.py
│   │       ├── compression_analyzer.py
│   │       ├── ai_detector.py
│   │       ├── duplicate_detector.py
│   │       ├── ocr_analyzer.py
│   │       ├── spatial_analyzer.py
│   │       ├── scoring_engine.py
│   │       └── explainer.py
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── pages/
│   │   │   ├── Dashboard.jsx   # KPI + charts
│   │   │   ├── Upload.jsx      # Drag-and-drop uploader
│   │   │   ├── Analysis.jsx    # Full detection report
│   │   │   ├── History.jsx     # Analysis timeline
│   │   │   ├── Admin.jsx       # Case review + audit
│   │   │   ├── Login.jsx
│   │   │   └── Register.jsx
│   │   ├── components/
│   │   │   ├── Layout.jsx      # Sidebar + header
│   │   │   └── NotificationBell.jsx
│   │   ├── context/
│   │   │   └── AuthContext.jsx # Global auth state
│   │   └── services/
│   │       └── api.js          # Axios client + all APIs
│   ├── Dockerfile
│   ├── nginx.conf
│   └── package.json
├── database/
│   └── init.sql                # Full DDL with indexes
├── docs/
│   ├── API_REFERENCE.md
│   └── DEPLOYMENT_GUIDE.md
├── docker-compose.yml
└── README.md
```

---

## 🚢 Deployment

See [`docs/DEPLOYMENT_GUIDE.md`](./docs/DEPLOYMENT_GUIDE.md) for full cloud deployment instructions.

### Quick AWS EC2 Deploy
```bash
# Install Docker on EC2
curl -fsSL https://get.docker.com | sh

# Clone and configure
git clone <repo> && cd FakeProof-AI
cp backend/.env.example backend/.env
nano backend/.env  # Set production SECRET_KEY, DATABASE_URL

# Launch
docker-compose -f docker-compose.yml up -d
```

---

## 🔒 Security

- **JWT Authentication** — Stateless tokens with refresh rotation
- **bcrypt Password Hashing** — Work factor 12
- **CORS Configuration** — Whitelist-only origins
- **SQL Injection Prevention** — Parameterized queries via SQLAlchemy ORM
- **Rate Limiting** — slowapi middleware (100 req/60s default)
- **File Validation** — Extension + MIME type + size checks before storage
- **Audit Trail** — Every action logged with IP address

---

## 📄 License

MIT License — Built for Swiggy Builders Club Hackathon 2024

---

## 👥 Authors

FakeProof AI — Swiggy Builders Club Team
