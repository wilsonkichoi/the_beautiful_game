# Duplicate Files Review & Cleanup Recommendations

## Overview
This document identifies duplicate and redundant files in the codebase that should be cleaned up as part of task 10 deployment refinement.

---

## 🔴 CRITICAL DUPLICATES - Must Clean Up

### 1. **Exact Duplicates: config.py**

**Files:**
- `src/config.py` (1,234 bytes)
- `lambda_functions/config.py` (1,234 bytes)

**Status:** 99% identical (only minor difference in DYNAMODB_TABLE_NAME property)

**Issue:** Maintaining two copies of the same configuration is error-prone

**Recommendation:** ✅ **KEEP `src/config.py` and DELETE `lambda_functions/config.py`**

**Reason:**
- Lambda functions can import from `src/` directory
- Single source of truth for configuration
- Easier to maintain

**Action:**
```bash
# Delete duplicate
rm lambda_functions/config.py

# Update imports in lambda_functions/*.py
# Change: from config import Config
# To: from src.config import Config
```

---

### 2. **Exact Duplicates: models.py**

**Files:**
- `src/models.py` (100% identical)
- `lambda_functions/models.py` (100% identical)

**Status:** Completely identical - 100% duplicate

**Recommendation:** ✅ **KEEP `src/models.py` and DELETE `lambda_functions/models.py`**

**Reason:**
- Identical code
- Lambda functions can import from `src/`
- Single source of truth

**Action:**
```bash
# Delete duplicate
rm lambda_functions/models.py

# Update imports in lambda_functions/*.py
# Change: from models import GameDataRecord
# To: from src.models import GameDataRecord
```

---

### 3. **Exact Duplicates: data_utils.py**

**Files:**
- `src/data_utils.py` (100% identical)
- `lambda_functions/data_utils.py` (100% identical)

**Status:** Completely identical - 100% duplicate

**Recommendation:** ✅ **KEEP `src/data_utils.py` and DELETE `lambda_functions/data_utils.py`**

**Reason:**
- Identical code
- Lambda functions can import from `src/`
- Single source of truth

**Action:**
```bash
# Delete duplicate
rm lambda_functions/data_utils.py

# Update imports in lambda_functions/*.py
# Change: from data_utils import DataManager
# To: from src.data_utils import DataManager
```

---

## 🟡 SIMILAR FILES - Choose One

### 4. **Dockerfiles: AgentCore**

**Files:**
- `agentcore/Dockerfile` (current, uses uv)
- `agentcore/Dockerfile.multistage` (production-optimized, multi-stage)

**Differences:**
- `Dockerfile`: Simple, single-stage, uses uv, includes OpenTelemetry
- `Dockerfile.multistage`: Multi-stage build, smaller image, uses gunicorn, includes health checks

**Recommendation:** ⚠️ **KEEP BOTH for now, but document which to use**

**Reason:**
- `Dockerfile` - for development and current deployment
- `Dockerfile.multistage` - for future production optimization

**Action:**
- Add comment in both files explaining when to use each
- Consider consolidating in future when production-ready

---

### 5. **Dockerfiles: Streamlit**

**Files:**
- `streamlit_app/Dockerfile` (simple, current)
- `streamlit_app/Dockerfile.optimized` (multi-stage, security-focused)

**Differences:**
- `Dockerfile`: Simple, single-stage, quick builds
- `Dockerfile.optimized`: Multi-stage, non-root user, health checks, smaller image

**Recommendation:** ⚠️ **KEEP BOTH for now, but document which to use**

**Reason:**
- `Dockerfile` - for development and quick testing
- `Dockerfile.optimized` - for production deployment

**Action:**
- Add comment in both files explaining when to use each
- Update deployment scripts to use optimized version for production

---

## 🟢 DOCUMENTATION DUPLICATES - Consolidate

### 6. **AgentCore Documentation**

