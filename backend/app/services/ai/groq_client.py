import os
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI


ROOT_DIR = Path(__file__).resolve().parents[3]
load_dotenv(ROOT_DIR / ".env")

_groq_client = None


class _UnavailableCompletions:
    @staticmethod
    def create(*args, **kwargs):
        raise RuntimeError("GROQ_API_KEY is not configured")


class _UnavailableChat:
    completions = _UnavailableCompletions()


class _UnavailableGroqClient:
    chat = _UnavailableChat()


def get_groq_client() -> OpenAI:
    global _groq_client
    if _groq_client is not None:
        return _groq_client

    api_key = os.environ.get("GROQ_API_KEY", "").strip()
    if not api_key:
        _groq_client = _UnavailableGroqClient()
        return _groq_client

    _groq_client = OpenAI(api_key=api_key, base_url="https://api.groq.com/openai/v1")
    return _groq_client
