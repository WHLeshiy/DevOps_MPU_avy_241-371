FROM python:3.13-slim-trixie
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY requirements.txt .
RUN grep -Ev '^(pytest|pytest-cov|ruff|bandit)==' requirements.txt > /tmp/runtime.txt && python -m pip install --no-cache-dir --only-binary=:all: -r /tmp/runtime.txt
COPY src src
COPY alembic alembic
COPY alembic.ini .
RUN chmod -R a+rX /app
ARG REVISION
ENV APP_VERSION=$REVISION
USER 10001:10001
HEALTHCHECK --interval=5s --timeout=3s --retries=12 CMD ["python","-c","import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health',timeout=2)"]
CMD ["python","-m","uvicorn","src.main:app","--host","0.0.0.0","--port","8000"]
