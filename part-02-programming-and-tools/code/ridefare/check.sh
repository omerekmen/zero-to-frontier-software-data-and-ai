#!/usr/bin/env bash
# Chapter 2.11: every check that must pass before a change is merged, in the order CI runs them.
set -euo pipefail
cd "$(dirname "$0")"
uv sync --locked --quiet               # the environment exactly as uv.lock describes it
uv run ruff format --check .           # formatting
uv run ruff check .                    # lint rules
uv run mypy src tests                  # types, in strict mode (pyproject.toml)
uv run pytest --cov=ridefare --cov-report=term-missing -q
