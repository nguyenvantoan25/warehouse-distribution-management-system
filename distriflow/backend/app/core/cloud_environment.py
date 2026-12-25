"""Deployment-only environment validation. Never opens a database or emits secrets."""
from urllib.parse import urlsplit


def exact_https_origin(value):
    try:
        parsed = urlsplit(value)
        return (parsed.scheme == 'https' and bool(parsed.hostname) and bool(parsed.netloc)
                and not parsed.username and not parsed.password and not parsed.path
                and not parsed.query and not parsed.fragment and '*' not in value
                and (parsed.port is None or 1 <= parsed.port <= 65535))
    except ValueError:
        return False


def vercel_environment(environ):
    if environ.get("VERCEL") != "1":
        return {}
    database = environ.get("DATABASE_URL", "").strip()
    for prefix in ("postgres://", "postgresql://"):
        if database.startswith(prefix):
            database = "postgresql+psycopg://" + database[len(prefix):]
            break
    try:
        url = urlsplit(database)
        valid = (url.scheme == "postgresql+psycopg" and bool(url.hostname) and bool(url.path.strip('/'))
                 and url.hostname not in {"localhost", "127.0.0.1", "::1", "db", "host.docker.internal"})
    except ValueError:
        valid = False
    if not valid:
        raise RuntimeError("Set DATABASE_URL to a dedicated online PostgreSQL database in Vercel. Local Docker/SQLite is not supported.")
    if environ.get("COOKIE_SECURE", "").lower() != "true":
        raise RuntimeError("Set COOKIE_SECURE=true for the HTTPS Vercel deployment.")
    origins = {v.strip() for v in environ.get("REALTIME_ALLOWED_ORIGINS", "").split(',') if v.strip()}
    for key in ("VERCEL_URL", "VERCEL_PROJECT_PRODUCTION_URL", "VERCEL_BRANCH_URL"):
        host = environ.get(key, "").strip()
        if host and exact_https_origin("https://" + host):
            origins.add("https://" + host)
    if any(not exact_https_origin(origin) for origin in origins):
        raise RuntimeError("REALTIME_ALLOWED_ORIGINS must contain exact HTTPS origins, without wildcards.")
    return {"DATABASE_URL": database, "COOKIE_SECURE": "true", "REALTIME_ALLOWED_ORIGINS": ','.join(sorted(origins))}
