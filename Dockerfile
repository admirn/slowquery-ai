# Small official Python image (Debian "slim": no compilers or extras)
FROM python:3.12-slim

# Don't write .pyc files; print logs immediately instead of buffering them
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Don't run as root inside the container
RUN useradd --create-home appuser

# Copy only what the app needs (see .dockerignore for what's left out).
# --chown makes appuser the owner, so it can read the files whatever
# permissions they had on the host.
COPY --chown=appuser:appuser pyproject.toml README.md ./
COPY --chown=appuser:appuser slowquery ./slowquery
RUN pip install --no-cache-dir .

USER appuser

EXPOSE 8000
# 0.0.0.0 = accept connections from outside the container
CMD ["uvicorn", "slowquery.api:app", "--host", "0.0.0.0", "--port", "8000"]
