FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates openssl passwd \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY linkedin_post.py .

ARG UID=1000
ARG GID=1000

RUN groupadd --gid "$GID" linkedin 2>/dev/null || true \
    && useradd --create-home --uid "$UID" --gid "$GID" linkedin

USER linkedin

ENTRYPOINT ["python", "linkedin_post.py"]
