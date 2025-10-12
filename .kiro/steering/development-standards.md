---
title: Development Standards
inclusion: always
---

# Development Standards

## Dependency Management
- Use latest stable versions of all libraries and dependencies
- Leverage Context7 MCP server to verify compatibility before adding dependencies
- Justify each new dependency with clear business or technical value
- Prefer well-maintained libraries with active communities
- Document version constraints in project files
- Remove unused dependencies regularly
- Use lock files to ensure consistent installations across environments

## Code Quality Standards
- Never create duplicate files with suffixes like `_fixed`, `_clean`, `_backup`, etc.
- Work iteratively on existing files (hooks handle commits automatically)
- Include relevant documentation links in code comments
- Follow language-specific conventions (TypeScript for CDK, Python for Lambda)
- Use meaningful variable and function names
- Keep functions small and focused on single responsibilities
- Implement proper error handling and logging

## Python Tooling Standards
- **ALWAYS use `uv`** for all Python commands and package management
- **Use `ruff` for linting** - NOT flake8, pylint, or other legacy linters
- **Use `black` for formatting** - consistent with project configuration
- **Check `pyproject.toml`** first to see what tools are configured before running any linting/formatting
- **Standard workflow for Python files:**
  1. `uv run ruff check <file>` - for linting
  2. `uv run ruff check --fix <file>` - to auto-fix issues
  3. `uv run black <file>` - for formatting
  4. `uv run mypy <file>` - for type checking (optional)
- **Never assume tooling** - always check project configuration first

## File Management
- Maintain clean directory structures
- Use consistent naming conventions across the project
- Avoid temporary or backup files in version control
- Organize code logically by feature or domain
- Keep configuration files at appropriate levels (project vs user)

## Test File Organization
- **All test files belong in the `tests/` directory** - never in project root
- Use descriptive test file names matching the module being tested (e.g., `test_data_utils.py` for `src/data_utils.py`)
- Manual test scripts should include clear setup and cleanup instructions
- For AWS resources, prefer AWS SSO authentication over direct access keys
- Include detailed prerequisite instructions in test file docstrings
- **Always use us-east-1 region** for consistency across all AWS resources and documentation

## File Consistency Protocol
- ALWAYS update all related files when making requirements changes
- Use systematic file discovery before making changes (listDirectory, fileSearch)
- Update configuration files (.gitignore, pyproject.toml, .env.example) immediately
- Update documentation (README.md, setup guides) to reflect changes
- Create or update example files and templates as needed
- Follow the File Consistency Practices steering rule for detailed process

## Documentation Approach
- Maintain single comprehensive README covering all aspects including deployment
- Reference official sources through MCP servers when available
- Update documentation when upgrading dependencies
- Keep documentation close to relevant code
- Use inline comments for complex business logic
- Document API endpoints and data structures
- Include setup and deployment instructions

## Version Control Integration
- Commit frequently with meaningful messages
- Use feature branches for development
- Keep main branch deployable at all times
- Tag releases appropriately
- Use .gitignore to exclude generated files and secrets

## Quality Assurance
- Write tests for new functionality
- Run tests before committing changes
- Use linting and formatting tools consistently
- Perform code reviews for all changes
- Monitor code coverage and maintain high standards