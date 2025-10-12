---
title: Python Best Practices
inclusion: fileMatch
fileMatchPattern: '*.py'
---

# Python Best Practices

## Code Style
- **REQUIRED**: Use Black for all code formatting with `uv run black .`
- **REQUIRED**: Use Ruff for linting and code standards with `uv run ruff check .`
- Follow PEP 8 style guide (enforced by Black and Ruff)
- Use meaningful variable and function names
- Use snake_case for variables and functions
- Use PascalCase for classes
- Use UPPER_SNAKE_CASE for constants
- Limit line length to 88 characters (Black default)

## Type Hints
- Use type hints for function parameters and return values
- Import types from `typing` module when needed
- Use `Optional` for nullable values
- Use `Union` for multiple possible types

## Error Handling
- Use specific exception types
- Handle exceptions at appropriate levels
- Use context managers (`with` statements) for resource management
- Log errors with appropriate detail

## Dependency Management
- **REQUIRED**: Use `uv` for ALL dependency management (not pip, poetry, or pipenv)
- **REQUIRED**: Use `uv add package-name` to add dependencies
- **REQUIRED**: Use `uv remove package-name` to remove dependencies
- **REQUIRED**: Use `uv sync` to install dependencies from lock file
- **REQUIRED**: Commit both `pyproject.toml` and `uv.lock` files to version control

## Code Organization
- Use virtual environments for dependencies (managed automatically by uv)
- **CRITICAL**: Always use `uv run` prefix for ALL local Python commands, scripts, tests, and tools. Never use bare `python`, `python3`, `pip`, or other Python commands directly. This ensures consistent environment management and dependency resolution.

Examples of CORRECT usage:
- `uv run python src/main.py` (not `python src/main.py`)
- `uv run pytest` (not `pytest`)
- `uv run black .` (not `black .`)
- `uv run ruff check .` (not `ruff check .`)
- `uv run python -m mymodule` (not `python -m mymodule`)

This applies to:
- Running the main application
- Executing test scripts
- Running development tools (black, ruff, mypy)
- Running pytest and test commands
- Any Python script execution

- Organize code into modules and packages
- Use `__init__.py` files appropriately

## Code Quality Tools
- **REQUIRED**: Run `uv run black .` before committing code
- **REQUIRED**: Run `uv run ruff check .` to check for linting issues
- **REQUIRED**: Fix all Ruff issues before committing
- **OPTIONAL**: Use `uv run ruff check . --fix` to auto-fix issues where possible
- **OPTIONAL**: Use `uv run mypy .` for type checking

## Testing
- Write unit tests using pytest
- Use descriptive test function names
- Mock external dependencies
- Aim for high test coverage
- Use fixtures for test setup
- Run tests with minimal output: `uv run pytest -q` or `uv run python -m pytest --tb=short -q`
- Filter specific tests: `uv run pytest -k "test_name"` to avoid running full suites

## Performance
- Use list comprehensions over loops when appropriate
- Use generators for large datasets
- Profile code before optimizing
- Use appropriate data structures (sets, dicts, etc.)