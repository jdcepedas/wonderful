FROM python:3.12-slim

WORKDIR /app

RUN pip install --no-cache-dir --upgrade pip

COPY pyproject.toml ./
COPY worker ./worker
RUN pip install --no-cache-dir .

CMD ["python", "-m", "worker.main"]
