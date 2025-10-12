# Cleanup Action Plan - Task 10 Enhancement

## Overview
Based on review, this plan consolidates duplicate files, removes obsolete code, and simplifies the codebase for POC deployment.

---

## Phase 1: Delete Obsolete Files (5 minutes)

### Files to Delete Immediately

```bash
# Obsolete deployment files
rm streamlit_app/wait_and_redeploy.py  # Hardcoded service name
rm streamlit_app/Dockerfile.optimized  # Keep simple version for POC
rm agentcore/Dockerfile.multistage     # Keep simple version for POC

# Obsolete monitoring/kill switch files
rm scripts/cleanup_monitoring_stack.sh
rm scripts/test_emergency_stop.py
rm scripts/test_kill_switch.py
rm scripts/quick_test_kill_switch.sh

# Obsolete documentation
rm docs/AGENT_USAGE.md                 # Duplicate of agentcore docs
rm docs/EMERGENCY_STOP_GUIDE.md        # Emergency stop being removed
rm docs/KILL_SWITCH_GUIDE.md           # Kill switch being removed
rm docs/KILL_SWITCH_FAQ.md             # Kill switch being removed
rm docs/KILL_SWITCH_TESTING.md         # Kill switch being removed
rm docs/MONITORING_SCOPE.md            # Monitoring stack being removed
rm docs/STREAMLIT_APP_GUIDE.md         # Duplicate of streamlit_app/README.md
```

**Validation:**
```bash
# Verify files are deleted
ls -la streamlit_app/wait_and_redeploy.py 2>&1 | grep "No such file"
ls -la scripts/test_kill_switch.py 2>&1 | grep "No such file"
```

---

## Phase 2: Fix Lambda Code Duplication (15 minutes)

### Problem
Files duplicated between `src/` and `lambda_functions/`:
- config.py
- models.py  
- data_utils.py

### Solution
Copy `src/` directory during CDK bundling instead of maintaining duplicates.

### Step 1: Update CDK Bundling

**File:** `infrastructure/stacks/soccer_analytics_stack.py`

**Find (around line 375):**
```python
code=lambda_.Code.from_asset(
    "lambda_functions",
    bundling={
        "image": lambda_.Runtime.PYTHON_3_12.bundling_image,
        "command": [
            "bash",
            "-c",
            "pip install -r requirements.txt -t /asset-output && cp -au . /asset-output",
        ],
    },
),
```

**Replace with:**
```python
code=lambda_.Code.from_asset(
    ".",  # Start from project root
    bundling={
        "image": lambda_.Runtime.PYTHON_3_12.bundling_image,
        "command": [
            "bash",
            "-c",
            # Install dependencies
            "pip install -r lambda_functions/requirements.txt -t /asset-output && "
            # Copy Lambda handlers only
            "cp lambda_functions/pdf_processor_handler.py /asset-output/ && "
            "cp lambda_functions/pdf_processor.py /asset-output/ && "
            "cp lambda_functions/kill_switch_handler.py /asset-output/ && "
            # Copy shared src/ directory
            "cp -r src /asset-output/",
        ],
    },
),
```

### Step 2: Update Lambda Handler Imports

**File:** `lambda_functions/pdf_processor_handler.py`

**Find:**
```python
from pdf_processor import PDFProcessor
from config import Config
```

**Replace with:**
```python
from pdf_processor import PDFProcessor
from src.config import Config
from src.models import GameDataRecord
from src.data_utils import DataManager
```

**File:** `lambda_functions/kill_switch_handler.py`

Update imports similarly:
```python
from src.config import Config
```

### Step 3: Delete Duplicate Files

```bash
# Delete duplicates from lambda_functions/
rm lambda_functions/config.py
rm lambda_functions/models.py
rm lambda_functions/data_utils.py
```

### Step 4: Update .gitignore

Add to `.gitignore`:
```
# Lambda function duplicates (use src/ instead)
lambda_functions/config.py
lambda_functions/models.py
lambda_functions/data_utils.py
```

