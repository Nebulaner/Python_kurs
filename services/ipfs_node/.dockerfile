FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN pip install --upgrade pip && \
    pip install "fastapi>=0.115" "uvicorn[standard]>=0.30" \
                "python-multipart>=0.0.9" "httpx>=0.27" \
                "sqlalchemy>=2.0" "psycopg[binary]>=3.2" \
                "pydantic-settings>=2.4"

COPY services/ipfs_node ./ipfs_node
ENV PYTHONPATH=/app

EXPOSE 8000

CMD ["uvicorn", "ipfs_node.main:app", "--host", "0.0.0.0", "--port", "8000"]