**Files in `agentcore/`:**
- `README.md` - Main documentation
- `QUICKSTART.md` - Quick start guide
- `DEPLOYMENT.md` - Deployment instructions
- `DEVELOPMENT.md` - Development guide
- `AGENT_USAGE_GUIDE.md` - Usage guide
- `FAQ.md` - Frequently asked questions
- `IAM_PERMISSIONS.md` - IAM permissions
- `AUTOMATED_IAM_PERMISSIONS.md` - Automated IAM setup
- `SECURITY.md` - Security guide
- `SECURITY_CHECKLIST.md` - Security checklist
- `CLEANUP.md` - Cleanup instructions
- `RATE_LIMITING_QUICKSTART.md` - Rate limiting guide

**Issue:** 12 documentation files with overlapping content

**Recommendation:** ✅ **Consolidate into 3-4 files**

**Suggested Structure:**
1. **README.md** - Overview, quick start, basic usage
2. **DEPLOYMENT.md** - Complete deployment guide (merge QUICKSTART, IAM_PERMISSIONS, AUTOMATED_IAM_PERMISSIONS)
3. **SECURITY.md** - Security guide (merge SECURITY_CHECKLIST)
4. **FAQ.md** - Keep as-is for troubleshooting

**Delete:**
- `QUICKSTART.md` (merge into README)
- `DEVELOPMENT.md` (merge into README)
- `AGENT_USAGE_GUIDE.md` (merge into README)
- `IAM_PERMISSIONS.md` (merge into DEPLOYMENT)
- `AUTOMATED_IAM_PERMISSIONS.md` (merge into DEPLOYMENT)
- `SECURITY_CHECKLIST.md` (merge into SECURITY)
- `CLEANUP.md` (merge into DEPLOYMENT)
- `RATE_LIMITING_QUICKSTART.md` (merge into README or FAQ)

---

### 7. **Streamlit Documentation**

**Files in `streamlit_app/`:**
- `README.md` - Main documentation
- `DEPLOYMENT_OPTIONS.md` - Deployment options
- `TESTING_GUIDE.md` - Testing guide
- `TROUBLESHOOTING.md` - Troubleshooting
- `USER_GUIDE.md` - User guide
- `SECURITY_CHECKLIST.md` - Security checklist

**Issue:** 6 documentation files with overlapping content

**Recommendation:** ✅ **Consolidate into 2-3 files**

**Suggested Structure:**
1. **README.md** - Overview, deployment, usage (merge DEPLOYMENT_OPTIONS, USER_GUIDE)
2. **TESTING_GUIDE.md** - Keep as-is
3. **TROUBLESHOOTING.md** - Keep as-is (merge SECURITY_CHECKLIST)

**Delete:**
- `DEPLOYMENT_OPTIONS.md` (merge into README)
- `USER_GUIDE.md` (merge into README)
- `SECURITY_CHECKLIST.md` (merge into TROUBLESHOOTING or README)

---

### 8. **Root-Level Documentation**

**Files in `docs/`:**
- `AGENT_USAGE.md` - Duplicate of agentcore/AGENT_USAGE_GUIDE.md
- `EMERGENCY_STOP_GUIDE.md` - Will be obsolete after task 10.1
- `KILL_SWITCH_GUIDE.md` - Related to monitoring stack (being removed)
- `KILL_SWITCH_FAQ.md` - Related to monitoring stack (being removed)
- `KILL_SWITCH_TESTING.md` - Related to monitoring stack (being removed)
- `MONITORING_SCOPE.md` - Related to monitoring stack (being removed)
- `STREAMLIT_APP_GUIDE.md` - Duplicate of streamlit_app/README.md

**Recommendation:** ✅ **Delete obsolete and duplicate files**

**Delete:**
- `docs/AGENT_USAGE.md` (duplicate)
- `docs/EMERGENCY_STOP_GUIDE.md` (obsolete after task 10.1)
- `docs/KILL_SWITCH_GUIDE.md` (obsolete after task 10.1)
- `docs/KILL_SWITCH_FAQ.md` (obsolete after task 10.1)
- `docs/KILL_SWITCH_TESTING.md` (obsolete after task 10.1)
- `docs/MONITORING_SCOPE.md` (obsolete after task 10.1)
- `docs/STREAMLIT_APP_GUIDE.md` (duplicate)

