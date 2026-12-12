FROM python:3.13-slim-trixie AS checks
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY requirements.txt .
RUN apt-get update && apt-get install -y --no-install-recommends make postgresql-client && rm -rf /var/lib/apt/lists/*
RUN --mount=type=cache,target=/root/.cache/pip pip install -r requirements.txt
COPY src src
COPY alembic alembic
COPY alembic.ini .
COPY Makefile pyproject.toml compose.yaml ./
COPY tests tests
COPY scripts scripts
ENV PYTHON=python ALEMBIC=alembic
RUN mkdir reports

FROM python:3.13-alpine AS packages
COPY requirements.txt /tmp/requirements.txt
RUN grep -Ev '^(pytest|pytest-cov|ruff|bandit)==' /tmp/requirements.txt > /tmp/runtime.txt \
    && python -m pip install --only-binary=:all: --no-cache-dir --prefix=/runtime -r /tmp/runtime.txt

FROM python:3.13-alpine AS release
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN apk upgrade --no-cache \
    && python -m pip uninstall -y pip \
    && rm -rf /usr/local/lib/python3.13/ensurepip
COPY --from=packages /runtime/ /usr/local/
COPY src src
COPY alembic alembic
COPY alembic.ini .
ARG REVISION
LABEL org.opencontainers.image.revision=$REVISION
ENV APP_VERSION=$REVISION
USER 10001:10001
EXPOSE 8000
HEALTHCHECK --interval=5s --timeout=3s --retries=12 CMD ["python","-c","import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health',timeout=2)"]
CMD ["python","-m","uvicorn","src.main:app","--host","0.0.0.0","--port","8000"]
