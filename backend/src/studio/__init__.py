import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]


def main() -> None:
    """`uv run studio`: serve the API on localhost only."""
    import uvicorn

    from studio.main import create_app

    data_dir = Path(os.environ.get("STUDIO_DATA_DIR", REPO_ROOT / "data"))
    uvicorn.run(create_app(data_dir), host="127.0.0.1", port=8000)
