# 🚀 bkite PRODUCTION DEPLOYMENT GUIDE

Complete step-by-step guide to deploy the bkite trading tool on AWS with GitHub Actions CI/CD.

---

## 📋 TABLE OF CONTENTS

1. [Architecture Overview](#architecture-overview)
2. [Prerequisites](#prerequisites)
3. [Phase 1: AWS Account Setup](#phase-1-aws-account-setup)
4. [Phase 2: GitHub Setup](#phase-2-github-setup)
5. [Phase 3: Terraform Deployment](#phase-3-terraform-deployment)
6. [Phase 4: GitHub Actions Configuration](#phase-4-github-actions-configuration)
7. [Phase 5: Local GUI Setup](#phase-5-local-gui-setup)
8. [Monitoring & Debugging](#monitoring--debugging)
9. [Troubleshooting](#troubleshooting)

---

## 🏗️ ARCHITECTURE OVERVIEW

```
┌─────────────────┐
│  GitHub Repo    │
│  (Your code)    │
└────────┬────────┘
         │
         ▼ (push)
┌─────────────────────────┐
│  GitHub Actions CI/CD   │
│  • Test                 │
│  • Build Docker         │
│  • Push to ECR          │
└────────┬────────────────┘
         │
         ▼ (deploy)
┌──────────────────────────────────┐
│  AWS ECR (Docker Registry)       │
│  Stores container images         │
└────────┬─────────────────────────┘
         │
         ▼ (pull latest)
┌──────────────────────────────────┐
│  AWS EC2 (t3.micro)              │
│  • Runs Docker container         │
│  • Flask API (5000)              │
│  • STG1/STG2 engines             │
│  • Auto-restart on failure       │
└──────────────────────────────────┘
         ↑
         │ (fetch secrets)
┌──────────────────────────────────┐
│  AWS Secrets Manager             │
│  • Kite API key                  │
│  • Access token                  │
└──────────────────────────────────┘
         │
         ▼ (upload logs/data)
┌──────────────────────────────────┐
│  AWS S3 (Storage)                │
│  • Trade logs (CSV/Excel)        │
│  • Backtest results              │
│  • Auto-archive after 90 days    │
└──────────────────────────────────┘
```

Your local GUI connects to EC2's API to see live trade results.

---

## ✅ PREREQUISITES

**You need:**
- GitHub account (free)
- AWS account (free tier eligible)
- Terraform (free, CLI tool)
- AWS CLI (free, CLI tool)
- Docker (free, optional for local testing)
- Git (free)
- Kite API credentials (from your broker)
- ~15 minutes

---

## 🔐 PHASE 1: AWS ACCOUNT SETUP

### Step 1.1: Create AWS Account

1. Go to https://aws.amazon.com
2. Click "Create AWS Account"
3. Enter email, password, AWS account name
4. Provide billing info (won't charge for free tier)
5. Verify phone number
6. Select support plan: **Free tier Support**
7. Confirm

### Step 1.2: Generate AWS Access Keys

1. Log in to AWS Console
2. Go to **IAM** → **Users** → **Your User** → **Security Credentials**
3. Click "Create access key"
4. Select "Command Line Interface (CLI)"
5. Check the acknowledgment box
6. Click "Create access key"
7. **SAVE** these values:
   - Access Key ID
   - Secret Access Key

⚠️ **Never commit these to GitHub!**

### Step 1.3: Install AWS CLI

```bash
# macOS
brew install awscli

# Windows (PowerShell)
msiexec.exe /i https://awscli.amazonaws.com/AWSCLIV2.msi

# Ubuntu/Debian
sudo apt-get install awscli
```

### Step 1.4: Configure AWS CLI

```bash
aws configure

# When prompted, enter:
# AWS Access Key ID: [paste from step 1.2]
# AWS Secret Access Key: [paste from step 1.2]
# Default region: us-east-1
# Default output format: json
```

Verify:
```bash
aws sts get-caller-identity
# Should show your account info
```

---

## 📝 PHASE 2: GITHUB SETUP

### Step 2.1: Create GitHub Repository

1. Go to https://github.com/new
2. Repository name: `bkite` (or your choice)
3. Description: "Trading algo deployment with CI/CD"
4. Select **Public** (for free private repos use GitHub free tier)
5. Add `.gitignore`: select Python
6. Create repository

### Step 2.2: Clone & Upload Code

```bash
git clone https://github.com/YOUR_USERNAME/bkite.git
cd bkite

# Copy all your code files:
cp -r /path/to/toolgui/algo ./
cp -r /path/to/toolgui/api ./
cp Dockerfile .
cp docker-compose.yml .
cp requirements.txt .
cp -r terraform ./
cp .github/workflows/deploy.yml .

# Add all files
git add .

# Commit
git commit -m "Initial commit: bkite production setup"

# Push
git push origin main
```

### Step 2.3: GitHub Secrets (for Actions)

1. Go to your repo → **Settings** → **Secrets and Variables** → **Actions**
2. Click "New repository secret" and add:

```
Name: AWS_ACCOUNT_ID
Value: (get from: aws sts get-caller-identity | jq .Account)

Name: AWS_ROLE_ARN
Value: (will get from Terraform output later)

Name: EC2_PUBLIC_IP
Value: (will get from Terraform output later)

Name: EC2_PRIVATE_KEY
Value: (will get from Terraform output later - the .pem file content)

Name: AWS_REGION
Value: us-east-1
```

---

## 🏗️ PHASE 3: TERRAFORM DEPLOYMENT

### Step 3.1: Install Terraform

```bash
# macOS
brew install terraform

# Windows (PowerShell)
choco install terraform

# Ubuntu/Debian
sudo apt-get install terraform
```

Verify:
```bash
terraform --version
# Should show version
```

### Step 3.2: Edit Terraform Variables

Create `terraform/terraform.tfvars`:

```hcl
aws_region          = "us-east-1"
environment         = "prod"
ec2_instance_type   = "t3.micro"  # Free tier eligible

# Your Kite credentials (will be stored in Secrets Manager)
kite_api_key        = "YOUR_KITE_API_KEY"
kite_access_token   = "YOUR_KITE_ACCESS_TOKEN"

# GitHub token for deployment (create at github.com/settings/tokens)
github_token        = "YOUR_GITHUB_PERSONAL_ACCESS_TOKEN"
```

### Step 3.3: Create GitHub Personal Token

1. Go to https://github.com/settings/tokens/new
2. Token name: `bkite-deploy`
3. Expiration: 90 days
4. Scopes: select `repo` (full control of repositories)
5. Generate token
6. Copy the token (you'll only see it once!)
7. Paste into `terraform.tfvars`

### Step 3.4: Initialize Terraform

```bash
cd terraform

terraform init
# Downloads AWS provider plugin

terraform plan
# Shows what will be created (review carefully!)
```

You should see:
- 1 VPC
- 1 Subnet
- 1 Internet Gateway
- 1 Security Group
- 1 EC2 instance
- 1 IAM role
- 1 S3 bucket
- 1 ECR repository
- Secrets Manager
- CloudWatch logs

### Step 3.5: Deploy Infrastructure

```bash
terraform apply
# Shows the plan again, type 'yes' to confirm

# Wait ~3-5 minutes for EC2 to launch and run user_data.sh
```

⏰ **This takes time** — EC2 is downloading packages, installing Docker, pulling code, etc.

### Step 3.6: Save Terraform Outputs

```bash
# Get values needed for GitHub Actions
terraform output -json > outputs.json

cat outputs.json
```

Copy these values:
- `ec2_public_ip` → GitHub Secret `EC2_PUBLIC_IP`
- `iam_role_arn` → GitHub Secret `AWS_ROLE_ARN`

For the private key:
```bash
# SSH key was auto-generated, download it:
aws ec2 describe-key-pairs --region us-east-1
# Note the key name

# Retrieve the private key (created during terraform apply)
# You'll need to get it from the AWS Console:
# EC2 → Key Pairs → Select the one created → Actions → Export
```

---

## ⚙️ PHASE 4: GITHUB ACTIONS CONFIGURATION

### Step 4.1: Verify GitHub Secrets Are Set

Go to your GitHub repo → Settings → Secrets and verify all 6 secrets are present:
- `AWS_ACCOUNT_ID`
- `AWS_ROLE_ARN`
- `EC2_PUBLIC_IP`
- `EC2_PRIVATE_KEY`
- `AWS_REGION`
- (Optional) Slack webhook for notifications

### Step 4.2: Enable GitHub Actions

1. Go to your repo → **Actions**
2. You should see "Build & Deploy bkite" workflow
3. Click it → it should show the workflow ready to run

### Step 4.3: Test the Workflow

```bash
# Make a small change and push
echo "# Test" >> README.md
git add README.md
git commit -m "Test CI/CD"
git push origin main
```

Go to **Actions** tab, watch it run:
1. ✅ Test step (runs pytest)
2. ✅ Build step (builds Docker image)
3. ✅ Deploy step (deploys to EC2)

---

## 💻 PHASE 5: LOCAL GUI SETUP

Your EC2 backend is running. Now connect your local GUI to it.

### Step 5.1: Get EC2 IP

```bash
# From Terraform
terraform output ec2_public_ip

# Or from AWS Console
# EC2 → Instances → Select bkite instance → Copy Public IPv4 address
```

### Step 5.2: Create GUI Client

Create `gui_client.py`:

```python
import requests
import json
from datetime import datetime

API_URL = "http://YOUR_EC2_PUBLIC_IP:5000"

class bkiteClient:
    def __init__(self, api_url):
        self.api_url = api_url

    def health(self):
        """Check if backend is healthy"""
        try:
            r = requests.get(f"{self.api_url}/health", timeout=5)
            return r.json()
        except Exception as e:
            return {"error": str(e), "status": "unreachable"}

    def run_stg1(self, cfg_file="stg1.cfg", is_test=True):
        """Start STG1 algo"""
        payload = {
            "cfg_file": cfg_file,
            "cfg_mode": "default",
            "is_test": is_test,
            "custom_settings": {}
        }
        r = requests.post(f"{self.api_url}/api/stg1/run", json=payload)
        return r.json()

    def run_stg2(self, time_mode="default", is_test=True):
        """Start STG2 algo"""
        payload = {
            "time_mode": time_mode,
            "is_test": is_test,
            "custom_times": {}
        }
        r = requests.post(f"{self.api_url}/api/stg2/run", json=payload)
        return r.json()

    def get_status(self, run_id):
        """Get status of a running algo"""
        r = requests.get(f"{self.api_url}/api/run/{run_id}")
        return r.json()

    def list_runs(self):
        """List all active runs"""
        r = requests.get(f"{self.api_url}/api/runs")
        return r.json()

    def stop(self, run_id):
        """Stop a running algo"""
        r = requests.post(f"{self.api_url}/api/run/{run_id}/stop")
        return r.json()


if __name__ == "__main__":
    client = bkiteClient(API_URL)

    # Check health
    print("🔍 Checking backend health...")
    health = client.health()
    print(f"Status: {health}")

    # Start STG1
    print("\n▶️  Starting STG1...")
    result = client.run_stg1(is_test=True)
    run_id = result['run_id']
    print(f"Run ID: {run_id}")

    # Monitor
    import time
    for i in range(10):
        status = client.get_status(run_id)
        print(f"Status: {status['status']}")
        time.sleep(2)

    # Stop
    print("\n⏹️  Stopping...")
    client.stop(run_id)
```

### Step 5.3: Test Connection

```bash
# Install requests library
pip install requests

# Run
python gui_client.py
```

Expected output:
```
🔍 Checking backend health...
Status: {'status': 'healthy', 'timestamp': '...', 'active_runs': 0}

▶️  Starting STG1...
Run ID: 1
Status: running
Status: running
Status: completed
```

If you see "unreachable", check:
- EC2 is running (AWS Console → EC2 → Instances)
- Security group allows port 5000 (AWS Console → Security Groups)
- EC2's public IP is correct
- Wait 2-3 minutes for user_data.sh to finish

---

## 📊 MONITORING & DEBUGGING

### Check EC2 Logs

```bash
# SSH into EC2
ssh -i ~/.ssh/bkite-key.pem ubuntu@YOUR_EC2_PUBLIC_IP

# View Docker logs
docker-compose logs -f

# View setup logs
tail -f /var/log/bkite-setup.log

# View running containers
docker ps
```

### CloudWatch Logs

AWS Console → CloudWatch → Log Groups → `/bkite/algo-runs`

See all algo execution logs in real-time.

### S3 Storage

AWS Console → S3 → `bkite-data-*` bucket

View all trade logs, CSVs, backtest results auto-backed up.

### GitHub Actions Logs

Your repo → Actions → Click workflow run → View logs

---

## 🔧 TROUBLESHOOTING

### "EC2 not responding"

```bash
# Check if EC2 is running
aws ec2 describe-instances --filter "Name=tag:Name,Values=bkite-algo-server"

# Check security group
aws ec2 describe-security-groups --filter "Name=group-name,Values=bkite-sg"

# SSH and check Docker
ssh -i ~/.ssh/bkite-key.pem ubuntu@YOUR_IP
docker ps
docker-compose logs
```

### "Docker image not found in ECR"

GitHub Actions failed to build. Check:
1. GitHub Actions workflow logs
2. Make sure all Python tests pass (`pytest tests/`)
3. Make sure Dockerfile can build locally

```bash
docker build .
```

### "Kite API authentication failed"

1. Check secrets are set correctly in GitHub
2. Check `key.py` on EC2 has valid credentials
3. Regenerate access token from your broker

### "Out of free tier credits"

Free tier limits:
- **EC2**: 1 `t3.micro` instance, 750 hours/month (≈31 days continuous)
- **S3**: 5 GB storage
- **CloudWatch**: 1 GB ingestion

If you exceed:
- Stop EC2 when not trading
- Delete old S3 backups
- Use lifecycle rules (Terraform already does this)

---

## 💰 MONTHLY COSTS (After Free Tier)

If you go beyond free tier:
- **EC2 t3.micro**: ~$5/month (continuous)
- **S3**: ~$0.50/month (5 GB data)
- **Data transfer**: ~$1/month
- **Other**: ~$0.50

**Total**: ~$7/month

---

## 🎯 DEPLOYMENT WORKFLOW (Daily)

```bash
# 1. Make code changes locally
nano algo/stg1_algo.py

# 2. Test locally (optional)
pytest tests/

# 3. Commit and push
git commit -am "Fix STG1 timing issue"
git push origin main

# 4. GitHub Actions automatically:
#    • Runs tests
#    • Builds Docker image
#    • Pushes to ECR
#    • Deploys to EC2

# 5. Within 2-3 minutes, EC2 pulls latest image
#    and restarts the service

# 6. Use GUI client to control from local machine
python gui_client.py
```

---

## 📞 GETTING HELP

### Logs to check:
1. GitHub Actions: your repo → Actions
2. EC2: SSH in and run `docker-compose logs`
3. CloudWatch: AWS Console → CloudWatch → Logs
4. Setup: SSH in and run `tail -f /var/log/bkite-setup.log`

### Common issues:
- Port 5000 not accessible → Check security group
- Docker not running → SSH to EC2, run `docker-compose up -d`
- Out of disk space → SSH, run `docker system prune`
- High CPU usage → Backtest probably running, check CloudWatch

---

## ✅ FINAL CHECKLIST

- [ ] AWS account created
- [ ] AWS CLI configured
- [ ] Terraform installed
- [ ] GitHub repo created
- [ ] Terraform deployed (EC2, S3, ECR, Secrets)
- [ ] GitHub secrets configured
- [ ] GitHub Actions passed first run
- [ ] EC2 running and healthy
- [ ] S3 bucket exists
- [ ] ECR repository exists
- [ ] Local GUI client connects to EC2
- [ ] Can start STG1/STG2 from GUI
- [ ] Trade logs appear in S3

---

**You're done! 🎉 Your bkite trading system is now running on AWS with automated CI/CD.**

---

*Last updated: 2026-06-07*
*Maintained by: bkite team*