**Keep:**
- `docs/CDK_OPERATIONS_GUIDE.md` - Useful reference
- `docs/CLEANUP_GUIDE.md` - Will be updated for task 10.4
- `docs/README.md` - Index of documentation

---

## 🔵 TEST FILES - Review

### 9. **Duplicate Test Files**

**Files:**
- `tests/test_cognito_auth.py` - Integration test (requires AWS)
- `tests/test_cognito_auth_unit.py` - Unit test (mocked)

**Status:** Both serve different purposes

**Recommendation:** ✅ **KEEP BOTH**

**Reason:**
- Unit tests for CI/CD (fast, no AWS needed)
- Integration tests for manual validation (requires AWS)

---

### 10. **Script Test Files**

**Files in `scripts/`:**
- `test_emergency_stop.py` - Will be obsolete after task 10.1
- `test_kill_switch.py` - Will be obsolete after task 10.1
- `quick_test_kill_switch.sh` - Will be obsolete after task 10.1

**Recommendation:** ✅ **DELETE after task 10.1**

**Reason:**
- Emergency stop and kill switch being removed
- No longer needed

---

## 📋 Summary of Actions

### Immediate Deletions (Task 10.1)

```bash
# Delete exact duplicates
rm lambda_functions/config.py
rm lambda_functions/models.py
rm lambda_functions/data_utils.py

# Delete obsolete files (after task 10.1 implementation)
rm streamlit_app/wait_and_redeploy.py
rm scripts/cleanup_monitoring_stack.sh
rm scripts/test_emergency_stop.py
rm scripts/test_kill_switch.py
rm scripts/quick_test_kill_switch.sh

# Delete obsolete documentation
rm docs/AGENT_USAGE.md
rm docs/EMERGENCY_STOP_GUIDE.md
rm docs/KILL_SWITCH_GUIDE.md
rm docs/KILL_SWITCH_FAQ.md
rm docs/KILL_SWITCH_TESTING.md
rm docs/MONITORING_SCOPE.md
rm docs/STREAMLIT_APP_GUIDE.md
```

### Update Imports

**Files to update:**
- `lambda_functions/pdf_processor_handler.py`
- `lambda_functions/pdf_processor.py`
- `lambda_functions/kill_switch_handler.py`

**Change:**
```python
# Before
from config import Config
from models import GameDataRecord
from data_utils import DataManager

# After
from src.config import Config
from src.models import GameDataRecord
from src.data_utils import DataManager
```

### Documentation Consolidation (Task 10.5)

**AgentCore:**
- Consolidate 12 files → 4 files
- Estimated time: 2-3 hours

**Streamlit:**
- Consolidate 6 files → 3 files
- Estimated time: 1-2 hours

---

## Expected Benefits

After cleanup:

✅ **Reduced file count:** ~25 fewer files
✅ **Single source of truth:** No duplicate code
✅ **Easier maintenance:** Update once, not multiple times
✅ **Clearer structure:** Less confusion about which file to use
✅ **Faster onboarding:** Less documentation to read
✅ **Smaller repository:** Easier to navigate

---

## Implementation Order

1. **Phase 1: Delete exact duplicates** (5 minutes)
   - config.py, models.py, data_utils.py from lambda_functions/

2. **Phase 2: Update imports** (10 minutes)
   - Update lambda function imports

3. **Phase 3: Delete obsolete files** (5 minutes)
   - After task 10.1 removes monitoring stack

4. **Phase 4: Consolidate documentation** (3-5 hours)
   - Part of task 10.5

5. **Phase 5: Test everything** (30 minutes)
   - Run tests to ensure imports work
   - Verify Lambda functions still work

---

## Validation

After cleanup, verify:

```bash
# Check for remaining duplicates
find . -name "config.py" -not -path "./.venv/*" -not -path "./.git/*"
find . -name "models.py" -not -path "./.venv/*" -not -path "./.git/*"
find . -name "data_utils.py" -not -path "./.venv/*" -not -path "./.git/*"

# Run tests
uv run pytest tests/ -v

# Check Lambda imports
uv run python -c "from lambda_functions.pdf_processor_handler import handler; print('✅ Imports work')"
```
