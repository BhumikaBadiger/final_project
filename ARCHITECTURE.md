# 🏗️ bkite PRODUCTION ARCHITECTURE

Complete explanation of how the CI/CD pipeline, Docker, AWS, and your trading algos work together.

---

## 🎯 THE BIG PICTURE

You push code to GitHub → Tests run → Docker image builds → Gets pushed to AWS → EC2 automatically pulls and runs it → Your local GUI connects to EC2 and controls the algos.

```
YOU (LOCAL MACHINE)
      ↓
   [git push]
      ↓
GITHUB REPOSITORY
      ↓
   [webhook trigger]
      ↓
GITHUB ACTIONS (in the cloud)
   ├─ Step 1: pytest (test your code)
   ├─ Step 2: docker build (package it)
   └─ Step 3: push to AWS ECR
      ↓
AWS ECR (container registry)
      ↓
   [image stored]
      ↓
EC2 INSTANCE (your server)
   ├─ Docker daemon watches for new images
   └─ Auto-pulls and restarts with latest version
      ↓
FLASK API (port 5000)
   ├─ /api/stg1/run (start STG1)
   ├─ /api/stg2/run (start STG2)
   ├─ /api/run/{id} (check status)
   └─ /api/run/{id}/stop (stop algo)
      ↓
YOUR LOCAL GUI
   └─ Calls REST API endpoints
   └─ Shows live trade results
   └─ Controls algorithms remotely
```

---

## 📦 COMPONENT BREAKDOWN

### 1. **GitHub Actions** (Free CI/CD)

**What it does:**
- Watches for pushes to `main` branch
- Runs `pytest tests/` to validate your code
- Builds a Docker image
- Pushes the image to AWS ECR
- Triggers deployment to EC2

**Why it's good:**
- ✅ Free (2000 minutes/month)
- ✅ Integrated with GitHub (no separate server)
- ✅ Automatic on every push
- ✅ Easy to understand YAML syntax

**File:** `.github/workflows/deploy.yml`

---

### 2. **Docker** (Containerization)

**What it does:**
- Packages your Python code + dependencies into a single "image"
- Image runs the same on your laptop, AWS, or anywhere
- No "works on my machine" problems

**How it works:**
```
Dockerfile (recipe)
    ↓
docker build (cook the recipe)
    ↓
Docker image (the meal)
    ↓
docker run (serve the meal)
    ↓
Running container (the process)
```

**Two-stage build (production-optimized):**

Stage 1 (Builder):
- Installs heavy packages: numpy, pandas, matplotlib
- Creates Python virtual environment
- Size: ~800MB (gets deleted)

Stage 2 (Runtime):
- Copies ONLY the virtual env from Stage 1
- Doesn't include build tools
- Final image size: ~200MB (small = fast deploys)

**File:** `Dockerfile`

---

### 3. **Terraform** (Infrastructure as Code)

**What it does:**
- Describes AWS resources in code
- You run `terraform apply` once
- Creates all AWS resources automatically

**Resources created:**

| Resource | Purpose | Cost |
|----------|---------|------|
| **VPC** | Isolated network | Free |
| **EC2 t3.micro** | Your server (1 vCPU, 1GB RAM) | $5/month (free 1st year) |
| **S3 bucket** | Store trade logs, backups | ~$0.50/month |
| **ECR** | Docker image registry | ~$0.50/month |
| **Secrets Manager** | Store API keys safely | Free (1st 20 secrets) |
| **CloudWatch Logs** | View logs from EC2 | Free tier included |
| **IAM role** | Permissions for EC2 | Free |

**Why Terraform:**
- ✅ Reproducible (run it again, same result)
- ✅ Version controlled (see what changed)
- ✅ Destroys easily (`terraform destroy`)
- ✅ No clicking AWS Console

**File:** `terraform/main.tf`

---

### 4. **AWS EC2** (Your Server)

**What runs on EC2:**

1. **Docker daemon** — Runs containers
2. **Docker container** — Your Flask API
3. **Flask app** — REST API endpoint
4. **STG1/STG2 algos** — Runs inside the container
5. **SystemD service** — Auto-restarts on failure/reboot

**Instance type: `t3.micro`**
- **Free tier:** 750 hours/month (~31 days continuous)
- **1 vCPU** — Enough for STG1+STG2 simultaneously
- **1 GB RAM** — Tight but works
- **30 GB SSD** — Plenty for data

**Auto-recovery:**
- Container crashes → systemd restarts it
- EC2 crashes → Auto-restart enabled
- GitHub pushes new code → Auto-pulls and restarts

**File:** `user_data.sh` (runs on startup)

---

### 5. **S3 Bucket** (Data Storage)

**What gets stored:**
- Trade logs (CSV/Excel)
- Backtest results
- Debug logs
- System snapshots

**Auto-backup:**
- Day 1-90: Keep in S3
- Day 90+: Archive to Glacier (cheaper)
- Day 365+: Delete automatically

**Cost:** Essentially free (5GB = ~$0.10/month)

**Accessed from:** EC2 container (via IAM role)

---

