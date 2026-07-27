FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY pyproject.toml ./
COPY app ./app

FROM base AS runtime

RUN pip install --no-cache-dir .

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

FROM base AS test

RUN pip install --no-cache-dir ".[test]"

COPY alembic.ini ./
COPY migrations ./migrations
COPY tests ./tests

CMD ["pytest"]
