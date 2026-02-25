FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY ../requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy server code
COPY main.py .

# Run FastMCP
CMD ["uvicorn", "main:mcp", "--host", "0.0.0.0", "--port", "8001"]