### Step 5: Test

```bash
# Test CDK synthesis
cdk synth

# Verify bundling includes src/
# (Check cdk.out/ for bundled assets)

# Test Lambda imports locally
uv run python -c "import sys; sys.path.insert(0, 'lambda_functions'); from pdf_processor_handler import handler; print('✅ Imports work')"
```

---

## Phase 3: Consolidate AgentCore Documentation (2 hours)

### Current State: 12 Files
- README.md
- QUICKSTART.md
- DEPLOYMENT.md
- DEVELOPMENT.md
- AGENT_USAGE_GUIDE.md
- FAQ.md
- IAM_PERMISSIONS.md
- AUTOMATED_IAM_PERMISSIONS.md
- SECURITY.md
- SECURITY_CHECKLIST.md
- CLEANUP.md
- RATE_LIMITING_QUICKSTART.md

### Target State: 4 Files

#### 1. README.md (Main Documentation)
**Merge content from:**
- Current README.md
- QUICKSTART.md → Quick Start section
- DEVELOPMENT.md → Development section
- AGENT_USAGE_GUIDE.md → Usage section
- RATE_LIMITING_QUICKSTART.md → Rate Limiting section

**Structure:**
```markdown
# AgentCore Runtime

## Overview
## Quick Start
## Usage
## Rate Limiting
## Development
## See Also
```

#### 2. DEPLOYMENT.md (Complete Deployment Guide)
**Merge content from:**
- Current DEPLOYMENT.md
- IAM_PERMISSIONS.md → IAM Permissions section
- AUTOMATED_IAM_PERMISSIONS.md → Automated Setup section
- CLEANUP.md → Cleanup section

**Structure:**
```markdown
# AgentCore Deployment Guide

## Prerequisites
## IAM Permissions
## Deployment Steps
## Verification
## Cleanup
## Troubleshooting
```

#### 3. SECURITY.md (Security Guide)
**Merge content from:**
- Current SECURITY.md
- SECURITY_CHECKLIST.md → Checklist section

**Structure:**
```markdown
# AgentCore Security Guide

## Security Best Practices
## Authentication & Authorization
## Network Security
## Data Protection
## Security Checklist
```

#### 4. FAQ.md (Keep as-is)
**No changes needed** - already consolidated

### Files to Delete After Merge:
```bash
cd agentcore/
rm QUICKSTART.md
rm DEVELOPMENT.md
rm AGENT_USAGE_GUIDE.md
rm IAM_PERMISSIONS.md
rm AUTOMATED_IAM_PERMISSIONS.md
rm SECURITY_CHECKLIST.md
rm CLEANUP.md
rm RATE_LIMITING_QUICKSTART.md
```

---

## Phase 4: Consolidate Streamlit Documentation (1 hour)

### Current State: 6 Files
- README.md
- DEPLOYMENT_OPTIONS.md
- TESTING_GUIDE.md
- TROUBLESHOOTING.md
- USER_GUIDE.md
- SECURITY_CHECKLIST.md

### Target State: 3 Files

#### 1. README.md (Main Documentation)
**Merge content from:**
- Current README.md
- DEPLOYMENT_OPTIONS.md → Deployment section
- USER_GUIDE.md → Usage section

**Structure:**
```markdown
# Streamlit App

## Overview
## Deployment Options
## Usage Guide
## Configuration
## See Also
```

#### 2. TESTING_GUIDE.md (Keep as-is)
**No changes needed**

#### 3. TROUBLESHOOTING.md (Enhanced)
**Merge content from:**
- Current TROUBLESHOOTING.md
- SECURITY_CHECKLIST.md → Security section

**Structure:**
```markdown
# Troubleshooting Guide

## Common Issues
## Deployment Issues
## Authentication Issues
## Security Checklist
## Getting Help
```

### Files to Delete After Merge:
```bash
cd streamlit_app/
rm DEPLOYMENT_OPTIONS.md
rm USER_GUIDE.md
rm SECURITY_CHECKLIST.md
```

