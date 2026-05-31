FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt /app/requirements.txt
RUN pip install --upgrade pip \
    && pip install -r requirements.txt

COPY src /app/src
COPY docs /app/docs
COPY README.md /app/README.md
COPY submission.json /app/submission.json
COPY .env.example /app/.env.example

ENV PYTHONPATH=/app/src
EXPOSE 8000

CMD ["uvicorn", "academic_advisor.main:app", "--host", "0.0.0.0", "--port", "8000"]
