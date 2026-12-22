import os


def get_database_url() -> str:
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise RuntimeError(
            "DATABASE_URL is not set. Add it to .env, for example "
            "postgresql+asyncpg://<user>:<password>@localhost:5433/microservices"
        )
    return database_url
