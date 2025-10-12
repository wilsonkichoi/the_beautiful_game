#!/bin/bash
# Security and Data Leak Scanner for Soccer Analytics
# Scans repository for sensitive information before commits

echo "============================================================"
echo "🔒 Security & Data Leak Scanner"
echo "============================================================"
echo ""

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

ISSUES_FOUND=0

# ============================================================
# 1. Scan for AWS Account IDs
# ============================================================
echo -e "${YELLOW}1. Scanning for AWS Account IDs...${NC}"

ACCOUNT_IDS=$(grep -r -E "[0-9]{12}" --include="*.md" --include="*.py" --include="*.sh" --include="*.json" --include="*.yaml" \
    --exclude-dir=".git" --exclude-dir=".venv" --exclude-dir="node_modules" --exclude-dir="cdk.out" \
    --exclude="security_scan.sh" --exclude="PUBLIC_REPO_SECURITY.md" . 2>/dev/null | \
    grep -v "XXXXXXXX" | grep -v "123456789012" | grep -v "example" | grep -v "placeholder")

if [ ! -z "$ACCOUNT_IDS" ]; then
    echo -e "${RED}✗ Found potential AWS Account IDs:${NC}"
    echo "$ACCOUNT_IDS"
    ISSUES_FOUND=$((ISSUES_FOUND + 1))
else
    echo -e "${GREEN}✓ No hardcoded AWS Account IDs found${NC}"
fi

# ============================================================
# 2. Scan for AWS Access Keys
# ============================================================
echo -e "\n${YELLOW}2. Scanning for AWS Access Keys...${NC}"

ACCESS_KEYS=$(grep -r -E "AKIA[0-9A-Z]{16}" --include="*.md" --include="*.py" --include="*.sh" --include="*.json" --include="*.yaml" \
    --exclude-dir=".git" --exclude-dir=".venv" --exclude-dir="node_modules" --exclude-dir="cdk.out" . 2>/dev/null)

if [ ! -z "$ACCESS_KEYS" ]; then
    echo -e "${RED}✗ Found potential AWS Access Keys:${NC}"
    echo "$ACCESS_KEYS"
    ISSUES_FOUND=$((ISSUES_FOUND + 1))
else
    echo -e "${GREEN}✓ No AWS Access Keys found${NC}"
fi

# ============================================================
# 3. Scan for AWS Secret Keys
# ============================================================
echo -e "\n${YELLOW}3. Scanning for AWS Secret Keys...${NC}"

SECRET_KEYS=$(grep -r -E "[A-Za-z0-9/+=]{40}" --include="*.md" --include="*.py" --include="*.sh" --include="*.json" --include="*.yaml" \
    --exclude-dir=".git" --exclude-dir=".venv" --exclude-dir="node_modules" --exclude-dir="cdk.out" \
    --exclude="security_scan.sh" . 2>/dev/null | \
    grep -i "secret" | grep -v "example" | grep -v "placeholder")

if [ ! -z "$SECRET_KEYS" ]; then
    echo -e "${RED}✗ Found potential AWS Secret Keys:${NC}"
    echo "$SECRET_KEYS"
    ISSUES_FOUND=$((ISSUES_FOUND + 1))
else
    echo -e "${GREEN}✓ No AWS Secret Keys found${NC}"
fi

# ============================================================
# 4. Scan for Email Addresses
# ============================================================
echo -e "\n${YELLOW}4. Scanning for Email Addresses...${NC}"

EMAILS=$(grep -r -E "[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}" --include="*.md" --include="*.py" --include="*.sh" \
    --exclude-dir=".git" --exclude-dir=".venv" --exclude-dir="node_modules" --exclude-dir="cdk.out" \
    --exclude="security_scan.sh" --exclude="PUBLIC_REPO_SECURITY.md" . 2>/dev/null | \
    grep -v "test@example.com" | grep -v "user@example.com" | grep -v "example@" | grep -v "placeholder@")

if [ ! -z "$EMAILS" ]; then
    echo -e "${YELLOW}⚠ Found email addresses (verify these are generic):${NC}"
    echo "$EMAILS"
    echo -e "${YELLOW}   Review these manually - they may be acceptable if generic${NC}"
else
    echo -e "${GREEN}✓ No personal email addresses found${NC}"
fi

# ============================================================
# 5. Scan for IP Addresses
# ============================================================
echo -e "\n${YELLOW}5. Scanning for IP Addresses...${NC}"

