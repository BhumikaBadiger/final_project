# 📋 bkite CI/CD QUICK REFERENCE

## 📁 ALL FILES GENERATED

```
bkite-project/
│
├── .github/
│   └── workflows/
│       └── deploy.yml          ← GitHub Actions pipeline
│
├── terraform/
│   ├── main.tf                 ← AWS infrastructure (EC2, S3, IAM, etc.)
│   ├── terraform.tfvars.example ← Template for your values
│   └── user_data.sh            ← EC2 startup script
│
├── api/
│   └── algo_service.py         ← Flask REST API backend
│
├── algo/
│   ├── stg1_algo.py            ← STG1 algorithm (your existing code)
│   ├── stg2_algo.py            ← STG2 algorithm (your existing code)
│   └── ...
│
├── tests/
│   └── test_bkite.py           ← Unit tests for CI/CD
│
├── Dockerfile                  ← Container recipe
├── docker-compose.yml          ← Local dev + EC2 setup
├── requirements.txt            ← Python dependencies
├── gui_client.py               ← Local GUI to control EC2
│
├── DEPLOYMENT.md               ← Step-by-step guide (READ THIS FIRST!)
├── ARCHITECTURE.md             ← How everything works
└── README.md                   ← Project overview
```

---

## 🎯 5-MINUTE SETUP OVERVIEW

### What You Need to Do:

**1. Create AWS account (5 min)**
   - https://aws.amazon.com → Sign up
   - Get Access Key ID + Secret Access Key
   - Install AWS CLI: `brew install awscli` (macOS)
   - Run: `aws configure`

**2. Create GitHub repo (2 min)**
   - https://github.com/new
   - Name: `bkite`
   - Push all files

**3. Get GitHub token (2 min)**
   - https://github.com/settings/tokens/new
   - Scopes: `repo`
   - Save the token

**4. Get Kite credentials (1 min)**
   - Your broker dashboard
   - Copy API key + access token

**5. Run Terraform (5 min setup, 3-5 min deployment)**
   ```bash
   cd terraform
   cp terraform.tfvars.example terraform.tfvars
   # Edit terraform.tfvars with your values
   terraform init
   terraform apply
   ```
   Wait ~3-5 minutes for EC2 to start

**6. Set GitHub Secrets (3 min)**
   - Copy outputs from Terraform
   - Go to repo → Settings → Secrets
   - Add: AWS_ACCOUNT_ID, AWS_ROLE_ARN, EC2_PUBLIC_IP, EC2_PRIVATE_KEY

**7. Test it (2 min)**
   ```bash
   python gui_client.py
   ```

**Total time: ~25 minutes**

---

## 🔄 DAILY WORKFLOW

```bash
# 1. Make changes to algo
nano algo/stg1_algo.py

# 2. Test locally (optional)
pytest tests/

# 3. Commit and push
git add .
git commit -m "Fix STG1 timing"
git push origin main

# 4. Wait for GitHub Actions (~3-4 min)
#    Then EC2 auto-updates

# 5. Control from local
python gui_client.py
```

---

## 📊 FILE PURPOSES

| File | Purpose | Runs Where |
|------|---------|-----------|
| **deploy.yml** | CI/CD pipeline | GitHub Actions (cloud) |
| **main.tf** | AWS resources | Your laptop (terraform apply) |
| **user_data.sh** | EC2 setup script | EC2 (on startup) |
| **Dockerfile** | Container recipe | Docker (when building) |
| **docker-compose.yml** | Compose services | Docker (on EC2) |
| **algo_service.py** | Flask API | EC2 (inside container) |
| **stg1_algo.py** | STG1 engine | EC2 (called by Flask) |
| **stg2_algo.py** | STG2 engine | EC2 (called by Flask) |
| **test_bkite.py** | Unit tests | GitHub Actions |
| **gui_client.py** | Local GUI | Your laptop |
| **requirements.txt** | Dependencies | Docker (during build) |

---

## 🚀 DEPLOYMENT STEPS (FULL)

### Step 1: AWS Account

```bash
# 1. Create AWS account
# 2. Create access key
# 3. Install AWS CLI
brew install awscli

# 4. Configure
aws configure
# Enter access key, secret, region (us-east-1), format (json)

# 5. Verify
aws sts get-caller-identity
# Should show your AWS account info
```

### Step 2: GitHub Setup

```bash
# 1. Create repo on github.com/new
# 2. Clone locally
git clone https://github.com/YOU/bkite.git
cd bkite

# 3. Copy all the generated files here
#    (You already have these)

# 4. Push
git add .
git commit -m "Initial: production setup"
git push origin main
```

### Step 3: Terraform Deployment

```bash
# 1. Install Terraform
brew install terraform

# 2. Edit terraform.tfvars
cd terraform
cp terraform.tfvars.example terraform.tfvars
nano terraform.tfvars
# Fill in:
# - kite_api_key
# - kite_access_token
# - github_token (from github.com/settings/tokens)

# 3. Deploy
terraform init      # Download AWS provider
terraform plan      # Preview changes
terraform apply     # Create resources (takes 3-5 min)

# 4. Save outputs
terraform output -json > outputs.json
```

### Step 4: GitHub Secrets

