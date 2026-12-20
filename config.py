"""Which model answers, and the limits."""
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")

MODELS = {
    "luna": ("openai", "gpt-6-luna"),
    "terra": ("openai", "gpt-6.1-terra"),
    "haiku": ("anthropic", "claude-haiku-5-5"),
    "sonnet": ("anthropic", "claude-sonnet-5-5"),
}
MODEL = "luna"            # the one line to change when you switch
MAX_STUDENT_CHARS = 1500  # about 250 Arabic words
MAX_HISTORY = 20          # messages sent back to the model
MAX_REPLY_TOKENS = 1500   # includes the model's hidden thinking
