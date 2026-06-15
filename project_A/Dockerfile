FROM python:3.10-slim

WORKDIR /app

COPY . .

RUN pip install fastapi uvicorn tree-sitter tree-sitter-languages --break-system-packages

CMD ["python3", "-m", "uvicorn", "ast_service:app", "--host", "0.0.0.0", "--port", "8000"]
