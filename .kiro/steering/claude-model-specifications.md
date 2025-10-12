---
title: Claude Model Specifications
inclusion: always
---

# Claude Model Specifications

## CRITICAL: Correct Claude Sonnet 4.5 Model ID

**ALWAYS use this exact model ID for Claude Sonnet 4.5:**
```
us.anthropic.claude-sonnet-4-5-20250929-v1:0
```

## Common Mistakes to Avoid

❌ **WRONG**: `anthropic.claude-3-5-sonnet-20241022-v2:0` (old Claude 3.5)
❌ **WRONG**: `anthropic.claude-3-5-sonnet-20250106-v1:0` (old Claude 3.5)
❌ **WRONG**: `anthropic.claude-sonnet-4-5-20250929-v1:0` (missing us. prefix)
❌ **WRONG**: Any other Claude model ID

✅ **CORRECT**: `us.anthropic.claude-sonnet-4-5-20250929-v1:0`

## Usage in Code

When implementing Claude Sonnet 4.5 in any code:

```python
# Strands BedrockModel Configuration
from strands import Agent
from strands.models import BedrockModel

bedrock_model = BedrockModel(
    model_id="us.anthropic.claude-sonnet-4-5-20250929-v1:0",
    temperature=0.0,
    max_tokens=5000,
)

agent = Agent(model=bedrock_model)

# Direct Bedrock API calls
response = bedrock.invoke_model(
    modelId="anthropic.claude-sonnet-4-5-20250929-v1:0",
    body=json.dumps(payload)
)
```

## Configuration Files

In config.py or similar configuration files:

```python
CLAUDE_MODEL: str = "us.anthropic.claude-sonnet-4-5-20250929-v1:0"
```

## Documentation References

Always refer to this model as:
- "Claude Sonnet 4.5" in user-facing documentation
- "Bedrock Claude Sonnet 4.5" when specifying the AWS service
- Use the exact model ID `us.anthropic.claude-sonnet-4-5-20250929-v1:0` in technical specifications

## Verification Checklist

Before committing any code or documentation:
- [ ] All Claude model IDs use `us.anthropic.claude-sonnet-4-5-20250929-v1:0`
- [ ] No references to old Claude 3.5 model IDs
- [ ] Configuration files specify correct model ID
- [ ] Documentation consistently refers to "Claude Sonnet 4.5"