---

## Phase 5: Update References (30 minutes)

### Files That May Reference Deleted Documentation

**Check and update:**
- `README.md` (root)
- `docs/README.md`
- `agentcore/README.md`
- `streamlit_app/README.md`

**Search for broken links:**
```bash
# Find references to deleted files
grep -r "QUICKSTART.md" . --exclude-dir=.git --exclude-dir=.venv
grep -r "KILL_SWITCH" . --exclude-dir=.git --exclude-dir=.venv
grep -r "EMERGENCY_STOP" . --exclude-dir=.git --exclude-dir=.venv
```

---

## Phase 6: Final Validation (15 minutes)

### Checklist

```bash
# 1. Verify no duplicate code files
find . -name "config.py" -not -path "./.venv/*" -not -path "./.git/*"
# Should only show: src/config.py

find . -name "models.py" -not -path "./.venv/*" -not -path "./.git/*"
# Should only show: src/models.py

find . -name "data_utils.py" -not -path "./.venv/*" -not -path "./.git/*"
# Should only show: src/data_utils.py

# 2. Verify obsolete files are deleted
ls streamlit_app/wait_and_redeploy.py 2>&1 | grep "No such file"
ls scripts/test_kill_switch.py 2>&1 | grep "No such file"
ls docs/KILL_SWITCH_GUIDE.md 2>&1 | grep "No such file"

# 3. Test Lambda imports
uv run python -c "import sys; sys.path.insert(0, 'lambda_functions'); from pdf_processor_handler import handler; print('✅ Lambda imports work')"

# 4. Test CDK synthesis
cdk synth

# 5. Run tests
uv run pytest tests/ -v

# 6. Check for broken documentation links
grep -r "QUICKSTART.md" . --exclude-dir=.git --exclude-dir=.venv
grep -r "KILL_SWITCH" . --exclude-dir=.git --exclude-dir=.venv
```

---

## Summary of Changes

### Files Deleted: ~25 files
- 4 obsolete deployment files
- 4 obsolete test files
- 7 obsolete documentation files
- 3 duplicate code files (config, models, data_utils from lambda_functions/)
- 2 duplicate Dockerfiles (optimized versions)
- 8 consolidated AgentCore docs
- 3 consolidated Streamlit docs

### Files Modified: ~5 files
- `infrastructure/stacks/soccer_analytics_stack.py` (Lambda bundling)
- `lambda_functions/pdf_processor_handler.py` (imports)
- `lambda_functions/kill_switch_handler.py` (imports)
- `.gitignore` (prevent duplicate recreation)
- Various README files (update links)

### Files Created: 0 files
- All consolidation is merging existing content

---

## Expected Benefits

✅ **Reduced file count:** ~25 fewer files
✅ **No code duplication:** Single source of truth in `src/`
✅ **Clearer structure:** Lambda-specific code in `lambda_functions/`, shared code in `src/`
✅ **Simpler documentation:** 4 AgentCore docs instead of 12, 3 Streamlit docs instead of 6
✅ **Easier maintenance:** Update once, not multiple times
✅ **Faster onboarding:** Less documentation to read
✅ **Smaller repository:** Easier to navigate

---

## Time Estimate

- Phase 1 (Delete obsolete): 5 minutes
- Phase 2 (Fix Lambda duplication): 15 minutes
- Phase 3 (AgentCore docs): 2 hours
- Phase 4 (Streamlit docs): 1 hour
- Phase 5 (Update references): 30 minutes
- Phase 6 (Validation): 15 minutes

**Total: ~4 hours**

---

## Integration with Task 10

This cleanup should be done as part of:
- **Task 10.1** - Phase 1 & 2 (delete obsolete, fix Lambda duplication)
- **Task 10.5** - Phase 3 & 4 (consolidate documentation)
- **Task 10.5** - Phase 5 & 6 (update references, validate)
