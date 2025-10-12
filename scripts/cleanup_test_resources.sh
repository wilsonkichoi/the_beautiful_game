#!/bin/bash
# Cleanup script for test resources in soccer analytics project

set -e

# Configuration
DEFAULT_DAYS_OLD=7
PROJECT_NAME="soccer-analytics"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Function to show usage
usage() {
    echo "Usage: $0 [OPTIONS]"
    echo "Options:"
    echo "  -d, --days DAYS     Delete test resources older than DAYS (default: $DEFAULT_DAYS_OLD)"
    echo "  -p, --profile NAME  AWS profile to use"
    echo "  -n, --dry-run       Show what would be deleted without actually deleting"
    echo "  -f, --force         Skip confirmation prompts"
    echo "  -h, --help          Show this help message"
    exit 1
}

# Parse command line arguments
DAYS_OLD=$DEFAULT_DAYS_OLD
AWS_PROFILE=""
DRY_RUN=false
FORCE=false

while [[ $# -gt 0 ]]; do
    case $1 in
        -d|--days)
            DAYS_OLD="$2"
            shift 2
            ;;
        -p|--profile)
            AWS_PROFILE="$2"
            shift 2
            ;;
        -n|--dry-run)
            DRY_RUN=true
            shift
            ;;
        -f|--force)
            FORCE=true
            shift
            ;;
        -h|--help)
            usage
            ;;
        *)
            print_error "Unknown option: $1"
            usage
            ;;
    esac
done

# Set AWS profile if provided
if [[ -n "$AWS_PROFILE" ]]; then
    export AWS_PROFILE
    print_status "Using AWS profile: $AWS_PROFILE"
fi

# Check if AWS CLI is available
if ! command -v aws &> /dev/null; then
    print_error "AWS CLI is not installed or not in PATH"
    exit 1
fi

# Check AWS credentials
if ! aws sts get-caller-identity &> /dev/null; then
    print_error "AWS credentials not configured or invalid"
    exit 1
fi

ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
print_status "Working with AWS account: $ACCOUNT_ID"

# Function to get old CloudFormation stacks
get_old_stacks() {
    local cutoff_date=$(date -d "$DAYS_OLD days ago" +%Y-%m-%d)
    
    aws cloudformation list-stacks \
        --stack-status-filter CREATE_COMPLETE UPDATE_COMPLETE \
        --query "StackSummaries[?contains(StackName, '$PROJECT_NAME') && contains(StackName, 'test') && !contains(StackName, 'monitoring') && CreationTime < '$cutoff_date'].StackName" \
        --output text
}

# Function to get old S3 buckets
get_old_s3_buckets() {
    local cutoff_date=$(date -d "$DAYS_OLD days ago" +%Y-%m-%d)
    
    aws s3api list-buckets \
        --query "Buckets[?contains(Name, '$PROJECT_NAME') && contains(Name, 'test') && !contains(Name, 'monitoring') && CreationDate < '$cutoff_date'].Name" \
        --output text
}

# Function to delete CloudFormation stack
delete_stack() {
    local stack_name=$1
    
    if [[ "$DRY_RUN" == "true" ]]; then
        print_warning "DRY RUN: Would delete stack: $stack_name"
        return
    fi
    
    print_status "Deleting CloudFormation stack: $stack_name"
    aws cloudformation delete-stack --stack-name "$stack_name"
    
    print_status "Waiting for stack deletion to complete..."
    aws cloudformation wait stack-delete-complete --stack-name "$stack_name" || {
        print_error "Failed to delete stack: $stack_name"
        return 1
    }
    
    print_status "Successfully deleted stack: $stack_name"
}

# Function to delete S3 bucket
delete_s3_bucket() {
    local bucket_name=$1
    
    if [[ "$DRY_RUN" == "true" ]]; then
        print_warning "DRY RUN: Would delete S3 bucket: $bucket_name"
        return
    fi
    
    print_status "Emptying S3 bucket: $bucket_name"
    aws s3 rm "s3://$bucket_name" --recursive || {
        print_warning "Could not empty bucket $bucket_name (might already be empty)"
    }
    
    print_status "Deleting S3 bucket: $bucket_name"
    aws s3api delete-bucket --bucket "$bucket_name" || {
        print_error "Failed to delete bucket: $bucket_name"
        return 1
    }
    
    print_status "Successfully deleted bucket: $bucket_name"
}

# Main cleanup function
cleanup_resources() {
    print_status "Looking for test resources older than $DAYS_OLD days..."
    
    # Get old stacks
    OLD_STACKS=$(get_old_stacks)
    
    # Get old S3 buckets
    OLD_BUCKETS=$(get_old_s3_buckets)
    
    # Count resources
    STACK_COUNT=$(echo "$OLD_STACKS" | wc -w)
    BUCKET_COUNT=$(echo "$OLD_BUCKETS" | wc -w)
    
    if [[ $STACK_COUNT -eq 0 && $BUCKET_COUNT -eq 0 ]]; then
        print_status "No old test resources found to cleanup"
        return
    fi
    
    print_status "Found resources to cleanup:"
    if [[ $STACK_COUNT -gt 0 ]]; then
        print_status "  CloudFormation stacks: $STACK_COUNT"
        for stack in $OLD_STACKS; do
            echo "    - $stack"
        done
    fi
    
    if [[ $BUCKET_COUNT -gt 0 ]]; then
        print_status "  S3 buckets: $BUCKET_COUNT"
        for bucket in $OLD_BUCKETS; do
            echo "    - $bucket"
        done
    fi
    
    # Confirmation prompt
    if [[ "$FORCE" != "true" && "$DRY_RUN" != "true" ]]; then
        echo
        read -p "Are you sure you want to delete these resources? (y/N): " -n 1 -r
        echo
        if [[ ! $REPLY =~ ^[Yy]$ ]]; then
            print_status "Cleanup cancelled"
            return
        fi
    fi
    
    # Delete CloudFormation stacks
    if [[ $STACK_COUNT -gt 0 ]]; then
        print_status "Deleting CloudFormation stacks..."
        for stack in $OLD_STACKS; do
            delete_stack "$stack"
        done
    fi
    
    # Delete S3 buckets
    if [[ $BUCKET_COUNT -gt 0 ]]; then
        print_status "Deleting S3 buckets..."
        for bucket in $OLD_BUCKETS; do
            delete_s3_bucket "$bucket"
        done
    fi
    
    if [[ "$DRY_RUN" != "true" ]]; then
        print_status "Cleanup completed successfully!"
    else
        print_status "Dry run completed. Use without --dry-run to actually delete resources."
    fi
}

# Run the cleanup
cleanup_resources