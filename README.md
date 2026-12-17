<p align="center">
  <img src="docs/images/cave_bee.png" alt="A honey bee drawn like a cave painting, overlaid with glowing circuit lines and honeycomb" width="400">
</p>

# Gnosis

Gnosis is a personal knowledge management application that supports note taking,
todo lists, flash cards, and daily task management.

It is also my personal test bed for software factories and agentic engineering.

## Status

| Feature | Status |
|---|---|
| Note taking | Working: markdown notes with `[[wikilinks]]`, `#tags`, projects, and a quick switcher |
| Todo lists | In progress ([spec](docs/specs/todos.md)) |
| Flash cards | Planned |
| Daily task management | Planned |

## Repository

| Path | Contents |
|---|---|
| [`gnosis-client/`](gnosis-client/) | Web client: React, TypeScript, Vite, Tailwind CSS |
| [`gnosis-server/`](gnosis-server/) | REST server: Python, FastAPI, SQLAlchemy, PostgreSQL |
| [`docs/`](docs/) | Specs of planned features and architecture decisions |
| [`scripts/`](scripts/) | Development tools, such as `spec-status` for the progress of a spec |

## Running it

You need PostgreSQL on port 5432, [uv](https://docs.astral.sh/uv/), Node.js, and
Yarn.

1. Create the database and a user: see
   [Setting up the dev database](gnosis-server/README.md#setting-up-the-dev-database).
2. Start the server, from `gnosis-server/`:

   ```bash
   PYTHONPATH=src uv run python src/main.py
   ```

3. In another terminal, start the client, from `gnosis-client/`:

   ```bash
   yarn install
   yarn dev
   ```

4. Open <http://localhost:4003>.

The test commands, architecture, and conventions are in [`CLAUDE.md`](CLAUDE.md).
