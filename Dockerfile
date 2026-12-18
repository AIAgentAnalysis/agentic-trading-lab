FROM python:3.12.16-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

COPY requirements.lock pyproject.toml ./
RUN python -m pip install --no-cache-dir -r requirements.lock
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1=12.2.0-14+deb12u1 && rm -rf /var/lib/apt/lists/*

COPY src/ ./src/
COPY fixtures/ ./fixtures/
COPY tests/ ./tests/
COPY vault/Example.md ./vault/Example.md

RUN python -m pip install --no-cache-dir --no-deps --no-build-isolation .

USER 10001:10001
ENTRYPOINT ["agentic-lab"]
CMD ["--help"]
