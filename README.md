# Automated AWS Infrastructure & CI/CD Platform

Deploys a containerized Streamlit app ([password-recovery-tool](https://github.com/shivangknows/password-recovery-tool)) onto AWS using **Terraform** for infrastructure, **Jenkins** for CI/CD, **Docker** for packaging, **Ansible** for server configuration, and **CloudWatch** for monitoring.

```
Developer push → GitHub → Jenkins (webhook)
                              │
                              ├─ 1. Checkout + lint
                              ├─ 2. Build Docker image
                              ├─ 3. Push image → Amazon ECR
                              └─ 4. SSH to EC2 → pull image → restart container
                                           │
                                   CloudWatch Agent ──► Alarms ──► SNS ──► Email
```

See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for the full diagram and design notes, and [`docs/RUNBOOK.md`](docs/RUNBOOK.md) for how to troubleshoot it when it breaks — fill that file in as you hit real issues; that's the part interviewers actually ask about.

---

## Repo layout

```
.
├── app/                        # Dockerfile for the Streamlit app (drop your app code in here)
├── infra/
│   ├── modules/                # reusable Terraform modules
│   │   ├── vpc/
│   │   ├── security_group/
│   │   ├── ec2/
│   │   └── cloudwatch/
│   └── environments/dev/       # root module — wires the modules together for "dev"
├── ansible/
│   ├── playbook.yml
│   └── roles/
│       ├── docker/             # installs Docker + Docker Compose on the EC2 host
│       └── cloudwatch_agent/   # installs & configures the CloudWatch agent (memory/disk metrics)
├── scripts/
│   └── bootstrap-backend.sh    # one-time: creates the S3 bucket + DynamoDB table for TF remote state
├── Jenkinsfile
└── docs/
    ├── ARCHITECTURE.md
    └── RUNBOOK.md
```

---

## Prerequisites (install locally)

- [AWS CLI v2](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html), configured via `aws configure` with an IAM user that has **programmatic access** (not root).
- [Terraform](https://developer.hashicorp.com/terraform/install) ≥ 1.5
- [Ansible](https://docs.ansible.com/ansible/latest/installation_guide/index.html) ≥ 2.14
- Git, Docker (only needed locally if you want to test the image build before Jenkins does)

### IAM — don't use your root account

Create an IAM user (or role) scoped to what this project needs: EC2, VPC, IAM (to create the instance profile), S3, DynamoDB, ECR, CloudWatch, SNS. Attaching `AdministratorAccess` works but is the first thing an interviewer will ask you about if you say it out loud — scope it down if you can, and mention in interviews that you know the difference.

---

## One-time setup

### 1. Remote state backend

Terraform's state file is the single source of truth for your infrastructure. Keeping it local means it lives only on your laptop (one lost laptop = lost infra tracking) and can't be shared with a team. This project uses an **S3 bucket (versioned) + DynamoDB table (state locking)**.

```bash
chmod +x scripts/bootstrap-backend.sh
./scripts/bootstrap-backend.sh <your-aws-region> <a-globally-unique-bucket-name>
# e.g. ./scripts/bootstrap-backend.sh ap-south-1 tfstate-shivang-cicd-2026
```

Then fill in `infra/environments/dev/backend.tf` with the bucket name, table name and region it prints out.

### 2. Variables

```bash
cd infra/environments/dev
cp terraform.tfvars.example terraform.tfvars
```

Edit `terraform.tfvars`:

| Variable | What it is |
|---|---|
| `aws_region` | e.g. `ap-south-1` |
| `my_ip` | **your** public IP in CIDR form, e.g. `49.36.XX.XX/32` (so SSH is locked to only you, not the whole internet) |
| `key_pair_name` | name for the EC2 key pair Terraform will create |
| `alert_email` | where CloudWatch alarm emails go |
| `instance_type` | `t2.micro` or `t3.micro` to stay in free tier |

### 3. Provision infrastructure

```bash
terraform init
terraform plan      # review what it will create — always do this before apply
terraform apply
```

This creates: a VPC with a public subnet, an internet gateway + route table, security groups (22 from your IP only, 80/8501 from anywhere, Jenkins port from your IP), an EC2 instance, an ECR repository, an IAM instance profile so the EC2 host can pull from ECR and push CloudWatch metrics, an SNS topic + email subscription, and 4 CloudWatch alarms.

Terraform will output the EC2 public IP and the ECR repository URL. **Check your inbox and confirm the SNS subscription email**, or alarms will fire into the void.

A private key file (`*.pem`) is written into this folder on first apply — **don't commit it**. `.gitignore` already excludes `*.pem` and `*.tfvars`.

### 4. Configure the server with Ansible

```bash
cd ../../../ansible
cp inventory.ini.example inventory.ini
# put the EC2 public IP (from terraform output) into inventory.ini

ansible-playbook -i inventory.ini playbook.yml
```

This installs Docker, Docker Compose, and the CloudWatch agent (for memory/disk metrics, which EC2 doesn't report by default) on the instance.

### 5. Set up Jenkins

Easiest path for a personal project: run Jenkins as a container on the same EC2 instance (fine for free tier / learning; for "production" you'd give Jenkins its own host). Ansible already installed Docker, so:

```bash
ssh -i infra/environments/dev/<key>.pem ec2-user@<ec2-ip>
docker run -d --name jenkins -p 8080:8080 -p 50000:50000 \
  -v jenkins_home:/var/jenkins_home \
  -v /var/run/docker.sock:/var/run/docker.sock \
  jenkins/jenkins:lts
```

Then visit `http://<ec2-ip>:8080`, finish the setup wizard, install the **Docker Pipeline** and **Amazon ECR** plugins, and add credentials:
- AWS credentials (for ECR push) — or better, let the EC2 instance profile handle this (already set up by Terraform) so no keys are stored in Jenkins at all.
- SSH credentials for deploying to the app host (if Jenkins and the app run on separate instances).

Point a GitHub webhook (repo → Settings → Webhooks) at `http://<ec2-ip>:8080/github-webhook/` so every push triggers a build automatically, instead of polling.

Create a Jenkins Pipeline job pointing at this repo's `Jenkinsfile`.

### 6. Add your app code

Drop `streamlit_app.py`, `password_recovery.py`, `wordlist.txt`, `requirements.txt` etc. from the [password-recovery-tool](https://github.com/shivangknows/password-recovery-tool) repo into `app/`, next to the `Dockerfile` already there. Push to GitHub. Watch Jenkins build.

---

## Tearing it down

```bash
cd infra/environments/dev
terraform destroy
```

Free tier covers this comfortably, but destroy it when you're not actively demoing it — no reason to leave EC2 instances running 24/7 for a resume project.

---

## What this demonstrates (for your resume / interviews)

- **IaC with reusable modules**, not copy-pasted config — `infra/modules/*`
- **Remote state with locking** — `infra/environments/dev/backend.tf`
- **Least-privilege access**: SSH locked to one IP, IAM instance profile instead of hardcoded keys
- **CI/CD**: Jenkins pipeline triggered by webhook, building and pushing Docker images to ECR, deploying on every commit
- **Configuration management**: Ansible for repeatable, idempotent server setup
- **Observability**: CloudWatch alarms (CPU, status check, memory, disk) wired to SNS email alerts
- **Documentation discipline**: architecture diagram + a runbook of real incidents and fixes

Fill in `docs/RUNBOOK.md` as you go — that's your interview material.
