from pathlib import Path
import os
import tomllib
from dotenv import load_dotenv

load_dotenv()

CONFIG_FILE = Path.home() / ".drupal-rag" / "config.toml"

DOC_EXTS = {".md", ".txt", ".rst"}

CODE_EXTS = {
    ".php", ".module", ".inc", ".install",
    ".theme", ".yml", ".twig", ".js", ".css"
}

IGNORE_EXTS = {
    ".sqlite", ".gz", ".zip", ".tar",
    ".jpg", ".jpeg", ".png", ".gif",
    ".pdf", ".mp4", ".mov", ".sql"
}

IGNORE_DIRS = {
    "vendor",
    "node_modules",
    ".git",
    "web/sites/default/files",
}

ALLOWED_COMMANDS = {
    "phpunit",
    "composer",
    "drush",
    "vendor/bin/phpunit",
}

config = {}
if CONFIG_FILE.exists():
    config = tomllib.loads(CONFIG_FILE.read_text())

drupal_root_value = os.getenv("DRUPAL_ROOT") or config.get("drupal_root")

if not drupal_root_value:
    raise RuntimeError(
        "DRUPAL_ROOT is not set. Set it in your MCP env config or in ~/.drupal-rag/config.toml"
    )

DRUPAL_ROOT = Path(drupal_root_value).expanduser().resolve()

DB_DIR = Path(
    os.getenv("DB_DIR")
    or config.get("db_dir")
    or "~/.drupal-rag/chroma"
).expanduser().resolve()

RAG_API = os.getenv("RAG_API") or config.get("api_url") or "http://127.0.0.1:8000"