FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim AS builder

WORKDIR /app

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-default-groups --group web --no-install-project

COPY README.md ./
COPY src ./src
RUN uv sync --frozen --no-default-groups --group web --no-editable


FROM python:3.12-slim-bookworm

WORKDIR /app

RUN useradd -m appuser
COPY --from=builder --chown=appuser:appuser /app/.venv /app/.venv

ENV PATH="/app/.venv/bin:$PATH"
USER appuser

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
