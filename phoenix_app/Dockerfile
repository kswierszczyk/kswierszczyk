FROM elixir:1.17-slim AS builder

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential git curl nodejs npm && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install hex + rebar
RUN mix local.hex --force && mix local.rebar --force

ENV MIX_ENV=dev

# Install Elixir deps
COPY mix.exs ./
RUN mix deps.get

# Install Node deps for assets
COPY assets/package.json assets/
RUN cd assets && npm install

# Copy all source
COPY . .

# Setup assets (install esbuild + tailwind binaries)
RUN mix assets.setup
RUN mix assets.build

EXPOSE 4000

ENV PHX_HOST=localhost
ENV DATABASE_HOST=db

CMD ["sh", "-c", "mix ecto.create && mix ecto.migrate && mix phx.server"]
