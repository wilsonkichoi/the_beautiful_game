FROM python:3.12-slim

WORKDIR /app

# Install uv
RUN pip install uv

# Copy project files
COPY pyproject.toml uv.lock README.md LICENSE ./
COPY streamlit_app/ ./streamlit_app/
COPY src/ ./src/

# Install dependencies
RUN uv sync

# Expose Streamlit port
EXPOSE 8080

# Run Streamlit
CMD ["uv", "run", "streamlit", "run", "streamlit_app/app.py", "--server.port=8080", "--server.address=0.0.0.0", "--server.headless=true", "--server.runOnSave=false", "--server.enableCORS=false", "--server.enableXsrfProtection=false"]
