"""AI Ads Factory — project-wide path constants."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
DATABASE_DIR = PROJECT_ROOT / "database"
TEMPLATES_DIR = PROJECT_ROOT / "templates"
PROMPTS_DIR = PROJECT_ROOT / "prompts"
OUTPUTS_DIR = PROJECT_ROOT / "outputs"
RUNS_DIR = OUTPUTS_DIR / "runs"
UPLOADS_DIR = PROJECT_ROOT / "uploads"

RUNS_DIR.mkdir(parents=True, exist_ok=True)
