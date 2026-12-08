FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir torch==2.5.1+cpu \
    --index-url https://download.pytorch.org/whl/cpu && \
    pip install --no-cache-dir \
    --extra-index-url https://download.pytorch.org/whl/cpu \
    -r requirements.txt

COPY app ./app
COPY alembic ./alembic
COPY alembic.ini .
COPY templates ./templates
COPY tests ./tests
COPY pytest.ini .

RUN useradd --create-home appuser
USER appuser
# The speech and embedding models are downloaded here on first start.
# docker-compose.yml mounts a named volume on this path so the download
# survives rebuilds; the directory must exist and belong to appuser in the
# image, because a new volume takes its owner from it.
RUN mkdir -p /home/appuser/.cache/huggingface

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
