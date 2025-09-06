FROM python:3.12-slim-trixie
COPY --from=ghcr.io/astral-sh/uv:0.8.14 /uv /uvx /bin/

ADD . /app

WORKDIR /app
RUN uv sync --locked

CMD ["uv", "run", "src/main.py"]
