# CDK Operations Guide

Complete guide for managing your CDK infrastructure lifecycle.

---

## Table of Contents

1. [Bootstrap](#bootstrap)
2. [Deploy](#deploy)
3. [Update](#update)
4. [Delete](#delete)
5. [Troubleshooting](#troubleshooting)
6. [State Management](#state-management)

---

## Bootstrap

### What is Bootstrap?

One-time setup that creates infrastructure CDK needs to deploy your stacks.

### When to Bootstrap

- ✅ First time using CDK in an AWS account/region
- ✅ When upgrading CDK bootstrap version
- ❌ NOT needed for every deployment

### How to Bootstrap

```bash
# Make sure you're authenticated
aws sso login

# Bootstrap your account/region
cdk bootstrap

# Or with specific account/region
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
cdk bootstrap aws://${ACCOUNT_ID}/us-east-1
```

### What Gets Created

**Stack Name:** `CDKToolkit`

**Resources:**
- S3 Bucket: `cdk-hnb659fds-assets-{ACCOUNT}-{REGION}`
- ECR Repository: `cdk-hnb659fds-container-assets-{ACCOUNT}-{REGION}`
- IAM Roles:
  - `cdk-hnb659fds-cfn-exec-role-{ACCOUNT}-{REGION}`
  - `cdk-hnb659fds-deploy-role-{ACCOUNT}-{REGION}`
  - `cdk-hnb659fds-file-publishing-role-{ACCOUNT}-{REGION}`
  - `cdk-hnb659fds-image-publishing-role-{ACCOUNT}-{REGION}`
  - `cdk-hnb659fds-lookup-role-{ACCOUNT}-{REGION}`
- SSM Parameter: `/cdk-bootstrap/hnb659fds/version`

### Cost

- **S3 Storage:** ~$0.023/GB/month (minimal - just Lambda code)
- **IAM Roles:** Free
- **Total:** < $0.10/month

### Check Bootstrap Status

```bash
# Check if bootstrapped
aws cloudformation describe-stacks --stack-name CDKToolkit --no-cli-pager

# Check bootstrap version
aws ssm get-parameter --name /cdk-bootstrap/hnb659fds/version
```

---

## Deploy

### Initial Deployment

```bash
# 1. Authenticate
aws sso login

# 2. Preview what will be deployed
cdk synth

# 4. Deploy all stacks
cdk deploy --all

# Or deploy specific stack
cdk deploy soccer-analytics-dev-yourname-main
```

### What Happens During Deploy

1. **Synthesize:** CDK converts Python → CloudFormation templates
2. **Upload Assets:** Lambda code uploaded to S3 bootstrap bucket
3. **Create Changeset:** CloudFormation prepares changes
4. **Review:** You approve IAM changes
5. **Execute:** CloudFormation creates resources
6. **Complete:** Stack outputs displayed

### Deployment Order

CDK automatically handles dependencies:
1. `soccer-analytics-dev-{name}-monitoring` (first)
2. `soccer-analytics-dev-{name}-main` (second, depends on monitoring)

### Verify Deployment

```bash
# List deployed stacks
cdk list

# Check stack status
aws cloudformation describe-stacks \
  --stack-name soccer-analytics-dev-yourname-main \
  --no-cli-pager

# Get stack outputs
aws cloudformation describe-stacks \
  --stack-name soccer-analytics-dev-yourname-main \
  --query 'Stacks[0].Outputs' \
  --no-cli-pager
```

---

## Update

### Making Changes

```bash
# 1. Edit your CDK code (infrastructure/stacks/*.py)

# 2. Preview changes
cdk diff

# 3. Deploy updates
cdk deploy --all
```

### What Gets Updated

CloudFormation determines what changed:
- **Add:** New resources created
- **Modify:** Existing resources updated (may require replacement)
- **Remove:** Old resources deleted

### Safe Updates

```bash
# See what will change before deploying
cdk diff soccer-analytics-dev-yourname-main

# Deploy with approval for each stack
cdk deploy --all --require-approval=broadening
```

---

## Delete

### Delete Your Application Stacks

#### Option 1: CDK Command (Recommended)

```bash
# Delete all stacks (automatic correct order)
cdk destroy --all

# Or delete specific stack
cdk destroy soccer-analytics-dev-yourname-main
cdk destroy soccer-analytics-dev-yourname-monitoring
```

**What happens:**
- CDK calls CloudFormation to delete stacks
- S3 buckets are emptied automatically (due to `auto_delete_objects=True`)
- All resources deleted in correct order
- IAM roles, Lambda functions, DynamoDB tables all removed

#### Option 2: AWS CLI

```bash
# Delete main stack first (has dependency)
aws cloudformation delete-stack --stack-name soccer-analytics-dev-yourname-main

# Wait for completion
aws cloudformation wait stack-delete-complete --stack-name soccer-analytics-dev-yourname-main

# Then delete monitoring stack
aws cloudformation delete-stack --stack-name soccer-analytics-dev-yourname-monitoring
```

#### Option 3: AWS Console

1. Go to CloudFormation console
2. Select stack
3. Click "Delete"
4. Confirm deletion

### Delete Bootstrap Resources

**⚠️ WARNING: Only do this if you're completely done with CDK in this account/region!**

```bash
# This deletes the CDKToolkit stack and all bootstrap resources
aws cloudformation delete-stack --stack-name CDKToolkit

# Wait for completion
aws cloudformation wait stack-delete-complete --stack-name CDKToolkit
```

**Impact:**
- ❌ ALL CDK projects in this account/region will break
- ❌ You'll need to re-bootstrap before deploying any CDK project
- ✅ Saves ~$0.10/month in S3 costs

**When to delete bootstrap:**
- Closing AWS account
- Never using CDK again in this account/region
- Upgrading bootstrap version (delete old, create new)

### Verify Deletion

```bash
# Check if stacks are deleted
aws cloudformation list-stacks \
  --stack-status-filter DELETE_COMPLETE \
  --no-cli-pager

# Verify no resources remain
aws cloudformation describe-stacks \
  --stack-name soccer-analytics-dev-yourname-main \
  --no-cli-pager
# Should return: "Stack with id soccer-analytics-dev-yourname-main does not exist"
```

---

## State Management

### Where is Deployment State Stored?

#### Local (Your Machine)

**Location:** `cdk.out/` directory

**Contents:**
- `manifest.json` - List of stacks and assets
- `*.template.json` - CloudFormation templates
- `tree.json` - Visual representation
- `asset.*` - Bundled Lambda code

**Purpose:** Temporary synthesis output (can be deleted, regenerated with `cdk synth`)

**Git:** Should be in `.gitignore` (already configured)

#### AWS (CloudFormation)

**Location:** CloudFormation service in your AWS account

**What's stored:**
- Stack metadata (name, status, creation time)
- Resource IDs (S3 bucket names, Lambda ARNs, etc.)
- Stack outputs (bucket names, table names, etc.)
- Stack parameters
- Current state of all resources
- Change history

**How CDK uses it:**
- CDK queries CloudFormation to see what's deployed
- Compares current state with desired state
- Generates changesets for updates

### View Deployment State

```bash
# List all stacks
aws cloudformation list-stacks --no-cli-pager

# Get stack details
aws cloudformation describe-stacks \
  --stack-name soccer-analytics-dev-yourname-main \
  --no-cli-pager

# Get stack resources
aws cloudformation describe-stack-resources \
  --stack-name soccer-analytics-dev-yourname-main \
  --no-cli-pager

# Get stack events (deployment history)
aws cloudformation describe-stack-events \
  --stack-name soccer-analytics-dev-yourname-main \
  --no-cli-pager
```

### Stack Naming

Your stacks are named based on environment variables:

```python
# From infrastructure/app.py
# Stack naming now uses AWS account ID automatically
stack_name = f"soccer-analytics-{account_id[-8:]}"
```

**Examples:**
- `soccer-analytics-dev-yourname-monitoring`
- `soccer-analytics-dev-yourname-main`
- `soccer-analytics-prod-team-monitoring`

### No Local State Files

**Unlike Terraform:**
- ❌ No `terraform.tfstate` file
- ❌ No local state to manage
- ✅ CloudFormation is the source of truth
- ✅ Can deploy from any machine (just need AWS credentials)

---

## Troubleshooting

### Authentication Issues

**Problem:** `Token has expired and refresh failed`

**Solution:**
```bash
aws sso login
cdk deploy --all
```

### Stack Already Exists

**Problem:** `Stack already exists`

**Solution:**
```bash
# Update existing stack instead
cdk deploy --all

# Or delete and recreate
cdk destroy --all
cdk deploy --all
```

### Resource Already Exists

**Problem:** `Bucket already exists`

**Solution:**
```bash
# Stack names are based on AWS account ID
# Deploy to a different AWS account for isolation
cdk deploy --all

# Or delete existing resources manually
aws s3 rb s3://soccer-analytics-dev-yourname-main-pdfs --force
```

### Deployment Stuck

**Problem:** Stack stuck in `CREATE_IN_PROGRESS` or `UPDATE_IN_PROGRESS`

**Solution:**
```bash
# Check stack events for errors
aws cloudformation describe-stack-events \
  --stack-name soccer-analytics-dev-yourname-main \
  --no-cli-pager | head -50

# If truly stuck, delete and recreate
aws cloudformation delete-stack --stack-name soccer-analytics-dev-yourname-main
```

### Permission Denied

**Problem:** `User is not authorized to perform: cloudformation:CreateStack`

**Solution:**
```bash
# Verify your IAM permissions
aws sts get-caller-identity

# Make sure you have AdministratorAccess or equivalent
# Contact your AWS administrator if needed
```

### Bootstrap Not Found

**Problem:** `Has the environment been bootstrapped?`

**Solution:**
```bash
# Bootstrap your account/region
cdk bootstrap
```

---

## Quick Reference

### Common Commands

```bash
# Authentication
aws sso login

# Preview
cdk synth                    # Generate CloudFormation templates
cdk diff                     # Show what will change
cdk list                     # List all stacks

# Deploy
cdk deploy --all             # Deploy all stacks
cdk deploy <stack-name>      # Deploy specific stack

# Delete
cdk destroy --all            # Delete all stacks
cdk destroy <stack-name>     # Delete specific stack

# Info
aws cloudformation list-stacks --no-cli-pager
aws cloudformation describe-stacks --stack-name <name> --no-cli-pager
```

### Stack Names

Based on your AWS account:
- Stack: `soccer-analytics-{last_8_digits_of_account_id}`

### Environment Variables

No environment variables are required. Resource naming uses your AWS account ID automatically.

---

## Cost Management

### Application Stacks

**Monthly costs (estimated):**
- S3: ~$0.023/GB (minimal for PDFs)
- DynamoDB: On-demand (pay per request)
- Lambda: $0.20 per 1M requests + compute
- CloudWatch Logs: ~$0.50/GB ingested
- CloudWatch Alarms: $0.10/alarm × 3 = $0.30
- SNS: First 1,000 emails free

**Total:** ~$1-5/month for POC usage

### Bootstrap Resources

**Monthly costs:**
- S3 Storage: < $0.10/month
- IAM Roles: Free

**Total:** < $0.10/month

### Delete to Save Costs

```bash
# Delete application stacks (saves most costs)
cdk destroy --all

# Keep bootstrap resources (minimal cost, needed for future deployments)
# Don't delete CDKToolkit unless you're done with CDK forever
```

---

## Best Practices

### 1. Use Environment Variables

```bash
# No environment variables needed - uses AWS account ID automatically
```

### 2. Preview Before Deploying

```bash
cdk diff  # See what will change
```

### 3. Use Descriptive Stack Names

```bash
# Good: soccer-analytics-dev-yourname-main
# Bad: my-stack
```

### 4. Keep Bootstrap Resources

- Don't delete CDKToolkit unless absolutely necessary
- Shared across all CDK projects
- Minimal cost

### 5. Clean Up Test Stacks

```bash
# Delete when done testing
cdk destroy --all
```

### 6. Version Control

```bash
# Commit CDK code
git add infrastructure/
git commit -m "Add CDK infrastructure"

# Don't commit cdk.out/ (already in .gitignore)
```

---

## Summary

### Lifecycle Commands

```bash
# 1. Bootstrap (one-time)
cdk bootstrap

# 2. Deploy
cdk deploy --all

# 3. Update
cdk deploy --all

# 4. Delete
cdk destroy --all

# 5. Delete bootstrap (optional, rarely needed)
aws cloudformation delete-stack --stack-name CDKToolkit
```

### State Storage

- **Local:** `cdk.out/` (temporary, can be regenerated)
- **AWS:** CloudFormation (permanent, source of truth)
- **No local state files** (unlike Terraform)

### Stack References

- CDK references stacks by **name**
- Names based on environment variables
- CloudFormation stores all deployment state
