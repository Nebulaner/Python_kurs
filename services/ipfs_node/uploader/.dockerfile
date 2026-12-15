FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN pip install --upgrade pip && \
    pip install "fastapi>=0.115" "uvicorn[standard]>=0.30" \
                "httpx>=0.27" "pillow>=10.4" \
                "pydantic-settings>=2.4"

COPY services/uploader ./uploader
ENV PYTHONPATH=/app

EXPOSE 8000

CMD ["uvicorn", "uploader.main:app", "--host", "0.0.0.0", "--port", "8000"]