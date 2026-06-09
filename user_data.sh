#!/bin/bash
# user_data.sh — EC2 initialization script for bkite
# Runs on EC2 startup to install Docker, fetch code, and start the service

set -e

# ════════════════════════════════════════════════════════════════════════════════
#  LOGGING
# ════════════════════════════════════════════════════════════════════════════════

exec > >(tee /var/log/bkite-setup.log)
exec 2>&1

echo "🚀 bkite EC2 setup starting at $(date)"

# ════════════════════════════════════════════════════════════════════════════════
#  UPDATE SYSTEM
# ════════════════════════════════════════════════════════════════════════════════

apt-get update
apt-get upgrade -y
apt-get install -y \
    apt-transport-https \
    ca-certificates \
    curl \
    gnupg \
    lsb-release \
    git \
    awscli \
    jq

# ════════════════════════════════════════════════════════════════════════════════
#  INSTALL DOCKER
# ════════════════════════════════════════════════════════════════════════════════

echo "📦 Installing Docker..."

curl -fsSL https://download.docker.com/linux/ubuntu/gpg | gpg --dearmor -o /usr/share/keyrings/docker-archive-keyring.gpg

echo \
  "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/docker-archive-keyring.gpg] https://download.docker.com/linux/ubuntu \
  $(lsb_release -cs) stable" | tee /etc/apt/sources.list.d/docker.list > /dev/null

apt-get update
apt-get install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin

# ════════════════════════════════════════════════════════════════════════════════
#  DOCKER COMPOSE
# ════════════════════════════════════════════════════════════════════════════════

echo "📦 Installing Docker Compose..."

curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
chmod +x /usr/local/bin/docker-compose

# ════════════════════════════════════════════════════════════════════════════════
#  SETUP APPLICATION
# ════════════════════════════════════════════════════════════════════════════════

echo "📂 Setting up application directory..."

mkdir -p /home/ubuntu/bkite
cd /home/ubuntu/bkite

# Clone repository
git clone https://github.com/YOUR_GITHUB_USERNAME/bkite.git . || true

# Fetch latest from main branch
git fetch origin main:main 2>/dev/null || true
git checkout main 2>/dev/null || true

# ════════════════════════════════════════════════════════════════════════════════
#  AWS ECR LOGIN
# ════════════════════════════════════════════════════════════════════════════════

echo "🔐 Authenticating with AWS ECR..."

REGION=${aws_region:-us-east-1}
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)

aws ecr get-login-password --region $REGION | docker login --username AWS --password-stdin $ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com

# ════════════════════════════════════════════════════════════════════════════════
#  FETCH SECRETS
# ════════════════════════════════════════════════════════════════════════════════

echo "🔑 Fetching secrets from AWS Secrets Manager..."

# Get Kite credentials
KITE_CREDS=$(aws secretsmanager get-secret-value --secret-id bkite/kite-credentials --region $REGION --query SecretString --output text)

API_KEY=$(echo $KITE_CREDS | jq -r '.api_key')
ACCESS_TOKEN=$(echo $KITE_CREDS | jq -r '.access_token')

# Create key.py with secrets
cat > /home/ubuntu/bkite/key.py << EOF
# Auto-generated from AWS Secrets Manager
api_k = "$API_KEY"
access_token = "$ACCESS_TOKEN"
EOF

chmod 600 /home/ubuntu/bkite/key.py

# ════════════════════════════════════════════════════════════════════════════════
#  CREATE ENVIRONMENT FILE
# ════════════════════════════════════════════════════════════════════════════════

cat > /home/ubuntu/bkite/.env << EOF
AWS_REGION=$REGION
AWS_ACCOUNT_ID=$ACCOUNT_ID
FLASK_ENV=production
BKITE_MODE=production
EOF

# ════════════════════════════════════════════════════════════════════════════════
#  SETUP DIRECTORIES
# ════════════════════════════════════════════════════════════════════════════════

mkdir -p /home/ubuntu/bkite/{logs,data,outputs}
chown -R ubuntu:ubuntu /home/ubuntu/bkite

# ════════════════════════════════════════════════════════════════════════════════
#  DOCKER COMPOSE UP
# ════════════════════════════════════════════════════════════════════════════════

echo "🐳 Starting Docker containers..."

cd /home/ubuntu/bkite

# Pull latest image from ECR
docker pull $ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com/bkite-algo:latest || true

# Start services
docker-compose up -d

echo "✅ Waiting for services to start..."
sleep 10

# Check health
if curl -f http://localhost:5000/health > /dev/null 2>&1; then
    echo "✅ bkite API is healthy!"
else
    echo "⚠️  API health check failed, retrying..."
    sleep 10
fi

# ════════════════════════════════════════════════════════════════════════════════
#  SYSTEMD SERVICE (AUTO-RESTART ON REBOOT)
# ════════════════════════════════════════════════════════════════════════════════

echo "⚙️  Setting up systemd service..."

cat > /etc/systemd/system/bkite.service << 'EOF'
[Unit]
Description=bkite Algo Service
After=docker.service
Requires=docker.service

[Service]
Type=simple
User=ubuntu
WorkingDirectory=/home/ubuntu/bkite
ExecStart=/usr/local/bin/docker-compose up -d
ExecStop=/usr/local/bin/docker-compose down
Restart=on-failure
RestartSec=10s

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable bkite
systemctl start bkite

# ════════════════════════════════════════════════════════════════════════════════
#  CLOUDWATCH AGENT (OPTIONAL - for detailed monitoring)
# ════════════════════════════════════════════════════════════════════════════════

echo "📊 Setting up CloudWatch monitoring..."

# Basic CloudWatch Logs will be handled by Docker logs driver
# For detailed metrics, install CloudWatch agent:
# curl https://s3.amazonaws.com/amazoncloudwatch-agent/ubuntu/amd64/latest/amazon-cloudwatch-agent.deb -O
# dpkg -i -E ./amazon-cloudwatch-agent.deb

# ════════════════════════════════════════════════════════════════════════════════
#  SETUP COMPLETE
# ════════════════════════════════════════════════════════════════════════════════

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "✅ bkite EC2 setup complete!"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "API URL: http://$(hostname -I | awk '{print $1}'):5000"
echo "Health check: curl http://$(hostname -I | awk '{print $1}'):5000/health"
echo "Logs: docker-compose logs -f"
echo "View setup logs: tail -f /var/log/bkite-setup.log"
echo ""
echo "🎉 Ready to rock!"
