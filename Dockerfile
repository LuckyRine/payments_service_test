# syntax=docker/dockerfile:1.7

########## builder ##########
FROM python:3.12-slim-bookworm AS builder

# Pin the uv binary (best practice: pin an explicit version/digest, not :latest)
COPY --from=ghcr.io/astral-sh/uv:0.12.1 /uv /uvx /bin/

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_NO_MANAGED_PYTHON=1 \
    UV_PROJECT_ENVIRONMENT=/venv \
    VIRTUAL_ENV=/venv

WORKDIR /app

# 1) Install ONLY dependencies first (cached layer, changes rarely).
#    Requires pyproject.toml + uv.lock to be present.
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    uv sync --frozen --no-install-project --no-dev

# 2) Now copy the source and install the project itself.
COPY . /app
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev

########## runtime ##########
FROM python:3.12-slim-bookworm AS runtime

ENV PATH="/venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

# Non-root user
RUN groupadd -r app && useradd -r -g app app

COPY --from=builder /venv /venv
COPY --from=builder /app /app

WORKDIR /app
USER app

# Default command = API. compose overrides `command:` for relay/consumer/migrate.
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
