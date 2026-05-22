# FakeProof AI — Deployment Guide

## Cloud Deployment Options

### AWS EC2 (Recommended for Production)

#### 1. Infrastructure Setup

```bash
# Launch EC2 instance
# Recommended: t3.xlarge (4 vCPU, 16GB RAM) for ML workloads
# AMI: Ubuntu 22.04 LTS
# Storage: 50GB gp3 SSD

# Security Group rules:
# Port 80   (HTTP)
# Port 443  (HTTPS)
# Port 22   (SSH — restrict to your IP)
# Port 8000 (Backend — optional, for direct access)
```

#### 2. Server Setup

```bash
# Connect to EC2
ssh -i your-key.pem ubuntu@<EC2_IP>

# Install Docker
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker ubuntu
newgrp docker

# Install Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/download/v2.24.0/docker-compose-linux-x86_64" \
  -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose

# Clone repository
git clone <your-repo-url> /opt/fakeproof
cd /opt/fakeproof
```

#### 3. Configure Production Environment

```bash
# Copy and edit environment
cp backend/.env.example backend/.env
nano backend/.env
```

Critical production settings:
```bash
DEBUG=false
ENVIRONMENT=production
SECRET_KEY=$(python3 -c "import secrets; print(secrets.token_hex(32))")
DATABASE_URL=postgresql+asyncpg://fakeproof:<strong_password>@postgres:5432/fakeproofdb
CORS_ORIGINS=["https://yourdomain.com"]
```

#### 4. Launch

```bash
docker-compose up -d

# Check status
docker-compose ps
docker-compose logs -f backend
```

---

### GCP Cloud Run (Serverless)

```bash
# Build and push images to GCR
gcloud builds submit --tag gcr.io/<PROJECT_ID>/fakeproof-backend ./backend
gcloud builds submit --tag gcr.io/<PROJECT_ID>/fakeproof-frontend ./frontend

# Deploy backend
gcloud run deploy fakeproof-backend \
  --image gcr.io/<PROJECT_ID>/fakeproof-backend \
  --platform managed \
  --region us-central1 \
  --memory 4Gi \
  --cpu 2 \
  --allow-unauthenticated \
  --set-env-vars="DATABASE_URL=<CLOUD_SQL_URL>,SECRET_KEY=<KEY>"

# Deploy frontend
gcloud run deploy fakeproof-frontend \
  --image gcr.io/<PROJECT_ID>/fakeproof-frontend \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated
```

---

### Azure Container Instances

```bash
# Create resource group
az group create --name fakeproof-rg --location eastus

# Deploy to ACI
az container create \
  --resource-group fakeproof-rg \
  --name fakeproof-backend \
  --image <your-registry>/fakeproof-backend \
  --cpu 2 --memory 4 \
  --ports 8000 \
  --environment-variables \
    DATABASE_URL="<AZURE_POSTGRES_URL>" \
    SECRET_KEY="<KEY>"
```

---

## SSL/HTTPS Setup (Nginx + Let's Encrypt)

```bash
# Install Certbot
sudo apt install certbot python3-certbot-nginx

# Install Nginx on host (as reverse proxy)
sudo apt install nginx

# Configure /etc/nginx/sites-available/fakeproof:
server {
    server_name yourdomain.com;
    location / { proxy_pass http://localhost:80; }
    location /api/ { proxy_pass http://localhost:8000/api/; }
}

# Get SSL certificate
sudo certbot --nginx -d yourdomain.com

# Auto-renewal
sudo systemctl enable certbot.timer
```

---

## Scaling Considerations

### Horizontal Scaling (Load Balancer)
```yaml
# docker-compose.scale.yml
services:
  backend:
    deploy:
      replicas: 3
```

### FAISS in Production
For large-scale deployments (>1M images), replace FAISS CPU with:
- **Pinecone** — Managed vector database
- **Milvus** — Self-hosted with GPU acceleration
- **FAISS-GPU** — On GPU instances (NVIDIA A100)

### Database Scaling
- Enable **PgBouncer** connection pooling
- Add **read replicas** for analytics queries
- Enable **TimescaleDB** for audit log time-series

### ML Model Upgrades
| Current (Demo) | Production Upgrade |
|----------------|-------------------|
| CLIP ViT-B/32 (512-dim) | CLIP ViT-L/14 (768-dim) |
| FFT-based AI detector | Fine-tuned ResNet-50 classifier |
| Statistical compression | ELA (Error Level Analysis) |

---

## Monitoring

```bash
# Application logs
docker-compose logs -f backend

# Database stats
docker exec fakeproof_postgres psql -U fakeproof -d fakeproofdb \
  -c "SELECT * FROM fraud_summary LIMIT 10;"

# FAISS index stats
curl http://localhost:8000/admin/stats/system -H "Authorization: Bearer <token>"
```

---

## Backup Strategy

```bash
# Database backup (run daily via cron)
docker exec fakeproof_postgres pg_dump -U fakeproof fakeproofdb | \
  gzip > /backups/fakeproof_$(date +%Y%m%d).sql.gz

# Volume backup
docker run --rm -v fakeproof_app_data:/data \
  -v /backups:/backup alpine tar czf /backup/app_data_$(date +%Y%m%d).tar.gz /data
```
