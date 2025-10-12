# Lambda Packaging Solution - Avoid Code Duplication

## Problem

Currently, we have duplicate files:
- `src/config.py` ← **Source of truth**
- `lambda_functions/config.py` ← **Duplicate** (copied for Lambda packaging)
- Same for `models.py`, `data_utils.py`, `pdf_processor.py`

The CDK bundling command copies everything from `lambda_functions/` directory:
```python
code=lambda_.Code.from_asset(
    "lambda_functions",
    bundling={
        "command": ["bash", "-c", "pip install -r requirements.txt -t /asset-output && cp -au . /asset-output"]
    }
)
```

## Solution Options

### ✅ **Option 1: Use Lambda Layers (Recommended for POC)**

Create a Lambda Layer with shared code from `src/` directory.

**Pros:**
- No code duplication
- Single source of truth in `src/`
- Clean separation of concerns
- Easy to update shared code

**Cons:**
- Slightly more complex CDK setup
- Layer size limits (250MB unzipped)

**Implementation:**

```python
# In infrastructure/stacks/soccer_analytics_stack.py

# Create Lambda Layer with shared code
self.shared_code_layer = lambda_.LayerVersion(
    self,
    "SharedCodeLayer",
    code=lambda_.Code.from_asset(
        "src",  # Package src/ directory as layer
        bundling={
            "image": lambda_.Runtime.PYTHON_3_12.bundling_image,
            "command": [
                "bash", "-c",
                "mkdir -p /asset-output/python && cp -r . /asset-output/python/"
            ]
        }
    ),
    compatible_runtimes=[lambda_.Runtime.PYTHON_3_12],
    description="Shared code for Lambda functions (config, models, data_utils)"
)

# Update Lambda function to use layer
self.pdf_processor = lambda_.Function(
    self,
    "PdfProcessor",
    runtime=lambda_.Runtime.PYTHON_3_12,
    handler="pdf_processor_handler.handler",
    code=lambda_.Code.from_asset(
        "lambda_functions",
        bundling={
            "image": lambda_.Runtime.PYTHON_3_12.bundling_image,
            "command": [
                "bash", "-c",
                "pip install -r requirements.txt -t /asset-output && cp *.py /asset-output"
            ]
        }
    ),
    layers=[self.shared_code_layer],  # Add layer
    # ... rest of config
)
```

**Lambda handler imports:**
```python
# lambda_functions/pdf_processor_handler.py
from pdf_processor import PDFProcessor  # From lambda_functions/
from config import Config  # From layer (src/)
from models import GameDataRecord  # From layer (src/)
from data_utils import DataManager  # From layer (src/)
```

---

### ✅ **Option 2: Copy src/ During Bundling (Simpler for POC)**

Copy `src/` directory into Lambda package during CDK bundling.

**Pros:**
- Simpler CDK configuration
- No Lambda Layers needed
- Works with existing code structure

**Cons:**
- Still copies files (but from single source)
- Slightly larger Lambda package

**Implementation:**

```python
# In infrastructure/stacks/soccer_analytics_stack.py

self.pdf_processor = lambda_.Function(
    self,
    "PdfProcessor",
    runtime=lambda_.Runtime.PYTHON_3_12,
    handler="pdf_processor_handler.handler",
    code=lambda_.Code.from_asset(
        ".",  # Start from project root
        bundling={
            "image": lambda_.Runtime.PYTHON_3_12.bundling_image,
            "command": [
                "bash", "-c",
                # Install dependencies
                "pip install -r lambda_functions/requirements.txt -t /asset-output && "
                # Copy Lambda handler
                "cp lambda_functions/*.py /asset-output/ && "
                # Copy shared src/ directory
                "cp -r src /asset-output/"
            ]
        }
    ),
    # ... rest of config
)
```

**Lambda handler imports:**
```python
# lambda_functions/pdf_processor_handler.py
from pdf_processor import PDFProcessor  # From lambda_functions/
from src.config import Config  # From src/ (copied during bundling)
from src.models import GameDataRecord  # From src/
from src.data_utils import DataManager  # From src/
```

**Cleanup:**
```bash
# Delete duplicates from lambda_functions/
rm lambda_functions/config.py
rm lambda_functions/models.py
rm lambda_functions/data_utils.py
```

---

### ❌ **Option 3: Symlinks (Not Recommended)**

Create symlinks from `lambda_functions/` to `src/`.

**Pros:**
- No file duplication in git

**Cons:**
- Symlinks don't work well with CDK bundling
- Cross-platform issues (Windows)
- Confusing for developers

**Not recommended for this project.**

---

## Recommended Approach for Task 10.1

**Use Option 2 (Copy src/ During Bundling)** because:

