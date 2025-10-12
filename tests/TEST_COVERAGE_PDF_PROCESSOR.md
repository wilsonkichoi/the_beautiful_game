# PDF Processor Test Coverage

## Overview
Comprehensive unit tests for the PDFProcessor class with mocked AWS services (Bedrock and S3).

## Test Execution
```bash
uv run pytest tests/test_pdf_processor.py -v
```

## Test Coverage Summary

### Initialization Tests
- ✅ **test_init_creates_clients**: Verifies AWS clients (Bedrock, S3) are properly initialized

### Core Functionality Tests
- ✅ **test_extract_game_info_success**: Tests successful PDF extraction with valid data
- ✅ **test_extract_games_from_pdf_path_success**: Tests extraction from file path
- ✅ **test_process_s3_pdf_success**: Tests S3-triggered PDF processing

### Error Handling Tests
- ✅ **test_extract_game_info_empty_buffer**: Tests handling of empty PDF buffer
- ✅ **test_extract_game_info_invalid_json**: Tests handling of invalid JSON from LLM
- ✅ **test_extract_games_from_pdf_path_file_not_found**: Tests file not found error
- ✅ **test_extract_games_handles_bedrock_client_error**: Tests Bedrock API errors (throttling, etc.)
- ✅ **test_process_s3_pdf_handles_s3_error**: Tests S3 client errors (NoSuchKey, etc.)
- ✅ **test_extract_games_handles_non_list_response**: Tests when LLM returns non-list JSON

### Data Validation Tests
- ✅ **test_extract_games_validates_data_structure**: Tests validation of extracted data structure
- ✅ **test_extract_games_verifies_required_fields**: Tests all required fields are present
- ✅ **test_extract_games_handles_empty_result_for_unplayed_games**: Tests empty result for unplayed games

### Edge Case Tests
- ✅ **test_extract_games_handles_markdown_json**: Tests handling of JSON wrapped in markdown code blocks

## Requirements Coverage

### Requirement 2.5: Extract data into specified Python structure
- ✅ Tests verify extracted data matches expected dictionary structure
- ✅ Tests verify all required fields (date, time, home_team, away_team, result, location)
- ✅ Tests verify data types (all strings)
- ✅ Tests verify empty string for unplayed games

### Requirement 2.10: Error handling and validation
- ✅ Tests cover Bedrock API errors (ClientError)
- ✅ Tests cover S3 errors (NoSuchKey)
- ✅ Tests cover invalid JSON responses
- ✅ Tests cover data validation failures
- ✅ Tests cover empty buffer errors
- ✅ Tests cover file not found errors

## Test Statistics
- **Total Tests**: 14
- **Pass Rate**: 100%
- **Execution Time**: ~0.6 seconds
- **Coverage**: All major code paths and error scenarios

## Mock Strategy
All tests use mocked AWS services to avoid:
- Real AWS API calls
- AWS credentials requirements
- Network dependencies
- Cost implications

For integration testing with real AWS services, use:
```bash
# Requires AWS SSO authentication
aws sso login --profile <your-profile>
uv run python scripts/test_pdf_processor.py data/samples/sample-schedule.pdf
```

## Test Data
Tests use sample game data representing:
- Played games (with scores)
- Unplayed games (empty result)
- Complete team names and locations
- PDT timezone format

## Continuous Integration
These tests are suitable for CI/CD pipelines as they:
- Run quickly (~0.6s)
- Require no AWS credentials
- Have no external dependencies
- Produce consistent results
