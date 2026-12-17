import os
from typing import Optional, Tuple
from dotenv import load_dotenv

_ROOT_ENV = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".env"))
load_dotenv(_ROOT_ENV)


def get_supabase_client() -> Optional[object]:
    """Return a configured Supabase client if SUPABASE_URL and SUPABASE_KEY are set, else None."""
    client, _ = get_supabase_client_with_error()
    return client


def get_supabase_client_with_error() -> Tuple[Optional[object], str]:
    url = os.getenv("SUPABASE_URL", "").strip()
    key = os.getenv("SUPABASE_KEY", "").strip()
    if not url or not key or "your-project-ref" in url:
        return None, f"Missing SUPABASE_URL or SUPABASE_KEY in {_ROOT_ENV}"
    try:
        from supabase import create_client
        return create_client(url, key), ""
    except ImportError:
        return None, "The 'supabase' package is not installed. Run: pip install supabase python-dotenv"
    except Exception as exc:
        return None, f"Supabase init failed: {exc}"
