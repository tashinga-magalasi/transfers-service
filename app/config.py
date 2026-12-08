import os


def build_dsn() -> str:
    """Database connection string, read from environment variables on every call."""
    return (
        f"host={os.getenv('POSTGRES_HOST', 'localhost')} "
        f"port={os.getenv('POSTGRES_PORT', '5432')} "
        f"dbname={os.getenv('POSTGRES_DB', 'wiremit')} "
        f"user={os.getenv('POSTGRES_USER', 'wiremit')} "
        f"password={os.getenv('POSTGRES_PASSWORD', '')} "
        "connect_timeout=3"
    )
