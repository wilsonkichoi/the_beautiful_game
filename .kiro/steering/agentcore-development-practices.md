---
title: AgentCore Development Practices
inclusion: always
---

# AgentCore Development Practices

## Reference Implementation Guidelines

### Primary Reference Source
- **Official Examples**: Always reference and utilize patterns from https://github.com/awslabs/amazon-bedrock-agentcore-samples
- **Best Practices**: Follow AWS AgentCore official documentation and sample implementations
- **Code Patterns**: Use established patterns from the official samples rather than creating custom implementations
- **File References**: Include `#[[file:path/to/relevant/sample]]` when referencing specific examples

### Implementation Approach
- **Start Small**: Begin with minimal viable implementations based on official samples
- **Incremental Development**: Build functionality step by step, validating each component
- **Sample-First**: Always check if there's an existing sample that addresses the use case
- **Documentation**: Reference the specific sample or documentation that inspired each implementation

## Code Review and Approval Process

### Before Implementation
- **Always Ask First**: Before writing any significant code (>50 lines), present the approach and get approval
- **Show Examples**: Reference specific samples from the AgentCore repository that will be used
- **Explain Architecture**: Describe how the implementation will work at a high level
- **Get Confirmation**: Wait for explicit approval before proceeding with implementation

### Implementation Guidelines
- **Small Chunks**: Implement in small, reviewable chunks (typically <100 lines per iteration)
- **Frequent Check-ins**: After each significant component, pause and ask for feedback
- **Clear Explanations**: Explain what each piece of code does and why it's needed
- **Reference Samples**: Always mention which AgentCore sample inspired the implementation

### Code Quality Standards
- **Minimal Complexity**: Keep implementations simple and focused
- **Clear Structure**: Use clear file organization and naming conventions
- **Proper Error Handling**: Include appropriate error handling based on sample patterns
- **Documentation**: Include comments explaining complex logic or AgentCore-specific patterns

## AgentCore-Specific Practices

### Agent Development
- **Use Official Patterns**: Follow agent creation patterns from official samples
- **Strands Integration**: Use Strands framework as specified in requirements, but validate against AgentCore samples
- **Runtime Configuration**: Follow AgentCore runtime configuration best practices
- **Testing Strategy**: Use testing approaches demonstrated in official samples

### AWS Integration
- **Service Patterns**: Use AWS service integration patterns from AgentCore samples
- **IAM Policies**: Follow IAM policy examples from official documentation
- **Deployment**: Use deployment patterns demonstrated in sample repositories
- **Monitoring**: Implement monitoring based on AgentCore sample practices

## Communication Protocol

### Before Major Implementation
1. **Present Plan**: "I'm planning to implement [feature] based on [specific AgentCore sample]"
2. **Show Reference**: Link to or describe the relevant sample code
3. **Explain Adaptation**: Describe how the sample will be adapted for this use case
4. **Wait for Approval**: Get explicit "go ahead" before implementing

### During Implementation
1. **Regular Updates**: Provide updates every 50-100 lines of code
2. **Ask Questions**: When unsure about AgentCore patterns, ask for clarification
3. **Show Progress**: Demonstrate working components as they're completed
4. **Request Feedback**: Actively seek feedback on implementation approach

### Code Review Process
1. **Small PRs**: Keep code changes small and focused
2. **Clear Descriptions**: Explain what was implemented and why
3. **Reference Samples**: Always mention which AgentCore samples were used
4. **Test Results**: Show that the implementation works as expected

## Example Workflow

```
Developer: "I need to implement PDF processing for the soccer schedule. I found this AgentCore sample: 
https://github.com/awslabs/amazon-bedrock-agentcore-samples/tree/main/document-processing

I plan to adapt their document processing pattern to:
1. Accept PDF uploads via S3
2. Use Lambda for processing trigger
3. Extract text using their vision model approach
4. Store results in DynamoDB

Should I proceed with this approach?"

User: [Provides feedback/approval]

Developer: [Implements small chunk, shows progress, gets feedback, continues]
```

## Key Principles

1. **Reference First**: Always check AgentCore samples before implementing
2. **Ask Before Coding**: Never implement significant logic without approval
3. **Small Iterations**: Keep implementations small and reviewable
4. **Clear Communication**: Explain approach and reference sources
5. **User-Centric**: Prioritize user review and feedback over speed of implementation