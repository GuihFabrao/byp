# 🔐 GitHub Actions Setup Guide

Step-by-step guide to configure GitHub Actions for Build Your PC project.

## 📋 Prerequisites

- GitHub account with repository access
- (Optional) Docker Hub account for image registry
- (Optional) Codecov account for coverage tracking
- (Optional) Deployment server access (SSH or Heroku)

## 🛠️ Step 1: Add Repository Secrets

### Where to Add Secrets

1. Go to your GitHub repository
2. Click **Settings**
3. Left sidebar: **Secrets and variables** → **Actions**
4. Click **New repository secret**

### Required Secrets

#### For Testing (Optional but Recommended)

These are auto-configured if you follow the test setup, but you can override:

```
SECRET_KEY_FOR_TESTS      (optional, generated if not provided)
DATABASE_TEST_URL         (optional, uses SQLite if not provided)
```

#### For Docker Registry

**If using Docker Hub:**
```
DOCKER_USERNAME           Value: your-dockerhub-username
DOCKER_PASSWORD           Value: your-dockerhub-access-token
```

**If using GitHub Container Registry (free):**
```
(No secrets needed - uses GITHUB_TOKEN automatically)
```

**To get Docker Hub token:**
1. Go to hub.docker.com
2. Account Settings → Security
3. Create access token
4. Copy and paste into GitHub secret

#### For Deployment (Self-Hosted)

If deploying to your own server via SSH:

```
DEPLOY_SSH_HOST           Value: your-server.com or 192.168.1.100
DEPLOY_SSH_USER           Value: deploy (recommended)
DEPLOY_SSH_KEY            Value: (private SSH key content)
DEPLOY_SSH_PORT           Value: 22 (or custom port)
DEPLOY_PATH               Value: /opt/byp-app (deployment directory)
```

**To create SSH key:**
```bash
# Generate key pair
ssh-keygen -t rsa -b 4096 -f byp_deploy -N ""

# Copy public key to server
ssh-copy-id -i byp_deploy.pub deploy@your-server.com

# Get private key content
cat byp_deploy
# Copy entire output to DEPLOY_SSH_KEY secret
```

#### For Heroku Deployment

If deploying to Heroku:

```
HEROKU_API_KEY            Value: (from account settings)
HEROKU_APP_NAME           Value: your-app-name
```

**To get Heroku API Key:**
1. Go to heroku.com
2. Account Settings
3. API Key section
4. Reveal and copy

#### For AWS Deployment

If deploying to AWS:

```
AWS_REGION                Value: us-east-1
AWS_ACCOUNT_ID            Value: 123456789012
```

**Plus set up GitHub OIDC provider** (see AWS section below)

## 🐙 Step 2: Configure GitHub OIDC (For AWS)

For AWS deployments using OIDC (no long-lived credentials):

### Create IAM Role in AWS

```bash
# 1. Create trust policy (save as trust-policy.json)
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {
        "Federated": "arn:aws:iam::ACCOUNT_ID:oidc-provider/token.actions.githubusercontent.com"
      },
      "Action": "sts:AssumeRoleWithWebIdentity",
      "Condition": {
        "StringLike": {
          "token.actions.githubusercontent.com:sub": "repo:OWNER/REPO:ref:refs/heads/main"
        }
      }
    }
  ]
}

# 2. Create role
aws iam create-role \
  --role-name github-deploy \
  --assume-role-policy-document file://trust-policy.json

# 3. Attach policy
aws iam attach-role-policy \
  --role-name github-deploy \
  --policy-arn arn:aws:iam::aws:policy/AmazonECS_FullAccess
```

## 🔔 Step 3: Configure Environment Protection (Optional)

For production deployments to require approval:

1. Go to repository **Settings → Environments**
2. Click **New environment**
3. Name: `production`
4. Add protection rules:
   - ✅ Require reviewers (select admins)
   - ✅ Restrict branches to `main`
5. Add deployment secrets (optional)

## 📝 Step 4: Update Workflows for Your Setup

### For Heroku:

In `.github/workflows/deploy.yml`, uncomment:
```yaml
- name: Deploy to Heroku
  if: ${{ secrets.HEROKU_API_KEY != '' }}
  run: |
    git remote add heroku https://git.heroku.com/${{ secrets.HEROKU_APP_NAME }}.git
    git push heroku main
```

### For AWS:

In `.github/workflows/deploy.yml`, update:
```yaml
- name: Configure AWS credentials
  uses: aws-actions/configure-aws-credentials@v2
  with:
    role-to-assume: arn:aws:iam::${{ secrets.AWS_ACCOUNT_ID }}:role/github-deploy
    aws-region: ${{ secrets.AWS_REGION }}
```

### For Self-Hosted:

