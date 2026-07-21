"""Telegram Mini App initData validation.

Per https://core.telegram.org/bots/webapps#validating-data-received-via-the-mini-app:
secret_key = HMAC_SHA256(key="WebAppData", msg=bot_token)
hash       = HMAC_SHA256(key=secret_key, msg=data_check_string)
"""
from __future__ import annotations

import hashlib
import hmac
import json
import time
from urllib.parse import parse_qsl

MAX_AGE_SECONDS = 24 * 3600


def validate_init_data(init_data: str, bot_token: str) -> dict | None:
    """Returns the parsed Telegram user dict if initData is authentic, else None."""
    try:
        pairs = dict(parse_qsl(init_data, keep_blank_values=True))
    except ValueError:
        return None

    received_hash = pairs.pop("hash", None)
    if not received_hash:
        return None

    data_check_string = "\n".join(f"{k}={v}" for k, v in sorted(pairs.items()))
    secret_key = hmac.new(b"WebAppData", bot_token.encode(), hashlib.sha256).digest()
    calculated = hmac.new(secret_key, data_check_string.encode(), hashlib.sha256).hexdigest()

    if not hmac.compare_digest(calculated, received_hash):
        return None

    # Require a fresh auth_date so captured initData can't be replayed forever.
    try:
        auth_date = int(pairs.get("auth_date", "0") or 0)
    except ValueError:
        return None
    if auth_date <= 0 or time.time() - auth_date > MAX_AGE_SECONDS:
        return None

    try:
        user = json.loads(pairs.get("user", ""))
    except (json.JSONDecodeError, TypeError):
        return None
    return user if isinstance(user, dict) and "id" in user else None