```bash
# Get values from outputs.json
jq .ec2_public_ip.value outputs.json
jq .iam_role_arn.value outputs.json

# Then in GitHub:
# Settings → Secrets and Variables → Actions → New

# Add:
AWS_ACCOUNT_ID=123456789012
AWS_ROLE_ARN=arn:aws:iam::...
EC2_PUBLIC_IP=3.234.56.78
EC2_PRIVATE_KEY=(content of ~/.ssh/bkite-key.pem)
AWS_REGION=us-east-1
```

### Step 5: Test Deployment

```bash
# Push a small change to trigger Actions
echo "# Test" >> README.md
git add README.md
git commit -m "Test CI/CD"
git push origin main

# Watch in GitHub → Actions
# Should complete in ~3-4 minutes
```

### Step 6: Control Locally

```bash
# Get EC2 IP
terraform output ec2_public_ip

# Edit gui_client.py
nano gui_client.py
# Change: API_URL = "http://YOUR_EC2_IP:5000"

# Run
python gui_client.py
```

---

## ✅ VERIFICATION CHECKLIST

- [ ] AWS account created and configured
- [ ] GitHub repo created with all files
- [ ] Terraform deployed (EC2 is running)
- [ ] GitHub Secrets are set
- [ ] First GitHub Actions workflow passed
- [ ] EC2 is healthy: curl http://IP:5000/health
- [ ] gui_client.py connects to API
- [ ] Can start STG1 from gui_client
- [ ] Trade logs appear in S3

---

## 🆘 TROUBLESHOOTING QUICK FIXES

**"terraform: command not found"**
```bash
brew install terraform
terraform --version
```

**"AWS credentials not found"**
```bash
aws configure
# Enter your Access Key ID and Secret Access Key
```

**"EC2 not responding"**
```bash
# Check EC2 is running
aws ec2 describe-instances \
  --filter "Name=tag:Name,Values=bkite-algo-server"

# Wait 5 minutes for user_data.sh to finish
# SSH and check
ssh -i ~/.ssh/bkite-key.pem ubuntu@IP
docker ps
```

**"GitHub Actions failed"**
```bash
# Go to your repo → Actions
# Click the failed run
# View logs to see error
# Common: tests failed, missing dependency
```

**"Out of free tier"**
```bash
# Stop EC2 (turn it off, don't delete)
aws ec2 stop-instances --instance-ids i-xxxxx

# Start again when ready
aws ec2 start-instances --instance-ids i-xxxxx

# Or delete everything
terraform destroy
```

---

## 📞 FILE LOCATIONS REFERENCE

**On GitHub:**
```
https://github.com/YOUR_USERNAME/bkite/
├── .github/workflows/deploy.yml
├── terraform/main.tf
├── api/algo_service.py
├── Dockerfile
└── ...
```

**On your laptop:**
```
~/projects/bkite/
├── terraform/terraform.tfvars (secret!)
├── ~/.ssh/bkite-key.pem (secret!)
└── ~/.aws/credentials (secret!)
```

**On EC2:**
```
/home/ubuntu/bkite/
├── algo/
├── api/
├── docker-compose.yml
├── key.py (with Kite credentials)
└── logs/
```

**On AWS:**
```
S3: s3://bkite-data-ACCOUNT_ID/
ECR: ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com/bkite-algo
Secrets Manager: bkite/kite-credentials
CloudWatch: /bkite/algo-runs
```

---

## 🎯 NEXT STEPS AFTER DEPLOYMENT

1. **Read ARCHITECTURE.md** — Understand how it all works
2. **Read DEPLOYMENT.md** — Full detailed guide
3. **Start trading** — Use gui_client.py to control algos
4. **Monitor** — Check CloudWatch logs, S3 backups
5. **Iterate** — Push code changes, watch auto-deploy
6. **Scale** — Add features, more algorithms, databases

---

## 💰 COST BREAKDOWN

**Monthly (after free tier expires):**

| Service | Free Tier | After | Monthly |
|---------|-----------|-------|---------|
| EC2 | 750 hrs | t3.micro | ~$5 |
| S3 | 5 GB | per GB | ~$0.50 |
| ECR | Free | per image | ~$0.50 |
| Data transfer | 1 GB/mo | per GB | ~$1 |
| Secrets Manager | 1st 20 | per secret | Free |
| CloudWatch | Free | 5 GB ingestion | ~$1 |
| **Total** | **Free** | | **~$8/month** |

**Pause EC2 when not trading:**
```bash
# Pause (don't delete)
aws ec2 stop-instances --instance-ids i-xxxxx
# Charges only for EBS storage (~$1/month)

# Resume
aws ec2 start-instances --instance-ids i-xxxxx
```

---

## 📖 DOCUMENTS TO READ (IN ORDER)

1. **This file** (you're reading it) — Overview
2. **DEPLOYMENT.md** — Step-by-step AWS setup
3. **ARCHITECTURE.md** — How everything works
4. **Dockerfile** — What's in your container
5. **api/algo_service.py** — REST API code
6. **test_bkite.py** — Testing examples

---

## 🎉 YOU'RE READY!

Start with: **[DEPLOYMENT.md](./DEPLOYMENT.md)**

Questions? Check **[ARCHITECTURE.md](./ARCHITECTURE.md)**

Happy trading! 🚀