In `.github/workflows/deploy.yml`, ensure this is uncommented:
```yaml
- name: Deploy via SSH (self-hosted)
  if: ${{ secrets.DEPLOY_SSH_HOST != '' }}
  uses: appleboy/ssh-action@master
  with:
    host: ${{ secrets.DEPLOY_SSH_HOST }}
    username: ${{ secrets.DEPLOY_SSH_USER }}
    key: ${{ secrets.DEPLOY_SSH_KEY }}
```

## ✅ Step 5: Verify Setup

### Test Secrets Are Available

Add this temporary step to any workflow:

```yaml
- name: Verify secrets
  run: |
    echo "Docker secrets available: ${{ secrets.DOCKER_USERNAME != '' }}"
    echo "SSH secrets available: ${{ secrets.DEPLOY_SSH_HOST != '' }}"
    echo "Heroku secrets available: ${{ secrets.HEROKU_API_KEY != '' }}"
```

### Test a Workflow Manually

1. Go to **Actions** tab
2. Select workflow
3. Click **Run workflow**
4. Watch logs

### Check Test Results

1. Go to **Actions** tab
2. Click latest workflow run
3. Check each job status
4. Expand job to see logs

## 🔄 Step 6: Enable Branch Protection (Recommended)

1. Go to **Settings → Branches**
2. Add rule for `main` branch
3. Enable:
   - ✅ Require a pull request before merging
   - ✅ Require status checks to pass before merging
   - ✅ Require branches to be up to date before merging
   - ✅ Require code reviews before merging

Required status checks:
- ✅ Tests (all Python versions)
- ✅ Code Quality
- ✅ Security Scan

## 📊 Step 7: Configure Codecov (Optional)

1. Go to [codecov.io](https://codecov.io)
2. Click **Sign in with GitHub**
3. Authorize app
4. Select your repository
5. No further setup needed for public repos!

Codecov will:
- Comment on PRs with coverage changes
- Track coverage over time
- Fail builds if coverage drops (optional)

## 🔐 Step 8: Secure Your Setup

### Do's:
- ✅ Rotate secrets regularly
- ✅ Use fine-grained tokens (with limited permissions)
- ✅ Create separate secrets per environment
- ✅ Review who has access to secrets
- ✅ Audit workflow runs periodically

### Don'ts:
- ❌ Don't commit secrets to repository
- ❌ Don't share secrets via chat/email
- ❌ Don't use the same token for multiple services
- ❌ Don't add unnecessary people to repo settings

## 🚀 Step 9: First Deployment

### Test the Pipeline:

```bash
# 1. Make a small change
echo "# Test" >> README.md

# 2. Push to main
git add README.md
git commit -m "Test workflow"
git push origin main

# 3. Watch in GitHub Actions tab
# All workflows should pass
```

### Manual Deployment (if needed):

```bash
# Go to Actions tab
# Select "Deploy to Production" workflow
# Click "Run workflow"
# Select branch and environment
# Approve when prompted
```

## 📋 Checklist

- [ ] Repository secrets added
- [ ] Workflows updated for your setup
- [ ] Branch protection rules enabled
- [ ] Environment protection configured
- [ ] SSH/deployment credentials tested
- [ ] First test deployment completed
- [ ] Codecov configured (optional)
- [ ] Team members notified

## 📞 Troubleshooting

### "Secret not found" error

```
✅ Check name matches exactly (case-sensitive)
✅ Check secret is added to correct scope (repository, not organization)
✅ Check organization/admin hasn't disabled Actions
```

### Deployment fails with "Permission denied"

```
✅ Verify SSH key has correct permissions:
   chmod 600 ~/.ssh/id_rsa

✅ Test SSH access manually:
   ssh -i key.pem user@host "echo OK"

✅ Check public key is in server's ~/.ssh/authorized_keys
```

### Docker build push fails

```
✅ Check Docker credentials are correct
✅ Check Docker Hub token has push access
✅ Verify repository name matches Docker Hub username
```

### Tests fail in Actions but pass locally

```
✅ Check Python version matches (use same version)
✅ Check DATABASE_URL environment variable
✅ Check dependencies installed with: pip install -r requirements.txt
✅ Run locally with: pytest
```

## 🎓 Learning Resources

- [GitHub Actions Documentation](https://docs.github.com/en/actions)
- [Managing secrets in Actions](https://docs.github.com/en/actions/security-guides/encrypted-secrets)
- [Using environments](https://docs.github.com/en/actions/deployment/targeting-different-environments)
- [Workflow syntax](https://docs.github.com/en/actions/using-workflows/workflow-syntax-for-github-actions)

## ✨ Next Steps

After setup is complete:

1. Push a commit to main
2. Watch Actions run automatically
3. Review deployment (if applicable)
4. Set up Slack notifications (optional)
5. Configure branch protection rules
6. Brief team on deployment process

---

**Need help?** Check workflow logs in Actions tab or GitHub documentation.