### 6. **Secrets Manager** (Secure API Keys)

**What it stores:**
```
bkite/kite-credentials
├── api_key: "your_kite_api_key"
└── access_token: "your_kite_access_token"
```

**Why not store in code:**
- ❌ If you push to GitHub, hackers see it immediately
- ❌ Impossible to rotate credentials
- ❌ Anyone with repo access gets trading access

**Secrets Manager:**
- ✅ Encrypted at rest
- ✅ EC2 fetches at runtime (not in code)
- ✅ Can rotate without changing code
- ✅ Audit trail of who accessed

**File:** Managed by Terraform, populated by `user_data.sh`

---

### 7. **Flask REST API** (Your Interface)

**Runs inside the Docker container on EC2:5000**

**Endpoints:**

```python
# Health check
GET /health
→ {"status": "healthy", "active_runs": 0}

# Start STG1
POST /api/stg1/run
← {"run_id": 1, "status": "started"}

# Start STG2
POST /api/stg2/run
← {"run_id": 1, "status": "started"}

# Check status
GET /api/run/1
← {"run_id": 1, "status": "running", "latest_data": [...]}

# Stop algo
POST /api/run/1/stop
← {"run_id": 1, "status": "stopped"}

# List all runs
GET /api/runs
← {"runs": [{"run_id": 1, "strategy": "stg1", ...}]}
```

**File:** `api/algo_service.py`

---

### 8. **Local GUI Client**

**What it does:**
```python
client = bkiteClient("http://EC2_IP:5000")

# Start STG1
run = client.run_stg1(is_test=True)
print(f"Started run {run['run_id']}")

# Monitor
while True:
    status = client.get_status(run['run_id'])
    print(f"Status: {status['status']}")
    print(f"Latest data: {status['latest_data']}")
```

**File:** `gui_client.py`

---

## 🔄 WORKFLOW: FROM CODE TO LIVE TRADING

### Step 1: You Make Changes

```bash
nano algo/stg1_algo.py
# Fix a bug in entry time logic
```

### Step 2: Commit and Push

```bash
git add algo/stg1_algo.py
git commit -m "Fix STG1 entry time bug"
git push origin main
```

### Step 3: GitHub Actions Kicks Off (Automatic)

**Timeline:**
```
T+0s:  GitHub detects push to main
T+0s:  Triggers .github/workflows/deploy.yml
T+0s:  Spins up Ubuntu runner (cloud VM)
T+10s: Checks out your code
T+15s: Sets up Python 3.10, 3.11
T+25s: pip install -r requirements.txt
T+60s: pytest tests/
T+90s: docker build . (builds image)
T+180s: aws ecr get-login-password
T+185s: docker push (pushes to ECR)
T+210s: SSH to EC2, pull latest, docker-compose up
T+240s: ✅ New code is LIVE
```

### Step 4: EC2 Automatically Updates

```
DockerHub/ECR watches for new image
    ↓
Docker daemon on EC2 detects new tag
    ↓
Pulls image (only changed layers, ~1 second)
    ↓
Stops old container
    ↓
Starts new container with latest code
    ↓
Health check: curl /health
    ↓
✅ Ready to accept requests
```

### Step 5: You Control It Locally

```bash
python gui_client.py

# Backend IP from Terraform output
API_URL = "http://3.234.56.78:5000"

client = bkiteClient(API_URL)
status = client.health()
print(status)  # {"status": "healthy"}

# Start STG1 with your changes
result = client.run_stg1(is_test=True)
run_id = result['run_id']

# Monitor
while True:
    status = client.get_status(run_id)
    print(status)
    time.sleep(1)
```

### Step 6: Results Auto-Backup

```
STG1 runs and generates trades
    ↓
Bridge queue fills with tick data
    ↓
Excel files written to /app/data/
    ↓
EC2 uploads to S3 (automatic)
    ↓
You can download from S3 console
    ↓
365 days later, automatically deleted
```

---

## 🔐 SECURITY ARCHITECTURE

```
GitHub Repo (public)
└─ Code only, NO SECRETS

GitHub Secrets (encrypted)
├─ AWS_ACCOUNT_ID
├─ AWS_REGION
├─ AWS_ROLE_ARN
├─ EC2_PUBLIC_IP
├─ EC2_PRIVATE_KEY
└─ (hidden from view)

GitHub Actions (temporary runner)
├─ Gets secrets only at deploy time
├─ Builds Docker image
├─ Pushes to ECR
└─ Deletes runner

AWS ECR (private Docker registry)
└─ Image stored encrypted

EC2 Instance (private network)
├─ Only SSH + port 5000 open
├─ Gets Kite API key from Secrets Manager (not hardcoded)
├─ Kite credentials never touch GitHub
└─ Credentials rotate without redeploying

IAM Role
└─ EC2 can ONLY access:
   ├─ This S3 bucket
   ├─ This Secrets Manager secret
   ├─ CloudWatch Logs
   └─ ECR (to pull image)
   └─ Nothing else (principle of least privilege)
```

---

## 📊 DATA FLOW: A Trade Execution

