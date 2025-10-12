---
title: File Consistency Practices
inclusion: always
---

# File Consistency Practices

## Requirements Change Protocol

When making changes to requirements, design, or specifications, ALWAYS follow this systematic process to ensure all related files are updated consistently.

### Step 1: Impact Assessment
Before making any changes, identify all files that might be affected:

```bash
# Scan project structure
listDirectory with depth=2

# Search for configuration files
fileSearch for: .gitignore, pyproject.toml, package.json, requirements.txt, .env.example
fileSearch for: README, setup, config, docker, cdk
```

### Step 2: File Categories to Always Check

**Configuration Files:**
- `.gitignore` - for new files to exclude
- `pyproject.toml` / `package.json` - for dependencies and scripts
- `.env.example` - for environment variable templates
- `requirements.txt` - for Python dependencies
- `Dockerfile` - for containerization changes
- CDK files - for infrastructure changes

**Documentation Files:**
- `README.md` - for setup and usage instructions
- Setup guides and installation docs
- API documentation
- Architecture diagrams

**Example/Template Files:**
- Configuration templates
- Sample code files
- Example environment files
- Test data samples

### Step 3: Systematic Update Process

1. **Read existing files** to understand current state
2. **Update configuration files** to match new requirements
3. **Update documentation** to reflect changes
4. **Create or update examples** as needed
5. **Validate consistency** across all files

### Step 4: Common Patterns

**When adding credential management:**
- Update `.gitignore` for credential files
- Update `pyproject.toml` for new dependencies
- Update `.env.example` for new environment variables
- Update `README.md` for setup instructions

**When adding new services:**
- Update infrastructure code (CDK, Docker)
- Update configuration files
- Update documentation
- Update example files

**When changing deployment approach:**
- Update all infrastructure files
- Update setup documentation
- Update example configurations
- Update troubleshooting guides

### Step 5: Validation Checklist

After making changes, verify:
- [ ] All configuration files are consistent
- [ ] Documentation reflects the changes
- [ ] Example files work with new requirements
- [ ] No sensitive data is committed
- [ ] All related files are updated

## Implementation Notes

- This process should be followed for ANY requirements, design, or specification changes
- Use file discovery tools BEFORE making changes to identify impact
- Always update related files in the same session
- Document the reasoning for file changes
- Test that examples and configurations work together

## File Discovery Commands

```bash
# Project structure overview
listDirectory(".", depth=2)

# Find configuration files
fileSearch("config")
fileSearch("requirements")
fileSearch("package")
fileSearch("docker")
fileSearch("cdk")

# Find documentation
fileSearch("README")
fileSearch("setup")
fileSearch("guide")

# Find example files
fileSearch("example")
fileSearch("sample")
fileSearch("template")
```