import os
import warnings
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent
WEB_DIR = BASE_DIR / "web"
DATA_DIR = WEB_DIR / "data"

DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{DATA_DIR / 'tradingagents.db'}")

_jwt_secret = os.getenv("JWT_SECRET_KEY")
if not _jwt_secret:
    import secrets
    _jwt_secret = secrets.token_hex(32)
    warnings.warn(
        "JWT_SECRET_KEY not set — using random key. Tokens will not survive restarts.",
        stacklevel=2,
    )
SECRET_KEY = _jwt_secret

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24  # 24 hours

# Create data dir
DATA_DIR.mkdir(parents=True, exist_ok=True)