IPS=$(grep -r -E "\b([0-9]{1,3}\.){3}[0-9]{1,3}\b" --include="*.md" --include="*.py" --include="*.sh" \
    --exclude-dir=".git" --exclude-dir=".venv" --exclude-dir="node_modules" --exclude-dir="cdk.out" \
    --exclude="security_scan.sh" . 2>/dev/null | \
    grep -v "0.0.0.0" | grep -v "127.0.0.1" | grep -v "localhost")

if [ ! -z "$IPS" ]; then
    echo -e "${YELLOW}⚠ Found IP addresses (verify these are generic):${NC}"
    echo "$IPS"
    echo -e "${YELLOW}   Review these manually - they may be acceptable if generic${NC}"
else
    echo -e "${GREEN}✓ No hardcoded IP addresses found${NC}"
fi

# ============================================================
# 6. Scan for ARNs with Account IDs
# ============================================================
echo -e "\n${YELLOW}6. Scanning for AWS ARNs with Account IDs...${NC}"

ARNS=$(grep -r -E "arn:aws:[a-z-]+:[a-z0-9-]*:[0-9]{12}:" --include="*.md" --include="*.py" --include="*.sh" --include="*.json" \
    --exclude-dir=".git" --exclude-dir=".venv" --exclude-dir="node_modules" --exclude-dir="cdk.out" \
    --exclude="security_scan.sh" --exclude="PUBLIC_REPO_SECURITY.md" --exclude-dir="docs/archive" . 2>/dev/null)

if [ ! -z "$ARNS" ]; then
    echo -e "${RED}✗ Found ARNs with Account IDs:${NC}"
    echo "$ARNS"
    ISSUES_FOUND=$((ISSUES_FOUND + 1))
else
    echo -e "${GREEN}✓ No ARNs with Account IDs found${NC}"
fi

# ============================================================
# 7. Check .gitignore Coverage
# ============================================================
echo -e "\n${YELLOW}7. Checking .gitignore coverage...${NC}"

REQUIRED_IGNORES=(
    "cdk-outputs.json"
    "agent_details.json"
    "runtime_config.json"
    ".env"
    "*.pem"
    "*.key"
)

MISSING_IGNORES=()
for PATTERN in "${REQUIRED_IGNORES[@]}"; do
    if ! grep -q "$PATTERN" .gitignore 2>/dev/null; then
        MISSING_IGNORES+=("$PATTERN")
    fi
done

if [ ${#MISSING_IGNORES[@]} -gt 0 ]; then
    echo -e "${YELLOW}⚠ Missing .gitignore patterns:${NC}"
    for PATTERN in "${MISSING_IGNORES[@]}"; do
        echo "   - $PATTERN"
    done
else
    echo -e "${GREEN}✓ All sensitive patterns in .gitignore${NC}"
fi

# ============================================================
# 8. Check for Committed Sensitive Files
# ============================================================
echo -e "\n${YELLOW}8. Checking for committed sensitive files...${NC}"

SENSITIVE_FILES=(
    "cdk-outputs.json"
    "agent_details.json"
    "runtime_config.json"
    ".env"
)

FOUND_SENSITIVE=()
for FILE in "${SENSITIVE_FILES[@]}"; do
    if git ls-files --error-unmatch "$FILE" 2>/dev/null; then
        FOUND_SENSITIVE+=("$FILE")
    fi
done

if [ ${#FOUND_SENSITIVE[@]} -gt 0 ]; then
    echo -e "${RED}✗ Found committed sensitive files:${NC}"
    for FILE in "${FOUND_SENSITIVE[@]}"; do
        echo "   - $FILE"
    done
    ISSUES_FOUND=$((ISSUES_FOUND + 1))
else
    echo -e "${GREEN}✓ No sensitive files committed${NC}"
fi

# ============================================================
# Summary
# ============================================================
echo ""
echo "============================================================"
if [ $ISSUES_FOUND -eq 0 ]; then
    echo -e "${GREEN}✅ Security Scan Complete - No Critical Issues Found!${NC}"
    echo "============================================================"
    echo ""
    echo "Repository is safe to commit/push to public GitHub."
    exit 0
else
    echo -e "${RED}❌ Security Scan Complete - $ISSUES_FOUND Critical Issue(s) Found!${NC}"
    echo "============================================================"
    echo ""
    echo "⚠️  DO NOT commit/push until issues are resolved!"
    echo ""
    echo "Fix the issues above before committing to version control."
    exit 1
fi