```
1. Your GUI calls:
   POST http://EC2_IP:5000/api/stg1/run

2. EC2 API receives, spawns thread

3. STG1 algo runs:
   - Fetches Kite data
   - Calculates P&L
   - Every tick: bridge.queue.append({...})

4. Timer in API drains queue:
   while True:
       rows = bridge.queue
       for row in rows:
           # Log to Excel
           log_minute_excel(row)
           
           # Upload to S3
           s3.upload_file(...)
           
           # Stream to CloudWatch
           logs.put_log_events(...)

5. Your GUI polls:
   GET /api/run/1
   ← {..., "latest_data": [...]}

6. GUI displays P&L chart in real-time

7. Trade ends:
   - Excel file finalized
   - Summary uploaded to S3
   - CloudWatch shows final P&L
   - GUI shows "Completed"

8. Next day:
   - S3 lifecycle rule moves file to Glacier
   - After 365 days, deletes
```

---

## 🚀 SCALABILITY (Future)

**Now (Single EC2):**
- 1 `t3.micro` instance
- ~$5/month
- Can run STG1 + STG2 simultaneously

**If you outgrow (auto-scaling):**
- Add load balancer
- Spin up multiple EC2 instances
- Use RDS instead of CSV files
- Deploy with Kubernetes

**But for now:** Single EC2 is perfect.

---

## 💡 KEY DESIGN DECISIONS

| Decision | Why |
|----------|-----|
| **REST API** | Simple HTTP calls from any device/language |
| **Docker** | Reproducible builds, easy rollback |
| **GitHub Actions** | No server to maintain, free, integrated |
| **Terraform** | Reproducible infrastructure, version controlled |
| **Single EC2** | Simplicity, good enough for your volume |
| **S3 + lifecycle** | Cheap, auto-archiving, no maintenance |
| **Secrets Manager** | Secure, auditable, easy to rotate |
| **CloudWatch** | Free tier, integrated, searchable logs |
| **Systemd auto-restart** | Handles crashes transparently |
| **Flask (not Django)** | Lightweight, minimal dependencies, faster startup |

---

## 🔥 WHAT HAPPENS IF...

### ...EC2 crashes?
- Systemd detects, restarts container
- You might lose current trade (resumable state not implemented yet)
- Logs persist in S3
- System back online in <10 seconds

### ...GitHub Actions fails?
- Old image stays running on EC2
- No interruption to trading
- You see failure in Actions tab, fix, re-push
- Next push deploys the fix

### ...You push bad code?
- GitHub Actions tests catch it (pytest)
- Won't deploy if tests fail
- Or if pytest passes but algo has bugs:
  - Old image stays running
  - You can SSH to EC2 and rollback:
    ```bash
    docker-compose down
    docker pull OLD_IMAGE_SHA
    docker run ...
    ```

### ...You exceed AWS free tier?
- Stop EC2 when not trading
- Delete old S3 files
- Use lifecycle rules (already configured)
- Bills are never surprise

### ...Kite API key expires?
- Update in Secrets Manager
- EC2 fetches fresh on next startup
- No code changes needed

---

## 📈 MONITORING CHECKLIST

Every day, check:

1. **EC2 running:** AWS Console → EC2 → Instances → Status ✓
2. **API healthy:** curl http://EC2_IP:5000/health
3. **Recent logs:** AWS Console → CloudWatch → Logs
4. **S3 backups:** AWS Console → S3 → Recent files
5. **GitHub Actions:** Your repo → Actions → Latest run passed

---

## 🎓 LEARNING PATH

If you want to understand deeper:

1. **Docker** → `docker-compose up` locally, play with it
2. **Terraform** → `terraform plan`, understand the graph
3. **GitHub Actions** → Read `.github/workflows/deploy.yml` line by line
4. **Flask** → Modify `api/algo_service.py`, add endpoint
5. **AWS** → Explore console, understand each resource
6. **REST APIs** → Read `gui_client.py`, understand HTTP methods

---

## ✅ YOU'RE READY IF YOU CAN ANSWER:

- [ ] What does GitHub Actions do?
- [ ] What does Docker contain?
- [ ] What does EC2 run?
- [ ] How does GUI talk to backend?
- [ ] Where are trade logs stored?
- [ ] Where are API keys stored?
- [ ] What happens on `git push`?
- [ ] How do you stop/start algo?

---

## 📞 QUICK REFERENCE

**AWS Resources Created:**
```bash
terraform output -json
```

**SSH into EC2:**
```bash
ssh -i ~/.ssh/bkite-key.pem ubuntu@YOUR_EC2_IP
```

**View EC2 logs:**
```bash
docker-compose logs -f
```

**Stop algorithm:**
```bash
curl -X POST http://EC2_IP:5000/api/run/1/stop
```

**Download trade logs:**
```bash
aws s3 sync s3://bkite-data-* ./downloads/
```

**Destroy all (WARNING - deletes everything):**
```bash
terraform destroy
```

---

**You now understand the complete architecture. Ready to deploy?**

Start with the [DEPLOYMENT.md](./DEPLOYMENT.md) guide!