1. ✅ **Simpler** - No Lambda Layers complexity
2. ✅ **POC-appropriate** - Good enough for proof of concept
3. ✅ **Single source of truth** - All code in `src/`
4. ✅ **Easy to understand** - Clear bundling command
5. ✅ **Easy to test** - Works with existing test structure

## Implementation Steps

### Step 1: Update CDK Lambda Bundling

```python
# infrastructure/stacks/soccer_analytics_stack.py

self.pdf_processor = lambda_.Function(
    self,
    "PdfProcessor",
    function_name=f"{self.stack_name}-pdf-processor",
    runtime=lambda_.Runtime.PYTHON_3_12,
    handler="pdf_processor_handler.handler",
    code=lambda_.Code.from_asset(
        ".",  # Changed from "lambda_functions" to project root
        bundling={
            "image": lambda_.Runtime.PYTHON_3_12.bundling_image,
            "command": [
                "bash",
                "-c",
                # Install dependencies from lambda_functions/requirements.txt
                "pip install -r lambda_functions/requirements.txt -t /asset-output && "
                # Copy Lambda handlers (only .py files, not duplicates)
                "cp lambda_functions/pdf_processor_handler.py /asset-output/ && "
                "cp lambda_functions/pdf_processor.py /asset-output/ && "
                "cp lambda_functions/kill_switch_handler.py /asset-output/ && "
                # Copy shared src/ directory
                "cp -r src /asset-output/"
            ],
        },
    ),
    # ... rest of config
)
```

### Step 2: Update Lambda Handler Imports

```python
# lambda_functions/pdf_processor_handler.py

# Local Lambda handler modules (in same directory)
from pdf_processor import PDFProcessor

# Shared modules from src/ (copied during bundling)
from src.config import Config
from src.models import GameDataRecord
from src.data_utils import DataManager
```

### Step 3: Delete Duplicate Files

```bash
# Delete duplicates from lambda_functions/
rm lambda_functions/config.py
rm lambda_functions/models.py
rm lambda_functions/data_utils.py

# Keep only Lambda-specific files:
# - pdf_processor_handler.py (Lambda handler)
# - pdf_processor.py (PDF processing logic)
# - kill_switch_handler.py (Kill switch Lambda handler)
# - requirements.txt (Lambda dependencies)
```

### Step 4: Update .gitignore

Add to `.gitignore` to prevent accidental re-creation:
```
# Lambda function duplicates (use src/ instead)
lambda_functions/config.py
lambda_functions/models.py
lambda_functions/data_utils.py
```

### Step 5: Test

```bash
# Synthesize CDK to verify bundling works
cdk synth

# Check bundled Lambda package (in cdk.out/)
unzip -l cdk.out/asset.*/asset.zip | grep -E "(config|models|data_utils)"
# Should show: src/config.py, src/models.py, src/data_utils.py

# Deploy and test
cdk deploy
```

## File Structure After Cleanup

```
project/
├── src/                          # ✅ Single source of truth
│   ├── config.py                 # Shared configuration
│   ├── models.py                 # Shared data models
│   ├── data_utils.py             # Shared utilities
│   ├── pdf_processor.py          # PDF processing logic
│   ├── soccer_agent.py           # Agent logic
│   └── rate_limiter.py           # Rate limiting
│
├── lambda_functions/             # ✅ Lambda-specific only
│   ├── pdf_processor_handler.py  # Lambda handler
│   ├── kill_switch_handler.py    # Kill switch handler
│   └── requirements.txt          # Lambda dependencies
│
└── infrastructure/
    └── stacks/
        └── soccer_analytics_stack.py  # Updated bundling
```

## Benefits

✅ **No code duplication** - Single source in `src/`
✅ **Easy maintenance** - Update once, works everywhere
✅ **Clear structure** - Lambda handlers in `lambda_functions/`, shared code in `src/`
✅ **Simple bundling** - Copy during CDK deployment
✅ **POC-appropriate** - Good enough for proof of concept

## Future Optimization (Post-POC)

If you move to production, consider:
- Lambda Layers for better code reuse
- Separate Lambda functions into individual directories
- Use CDK PythonFunction construct (handles bundling automatically)

## Validation

After implementation:

```bash
# Verify no duplicates in git
find . -name "config.py" -not -path "./.venv/*" -not -path "./.git/*"
# Should only show: src/config.py

# Verify Lambda imports work
uv run python -c "import sys; sys.path.insert(0, 'lambda_functions'); from pdf_processor_handler import handler; print('✅ Imports work')"

# Deploy and test
cdk deploy
aws lambda invoke --function-name soccer-analytics-*-pdf-processor --payload '{}' response.json
```
