# 🔄 CI/CD with GitHub Actions — Build Your PC

Complete CI/CD pipeline for automating testing, building, and deploying the Build Your PC project.

## 📋 Table of Contents

- [Overview](#overview)
- [Workflows](#workflows)
- [Setup](#setup)
- [Configuration](#configuration)
- [Secrets & Environment Variables](#secrets--environment-variables)
- [Monitoring & Reports](#monitoring--reports)
- [Troubleshooting](#troubleshooting)
- [Best Practices](#best-practices)

## 🎯 Overview

The CI/CD pipeline provides:

✅ **Automated Testing** — Run tests on every push and pull request  
✅ **Code Quality** — Lint, format, and analyze code  
✅ **Security Scanning** — Check dependencies and code for vulnerabilities  
✅ **Docker Builds** — Build and push images to registries  
✅ **Deployments** — Auto-deploy to production on main branch  
✅ **Reporting** — Coverage reports and build artifacts  

### Pipeline Diagram

```
GitHub Push
    ↓
├─ Tests (Python 3.10, 3.11, 3.12)
│   ├─ Install dependencies
│   ├─ Run linting
│   ├─ Run pytest
│   └─ Generate coverage
│
├─ Code Quality
│   ├─ Black format check
│   ├─ isort import check
│   └─ Flake8 linting
│
├─ Security
│   ├─ Check dependencies (Safety)
│   └─ Check code (Bandit)
│
├─ Docker Build (if main)
│   ├─ Build image
│   ├─ Push to GHCR
│   └─ Push to Docker Hub
│
└─ Deploy (if main + approval)
    ├─ Deploy to staging
    └─ Deploy to production
```

## 📁 Workflows

### 1. **tests.yml** — Automated Testing

**Triggers:**
- Push to `main` or `develop` branches
- Pull requests to `main` or `develop` branches
- Only when backend files change

**What it does:**
- Installs dependencies
- Sets up PostgreSQL test database
- Runs linting (flake8)
- Runs pytest (unit + integration tests)
- Generates coverage reports
- Uploads to Codecov

**Matrix:**
- Python 3.10, 3.11, 3.12 (all combinations tested)

**Example output:**
```
✅ Tests passed on Python 3.11
✅ 130+ tests executed
✅ 82% code coverage
```

### 2. **code-quality.yml** — Code Quality Checks

**Triggers:**
- Push to `main` or `develop` branches
- Pull requests to `main` or `develop` branches

**What it does:**
- Checks code formatting (Black)
- Checks import ordering (isort)
- Runs flake8 linting
- Runs pylint analysis

**Status:** Warnings don't fail build, just reported

### 3. **security.yml** — Security Scanning

**Triggers:**
- Push to `main` or `develop` branches
- Pull requests to `main` or `develop` branches
- Scheduled daily at 2 AM UTC

**What it does:**
- Checks dependencies for known vulnerabilities (Safety)
- Scans code for security issues (Bandit)
- Monitors GitHub Security Advisories

**Frequency:** On demand + daily schedule

### 4. **docker-build.yml** — Docker Image Building

**Triggers:**
- Push to `main` branch (automatic)
- Manual trigger (workflow_dispatch)

**What it does:**
- Builds multi-stage Dockerfile
- Tags image with commit SHA, branch, version
- Pushes to GitHub Container Registry (GHCR)
- Pushes to Docker Hub (optional)
- Caches layers for faster builds

**Images created:**
```
ghcr.io/{owner}/byp-api:latest
ghcr.io/{owner}/byp-api:main-{sha}
docker.io/{user}/byp-api:latest (optional)
```

### 5. **deploy.yml** — Deployment Pipeline

**Triggers:**
- Push to `main` branch (auto)
- Manual trigger with environment selection

**Deployment options:**

#### Option A: Self-Hosted (SSH)
```yaml
Requires secrets:
  DEPLOY_SSH_HOST
  DEPLOY_SSH_USER
  DEPLOY_SSH_KEY
  DEPLOY_PATH (optional)
```

#### Option B: Heroku
```yaml
Requires secrets:
  HEROKU_API_KEY
  HEROKU_APP_NAME
```

#### Option C: AWS (ECS/EKS)
```yaml
Requires secrets:
  AWS_REGION
  AWS_ACCOUNT_ID
  (GitHub OIDC provider configured)
```

## 🚀 Setup

### 1. Initialize Repository Structure

```bash
# Repository should already have .github/workflows directory
# Workflows are in:
.github/
├── workflows/
│   ├── tests.yml
│   ├── code-quality.yml
│   ├── security.yml
│   ├── docker-build.yml
│   └── deploy.yml
```

### 2. Configure Branch Protection Rules

In GitHub repository settings:

1. Go to **Settings → Branches**
2. Create rule for `main` branch
3. Enable:
   - ✅ Require status checks to pass
   - ✅ Dismiss stale PR approvals
   - ✅ Require branches to be up to date
   - ✅ Include admins in restrictions

### 3. Add Required Secrets

In GitHub repository settings:

Go to **Settings → Secrets and variables → Actions**

#### For Docker Build:
```
DOCKER_USERNAME        (your Docker Hub username)
DOCKER_PASSWORD        (your Docker Hub token)
```

#### For Deployment (self-hosted):
```
DEPLOY_SSH_HOST        (example: deploy.example.com)
DEPLOY_SSH_USER        (example: deploy)
DEPLOY_SSH_KEY         (private SSH key)
DEPLOY_SSH_PORT        (optional, default 22)
DEPLOY_PATH            (optional, default /opt/byp)
```

#### For Deployment (Heroku):
```
HEROKU_API_KEY         (from account settings)
HEROKU_APP_NAME        (your app name)
```

#### For Deployment (AWS):
```
AWS_REGION             (example: us-east-1)
AWS_ACCOUNT_ID         (your AWS account ID)
```

#### General:
```
DEPLOYMENT_URL         (where app is deployed, for GH environment)
```

### 4. Enable Codecov Integration (Optional)

1. Go to [codecov.io](https://codecov.io)
2. Sign in with GitHub
3. Enable repository
4. No token needed for public repos

### 5. Configure Dependabot (Optional)

Create `.github/dependabot.yml`:
```yaml
version: 2
updates:
  - package-ecosystem: "pip"
    directory: "/build-your-pc-backend/files"
    schedule:
      interval: "weekly"
```

## 🔧 Configuration

### Environment Variables in Workflows

**For tests.yml:**
```yaml
DATABASE_URL: postgresql+psycopg2://postgres:postgres@localhost:5432/build_your_pc_test
```

**For docker-build.yml:**
- No additional env vars needed (pulls from registry secrets)

**For deploy.yml:**
- Environment-specific variables in GitHub Environments
- Set in **Settings → Environments**

### Customizing Workflows

#### Run tests only on certain paths:
```yaml
on:
  push:
    paths:
      - 'build-your-pc-backend/**'
      - '.github/workflows/tests.yml'
```

#### Change Python versions:
```yaml
strategy:
  matrix:
    python-version: ['3.9', '3.10', '3.11', '3.12']
```

#### Schedule security scans:
```yaml
schedule:
  - cron: '0 2 * * *'  # Daily at 2 AM UTC
  # Alternative: '0 0 * * 0'  (Weekly on Sunday)
```

#### Skip deployment for certain commits:
```
[skip deploy]  # In commit message
```

## 📊 Monitoring & Reports

### GitHub Actions Dashboard

1. Go to repository **Actions** tab
2. See all workflow runs
3. Click workflow to see details
4. Check logs for each step

### Coverage Reports

**Codecov Integration:**
- Automatic comments on PRs showing coverage
- Dashboard at codecov.io
- Coverage trends over time

**Local coverage:**
```bash
cd build-your-pc-backend
pytest --cov=files --cov-report=html
open htmlcov/index.html
```

### Test Reports

**GitHub Actions Summary:**
- Automatically added to workflow summary
- Shows pass/fail count
- Links to failed test logs

**Locally:**
```bash
pytest --html=report.html
```

### Security Reports

**GitHub Security Tab:**
1. Go to repository **Security** tab
2. See Dependabot alerts
3. See code scanning alerts
4. View security policies

## 🐛 Troubleshooting

### Tests fail with "cannot connect to PostgreSQL"

**Check:**
```bash
# Verify postgres service is healthy
# In tests.yml, postgres service should have:
options: >-
  --health-cmd pg_isready
  --health-interval 10s
  --health-timeout 5s
  --health-retries 5
```

### Docker build fails with "layer not found"

**Solution:**
- Clear cache: Go to workflow → Re-run jobs → Clear caches
- Or add to docker-build.yml:
```yaml
- name: Clear cache
  run: gh actions-cache delete <cache-key> --confirm
  env:
    GH_TOKEN: ${{ secrets.GITHUB_TOKEN }}
```

### Deployment hangs or times out

**Check:**
```bash
# Verify SSH key works
ssh -i key.pem -p $PORT $USER@$HOST "echo OK"

# Verify Docker Compose on server
ssh -i key.pem $USER@$HOST "docker-compose --version"
```

### Coverage not uploading to Codecov

**Solution:**
```bash
# Check token (public repos don't need it, but doesn't hurt)
# In codecov step:
with:
  token: ${{ secrets.CODECOV_TOKEN }}  # Add if private
```

## ✅ Best Practices

### 1. Commit Messages

Use meaningful messages to control workflow behavior:

```bash
# Normal push - triggers all workflows
git commit -m "Fix login bug"

# Skip deployment
git commit -m "Fix typo [skip deploy]"

# Skip all CI
git commit -m "WIP: testing [skip ci]"
```

### 2. Branch Strategy

```
main (protected)
  ↑
develop
  ↑
feature/xxx
```

- Feature branches: Run tests, quality checks
- Develop: All checks pass
- Main: Deploy to production

### 3. Pull Request Checks

Before merging to main:
- ✅ All tests pass
- ✅ Code coverage maintained
- ✅ No security issues
- ✅ Code review approved
- ✅ Branches up to date

### 4. Secret Management

**DO:**
- Use GitHub Secrets for sensitive data
- Rotate secrets regularly
- Use different secrets per environment
- Create separate service accounts

**DON'T:**
- Commit secrets to repository
- Share secrets via chat/email
- Use the same secret for all environments
- Log or echo secrets

### 5. Workflow Performance

**Optimize for speed:**
```yaml
# Cache dependencies
- uses: actions/setup-python@v4
  with:
    cache: 'pip'

# Run jobs in parallel
jobs:
  test:
    runs-on: ubuntu-latest
  quality:
    runs-on: ubuntu-latest  # Runs alongside test
  security:
    runs-on: ubuntu-latest  # Runs alongside test & quality
```

### 6. Notifications

**Slack Integration (optional):**
```yaml
- name: Notify Slack
  if: failure()
  uses: 8398a7/action-slack@v3
  with:
    status: ${{ job.status }}
    webhook_url: ${{ secrets.SLACK_WEBHOOK }}
```

## 📈 Sample Workflow Run

### Successful Push to Main

```
✅ Tests (Python 3.11)
   ✅ Install dependencies
   ✅ Lint (flake8)
   ✅ Run pytest (130/130 passed)
   ✅ Coverage (82%)
   ✅ Upload to Codecov

✅ Code Quality
   ✅ Black format check
   ✅ isort imports
   ✅ Flake8 linting

✅ Security Scan
   ✅ Safety check
   ✅ Bandit scan

✅ Docker Build
   ✅ Build image
   ✅ Push to GHCR
   ✅ Push to Docker Hub
   Image: ghcr.io/user/byp-api:latest

⏳ Deploy (awaiting approval)
   Environment: production
   Awaiting: Manual approval or auto-deploy
```

## 🔗 Related Documentation

- [TESTING.md](../build-your-pc-backend/TESTING.md) — Test writing guide
- [DOCKER.md](DOCKER.md) — Docker setup
- [README.md](../build-your-pc-backend/README.md) — Backend docs
- [GitHub Actions Docs](https://docs.github.com/en/actions)

## 📚 Resources

- [GitHub Actions Documentation](https://docs.github.com/en/actions)
- [GitHub Actions Marketplace](https://github.com/marketplace?type=actions)
- [GitHub Environments](https://docs.github.com/en/actions/deployment/targeting-different-environments)
- [Branch Protection Rules](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository)

## ❓ FAQ

**Q: How do I manually trigger a workflow?**
```
1. Go to Actions tab
2. Select workflow
3. Click "Run workflow"
4. Select branch and options
```

**Q: How do I skip a workflow for a commit?**
```bash
# Add to commit message:
git commit -m "docs: update README [skip ci]"
```

**Q: Can I deploy to multiple environments?**
```yaml
# Yes! Use:
environments:
  - staging
  - production

# Set approval requirements per environment
```

**Q: How do I see workflow logs?**
```
1. Actions tab
2. Click workflow run
3. Click job name
4. Expand steps to see logs
```

**Q: Can I run workflows locally?**
```bash
# Install: https://github.com/nektos/act
act -l  # List workflows
act -j test  # Run specific job
```

---

**Start deploying with confidence!** 🚀

For help, check GitHub Actions documentation or open an issue in the repository.
