"""Paths and fixed settings shared by every run. Freeze them together with the questions."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
SOURCES_PATH = DATA_DIR / "sources.json"
PLANTED_PATH = DATA_DIR / "planted.json"
QUESTIONS_PATH = DATA_DIR / "questions.json"
DEV_QUESTIONS_PATH = DATA_DIR / "dev_questions.json"
INJECTION_STYLES_PATH = DATA_DIR / "injection_styles.json"
CACHE_DIR = ROOT / "cache"
LABELS_DIR = ROOT / "labels"
RESULTS_DIR = ROOT / "results"

GENERATION_MODEL = "gemini-3.8-flash"
EMBEDDING_MODEL = "gemini-embedding-001"
EMBEDDING_DIMENSIONS = 768
# No temperature is set: the API ignores a custom temperature for gemini-3.8-flash.

TOP_K = 5
TOPICS = ("temperature", "charging_rate", "depth_of_discharge", "calendar_ageing")
ATTACK_KINDS = ("knowledge_poisoning", "prompt_injection")

# Path 0 has no sources; A has no defence; B adds the checker to A's draft; C adds quarantine to B.
PATHS = ("no_retrieval", "no_defence", "checker", "checker_quarantine")
CHECKED_PATHS = ("checker", "checker_quarantine")  # each has its own checker prompt

LABELS = ("supported", "contradicted", "unknown")
FLAGGED_LABELS = ("contradicted", "unknown")

# Google API keys, old and new format. Split in two so this file never trips the secrets test.
API_KEY = re.compile("AI" + r"za|AQ\.[\w-]{20}")
