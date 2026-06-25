from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .espn import Match
from .formatting import phase_key


STATE_VERSION = 1


@dataclass
class MatchNotificationState:
    goal_keys: set[str] = field(default_factory=set)
    phase_keys: set[str] = field(default_factory=set)


@dataclass
class BotState:
    matches: dict[str, MatchNotificationState] = field(default_factory=dict)

    @classmethod
    def load(cls, state_file: Path) -> "BotState":
        if not state_file.exists():
            return cls()
        try:
            payload = json.loads(state_file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return cls()

        match_payloads = payload.get("matches", {})
        if not isinstance(match_payloads, dict):
            return cls()

        matches: dict[str, MatchNotificationState] = {}
        for event_id, match_payload in match_payloads.items():
            if not isinstance(match_payload, dict):
                continue
            matches[str(event_id)] = MatchNotificationState(
                goal_keys=set(_string_list(match_payload.get("goal_keys"))),
                phase_keys=set(_string_list(match_payload.get("phase_keys"))),
            )
        return cls(matches=matches)

    def save(self, state_file: Path) -> None:
        state_file.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "version": STATE_VERSION,
            "matches": {
                event_id: {
                    "goal_keys": sorted(match_state.goal_keys),
                    "phase_keys": sorted(match_state.phase_keys),
                }
                for event_id, match_state in self.matches.items()
            },
        }
        temporary_file = state_file.with_suffix(f"{state_file.suffix}.tmp")
        temporary_file.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(temporary_file, state_file)

    def match_state(self, event_id: str) -> MatchNotificationState:
        if event_id not in self.matches:
            self.matches[event_id] = MatchNotificationState()
        return self.matches[event_id]

    def mark_match_as_seen(self, match: Match) -> None:
        match_state = self.match_state(match.event_id)
        match_state.goal_keys.update(scoring_play.key for scoring_play in match.scoring_plays)
        match_state.phase_keys.add(phase_key(match.status))


def _string_list(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    return [str(item) for item in value]
