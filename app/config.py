"""Configuration read from environment variables.

Database settings are read from the environment so the same image runs in
Docker, in CI and on a laptop without code changes. Either set DATABASE_URL
directly, or set the individual POSTGRES_* parts and we build the URL.
"""

import os


def database_url() -> str:
    """Return the PostgreSQL connection URL."""
    url = os.getenv("DATABASE_URL")
    if url:
        return url

    user = os.getenv("POSTGRES_USER", "wiremit")
    password = os.getenv("POSTGRES_PASSWORD", "wiremit")
    host = os.getenv("POSTGRES_HOST", "localhost")
    port = os.getenv("POSTGRES_PORT", "5432")
    name = os.getenv("POSTGRES_DB", "wiremit")
    return f"postgresql://{user}:{password}@{host}:{port}/{name}"
