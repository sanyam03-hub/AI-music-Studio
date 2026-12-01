import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]


def load_env_file(path: Path) -> None:
    """Copy KEY=VALUE lines into os.environ. Real environment variables win; # comments are skipped."""
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        key, sep, value = line.partition("=")
        key = key.strip()
        if sep and key and not key.startswith("#"):
            os.environ.setdefault(key, value.strip().strip("\"'"))


def main() -> None:
    """`uv run studio`: serve the API on localhost only.

    Optional settings in the repo-root .env (never committed):
      STUDIO_DATA_DIR       database, audio and models folder (default: <repo>/data)
      STUDIO_MAX_UPLOAD_MB  largest upload in MB (default: 500)
      ANTHROPIC_API_KEY     Phase 2 chat agent
    """
    import uvicorn

    from studio.main import create_app

    load_env_file(REPO_ROOT / ".env")
    data_dir = Path(os.environ.get("STUDIO_DATA_DIR", REPO_ROOT / "data"))
    max_upload_bytes = int(os.environ.get("STUDIO_MAX_UPLOAD_MB", "500")) * 1_000_000
    uvicorn.run(create_app(data_dir, max_upload_bytes), host="127.0.0.1", port=8000)
