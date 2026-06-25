from __future__ import annotations

from dataclasses import dataclass

from .espn import Match
from .formatting import format_goal, format_kickoff, format_phase_change, phase_key
from .state import BotState


@dataclass(frozen=True)
class Notification:
    event_id: str
    message: str


def build_notifications(
    matches: list[Match],
    state: BotState,
    announce_catch_up: bool,
) -> list[Notification]:
    notifications: list[Notification] = []

    for match in sorted(matches, key=lambda item: item.start_time_utc):
        match_state = state.match_state(match.event_id)
        match_was_new = not match_state.goal_keys and not match_state.phase_keys

        if match_was_new and match.status.state == "post":
            state.mark_match_as_seen(match)
            continue

        if match_was_new and match.status.state == "in" and not announce_catch_up:
            state.mark_match_as_seen(match)
            continue

        current_phase_key = phase_key(match.status)
        phase_notification: Notification | None = None
        if match.status.state == "in" and current_phase_key == "first_half" and "kickoff" not in match_state.phase_keys:
            notifications.append(Notification(match.event_id, format_kickoff(match)))
            match_state.phase_keys.add("kickoff")
            match_state.phase_keys.add(current_phase_key)
        elif _should_announce_phase(match.status.state, current_phase_key, match_state.phase_keys):
            phase_notification = Notification(match.event_id, format_phase_change(match))
            match_state.phase_keys.add(current_phase_key)

        for scoring_play in match.scoring_plays:
            if scoring_play.key in match_state.goal_keys:
                continue
            notifications.append(Notification(match.event_id, format_goal(match, scoring_play)))
            match_state.goal_keys.add(scoring_play.key)

        if phase_notification is not None:
            notifications.append(phase_notification)

    return notifications


def _should_announce_phase(status_state: str, current_phase_key: str, announced_phase_keys: set[str]) -> bool:
    if current_phase_key in announced_phase_keys:
        return False
    return status_state in {"in", "post"} and not current_phase_key.startswith("status:pre")
