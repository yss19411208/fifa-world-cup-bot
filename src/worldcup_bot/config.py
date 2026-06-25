from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


MIN_POLL_SECONDS = 10


@dataclass(frozen=True)
class BotConfig:
    discord_token: str
    discord_channel_id: int
    espn_league_slug: str
    espn_season: int
    timezone_name: str
    poll_seconds: int
    lookback_days: int
    lookahead_days: int
    team_filters: tuple[str, ...]
    announce_catch_up: bool
    state_file: Path


def load_config(env_file: str | Path = ".env") -> BotConfig:
    load_dotenv(env_file)

    discord_token = _required_text("DISCORD_TOKEN")
    discord_channel_id = _required_int("DISCORD_CHANNEL_ID")
    poll_seconds = _int_from_env("POLL_SECONDS", default_value=20)
    lookback_days = _int_from_env("LOOKBACK_DAYS", default_value=1)
    lookahead_days = _int_from_env("LOOKAHEAD_DAYS", default_value=2)

    if poll_seconds < MIN_POLL_SECONDS:
        raise ValueError(f"POLL_SECONDS must be {MIN_POLL_SECONDS} or greater.")
    if lookback_days < 0 or lookahead_days < 0:
        raise ValueError("LOOKBACK_DAYS and LOOKAHEAD_DAYS must be zero or greater.")

    return BotConfig(
        discord_token=discord_token,
        discord_channel_id=discord_channel_id,
        espn_league_slug=os.getenv("ESPN_LEAGUE_SLUG", "fifa.world").strip() or "fifa.world",
        espn_season=_int_from_env("ESPN_SEASON", default_value=2026),
        timezone_name=os.getenv("TIMEZONE", "Asia/Tokyo").strip() or "Asia/Tokyo",
        poll_seconds=poll_seconds,
        lookback_days=lookback_days,
        lookahead_days=lookahead_days,
        team_filters=_csv_from_env("TEAM_FILTERS"),
        announce_catch_up=_bool_from_env("ANNOUNCE_CATCH_UP", default_value=True),
        state_file=Path(os.getenv("STATE_FILE", "data/state.json")),
    )


def _required_text(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value or value.startswith("put-your-"):
        raise ValueError(f"{name} is required. Set it in .env.")
    return value


def _required_int(name: str) -> int:
    value = _required_text(name)
    try:
        return int(value)
    except ValueError as error:
        raise ValueError(f"{name} must be an integer.") from error


def _int_from_env(name: str, default_value: int) -> int:
    value = os.getenv(name, "").strip()
    if not value:
        return default_value
    try:
        return int(value)
    except ValueError as error:
        raise ValueError(f"{name} must be an integer.") from error


def _bool_from_env(name: str, default_value: bool) -> bool:
    value = os.getenv(name, "").strip().lower()
    if not value:
        return default_value
    if value in {"1", "true", "yes", "y", "on"}:
        return True
    if value in {"0", "false", "no", "n", "off"}:
        return False
    raise ValueError(f"{name} must be true or false.")


def _csv_from_env(name: str) -> tuple[str, ...]:
    raw_value = os.getenv(name, "")
    return tuple(value.strip().lower() for value in raw_value.split(",") if value.strip())
