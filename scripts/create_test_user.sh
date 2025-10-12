#!/bin/bash
#
# Create Test User in Cognito User Pool
#
# This script creates a test user in the Cognito User Pool for testing authentication.
#
# Prerequisites:
# 1. AWS SSO authentication: aws sso login --profile <your-profile>
# 2. Deployed CDK stack with Cognito User Pool
#
# Usage:
#   ./scripts/create_test_user.sh <USER_POOL_ID> <USERNAME> <PASSWORD> [EMAIL]
#
# Example:
#   ./scripts/create_test_user.sh us-east-1_ABC123 testuser TestPass123! test@example.com
#

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to print colored output
print_info() {
    echo -e "${GREEN}ℹ️  $1${NC}"
}

print_error() {
    echo -e "${RED}❌ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠️  $1${NC}"
}

print_success() {
    echo -e "${GREEN}✅ $1${NC}"
}

# Check arguments
if [ $# -lt 3 ]; then
    print_error "Usage: $0 <USER_POOL_ID> <USERNAME> <PASSWORD> [EMAIL]"
    echo ""
    echo "Example:"
    echo "  $0 us-east-1_ABC123 testuser TestPass123! test@example.com"
    echo ""
    echo "Get USER_POOL_ID from CDK outputs:"
    echo "  cd infrastructure && cdk deploy --outputs-file outputs.json"
    echo "  cat outputs.json | grep UserPoolId"
    exit 1
fi

USER_POOL_ID=$1
USERNAME=$2
PASSWORD=$3
EMAIL=${4:-"${USERNAME}@example.com"}

print_info "Creating test user in Cognito User Pool"
print_info "User Pool ID: $USER_POOL_ID"
print_info "Username: $USERNAME"
print_info "Email: $EMAIL"

# Check if user already exists
print_info "Checking if user already exists..."
if aws cognito-idp admin-get-user \
    --user-pool-id "$USER_POOL_ID" \
    --username "$USERNAME" \
    2>/dev/null; then
    print_warning "User '$USERNAME' already exists!"
    read -p "Do you want to reset the password? (y/n) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        print_info "Resetting password for existing user..."
        aws cognito-idp admin-set-user-password \
            --user-pool-id "$USER_POOL_ID" \
            --username "$USERNAME" \
            --password "$PASSWORD" \
            --permanent
        print_success "Password reset successfully!"
    fi
    exit 0
fi

# Create user
print_info "Creating user..."
aws cognito-idp admin-create-user \
    --user-pool-id "$USER_POOL_ID" \
    --username "$USERNAME" \
    --user-attributes Name=email,Value="$EMAIL" Name=email_verified,Value=true \
    --message-action SUPPRESS

print_success "User created successfully!"

# Set permanent password
print_info "Setting permanent password..."
aws cognito-idp admin-set-user-password \
    --user-pool-id "$USER_POOL_ID" \
    --username "$USERNAME" \
    --password "$PASSWORD" \
    --permanent

print_success "Password set successfully!"

# Verify user creation
print_info "Verifying user..."
USER_INFO=$(aws cognito-idp admin-get-user \
    --user-pool-id "$USER_POOL_ID" \
    --username "$USERNAME")

print_success "User verification complete!"
echo ""
print_info "User Details:"
echo "$USER_INFO" | grep -E "(Username|UserStatus|Enabled)" || true

echo ""
print_success "🎉 Test user created successfully!"
echo ""
print_info "You can now test authentication with:"
echo "  uv run python tests/test_cognito_auth.py \\"
echo "    --user-pool-id $USER_POOL_ID \\"
echo "    --username $USERNAME \\"
echo "    --password $PASSWORD"
