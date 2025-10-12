"""
Lambda handler for S3-triggered PDF processing.

This Lambda function is triggered by S3 upload events and processes soccer schedule PDFs
using Bedrock Claude Sonnet 4.5's native PDF reading capabilities.

Requirements:
- 1.3: Process PDF files automatically via Lambda triggers
- 2.9: Implement retry logic with exponential backoff for processing failures

Environment Variables:
- DYNAMODB_TABLE: Name of the DynamoDB table for storing game data
- AWS_REGION: AWS region (default: us-east-1)
"""

import json
import os
import time
from typing import Any, Dict, List
import traceback

# Import Lambda-specific modules from same directory
from pdf_processor import PDFProcessor

# Import shared modules from src/ (copied during CDK bundling - task 10.1)
from src.config import Config
from src.models import GameDataRecord
from src.data_utils import DataManager


class RetryConfig:
    """Configuration for retry logic with exponential backoff."""

    MAX_RETRIES = 3
    INITIAL_BACKOFF_SECONDS = 1
    MAX_BACKOFF_SECONDS = 60
    BACKOFF_MULTIPLIER = 2


def exponential_backoff(attempt: int) -> float:
    """
    Calculate exponential backoff delay.

    Args:
        attempt: Current retry attempt (0-indexed)

    Returns:
        Delay in seconds
    """
    delay = min(
        RetryConfig.INITIAL_BACKOFF_SECONDS * (RetryConfig.BACKOFF_MULTIPLIER**attempt),
        RetryConfig.MAX_BACKOFF_SECONDS,
    )
    return delay


def process_with_retry(processor: PDFProcessor, bucket: str, key: str) -> List[dict]:
    """
    Process PDF with exponential backoff retry logic.

    Args:
        processor: PDFProcessor instance
        bucket: S3 bucket name
        key: S3 object key

    Returns:
        List of extracted game dictionaries

    Raises:
        Exception: If all retries fail
    """
    last_exception = None

    for attempt in range(RetryConfig.MAX_RETRIES):
        try:
            print(f"Processing attempt {attempt + 1}/{RetryConfig.MAX_RETRIES}")
            games = processor.process_s3_pdf(bucket, key)
            print(f"✓ Successfully processed {key}: {len(games)} games extracted")
            return games

        except Exception as e:
            last_exception = e
            print(f"✗ Attempt {attempt + 1} failed: {str(e)}")

            # Don't retry on final attempt
            if attempt < RetryConfig.MAX_RETRIES - 1:
                delay = exponential_backoff(attempt)
                print(f"Retrying in {delay} seconds...")
                time.sleep(delay)
            else:
                print(f"All {RetryConfig.MAX_RETRIES} attempts failed")

    # All retries exhausted
    raise Exception(
        f"Failed after {RetryConfig.MAX_RETRIES} attempts"
    ) from last_exception


def handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Lambda handler for S3-triggered PDF processing.

    Args:
        event: S3 event notification
        context: Lambda context

    Returns:
        Response dictionary with status and details
    """
    print(f"Received event: {json.dumps(event)}")

    try:
        # Initialize processor
        config = Config()
        processor = PDFProcessor(config)

        # Process each S3 record
        results = []
        errors = []

        for record in event.get("Records", []):
            try:
                # Extract S3 information
                s3_info = record.get("s3", {})
                bucket = s3_info.get("bucket", {}).get("name")
                key = s3_info.get("object", {}).get("key")

                if not bucket or not key:
                    raise ValueError("Missing S3 bucket or key in event")

                print(f"Processing: s3://{bucket}/{key}")

                # Validate file extension
                if not key.lower().endswith(".pdf"):
                    print(f"⚠ Skipping non-PDF file: {key}")
                    continue

                # Process with retry logic
                games = process_with_retry(processor, bucket, key)

                results.append(
                    {
                        "bucket": bucket,
                        "key": key,
                        "status": "success",
                        "games_count": len(games),
                    }
                )

            except Exception as e:
                error_msg = f"Failed to process {key}: {str(e)}"
                print(f"✗ {error_msg}")
                print(f"Traceback: {traceback.format_exc()}")

                errors.append(
                    {"bucket": bucket, "key": key, "status": "error", "error": str(e)}
                )

        # Prepare response
        response = {
            "statusCode": 200 if not errors else 207,  # 207 = Multi-Status
            "body": json.dumps(
                {
                    "message": "PDF processing completed",
                    "results": results,
                    "errors": errors,
                    "total_processed": len(results),
                    "total_errors": len(errors),
                }
            ),
        }

        print(f"Response: {json.dumps(response)}")
        return response

    except Exception as e:
        error_msg = f"Lambda handler error: {str(e)}"
        print(f"✗ {error_msg}")
        print(f"Traceback: {traceback.format_exc()}")

        return {
            "statusCode": 500,
            "body": json.dumps({"message": "Internal error", "error": str(e)}),
        }
