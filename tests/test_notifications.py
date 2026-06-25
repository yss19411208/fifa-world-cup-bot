from __future__ import annotations

import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from worldcup_bot.espn import Match, MatchStatus, ScoringPlay, Team
from worldcup_bot.formatting import format_next_matches, split_discord_messages
from worldcup_bot.notifications import build_notifications
from worldcup_bot.state import BotState


class NotificationTests(unittest.TestCase):
    def test_completed_match_on_first_seen_does_not_replay_old_goals(self) -> None:
        state = BotState()
        match = _match(status_state="post", status_name="STATUS_FULL_TIME", completed=True)

        notifications = build_notifications([match], state, announce_catch_up=True)

        self.assertEqual(notifications, [])
        self.assertIn(match.scoring_plays[0].key, state.match_state(match.event_id).goal_keys)

    def test_live_match_announces_kickoff_and_new_goal_once(self) -> None:
        state = BotState()
        match = _match(status_state="in", status_name="STATUS_FIRST_HALF", completed=False)

        first_notifications = build_notifications([match], state, announce_catch_up=True)
        second_notifications = build_notifications([match], state, announce_catch_up=True)

        self.assertEqual(len(first_notifications), 2)
        self.assertIn("【キックオフ】", first_notifications[0].message)
        self.assertIn("【ゴール】", first_notifications[1].message)
        self.assertEqual(second_notifications, [])

    def test_live_match_first_seen_in_second_half_does_not_call_it_kickoff(self) -> None:
        state = BotState()
        match = _match(status_state="in", status_name="STATUS_SECOND_HALF", completed=False)

        notifications = build_notifications([match], state, announce_catch_up=True)

        self.assertEqual(len(notifications), 2)
        self.assertNotIn("【キックオフ】", notifications[0].message)
        self.assertIn("【ゴール】", notifications[0].message)
        self.assertIn("【後半】", notifications[1].message)

    def test_next_matches_only_includes_pre_match_state(self) -> None:
        scheduled_match = _match(status_state="pre", status_name="STATUS_SCHEDULED", completed=False)
        live_match = _match(status_state="in", status_name="STATUS_FIRST_HALF", completed=False)

        current_time = datetime(2026, 6, 25, 19, 0, tzinfo=timezone.utc)
        message = format_next_matches([live_match, scheduled_match], timezone.utc, limit=8, current_time=current_time)

        self.assertIn("【次の試合】", message)
        self.assertIn("Home vs Away", message)
        self.assertEqual(message.count("Home vs Away"), 1)

    def test_match_title_localizes_known_country_names(self) -> None:
        match = _match(status_state="pre", status_name="STATUS_SCHEDULED", completed=False)
        localized_home_team = Team("home", "Japan", "JPN", "home", 0)
        localized_away_team = Team("away", "Sweden", "SWE", "away", 0)
        localized_match = Match(
            event_id=match.event_id,
            name=match.name,
            start_time_utc=match.start_time_utc,
            home_team=localized_home_team,
            away_team=localized_away_team,
            status=match.status,
            scoring_plays=match.scoring_plays,
        )

        message = format_next_matches(
            [localized_match],
            timezone.utc,
            limit=1,
            current_time=datetime(2026, 6, 25, 19, 0, tzinfo=timezone.utc),
        )

        self.assertIn("🇯🇵 日本 vs 🇸🇪 スウェーデン", message)

    def test_split_discord_messages_keeps_chunks_below_limit(self) -> None:
        message = "\n".join(f"line {line_number}" for line_number in range(100))

        chunks = split_discord_messages(message, max_length=80)

        self.assertGreater(len(chunks), 1)
        self.assertTrue(all(len(chunk) <= 80 for chunk in chunks))


def _match(status_state: str, status_name: str, completed: bool) -> Match:
    home_team = Team("home", "Home", "HOM", "home", 1)
    away_team = Team("away", "Away", "AWY", "away", 0)
    status = MatchStatus(
        state=status_state,
        name=status_name,
        description="First Half" if status_name == "STATUS_FIRST_HALF" else "Second Half" if status_state == "in" else "Full Time",
        detail="10'" if status_state == "in" else "FT",
        short_detail="10'" if status_state == "in" else "FT",
        period=1 if status_name == "STATUS_FIRST_HALF" else 2,
        display_clock="10'" if status_state == "in" else "90'",
        completed=completed,
    )
    scoring_play = ScoringPlay(
        key="goal-1",
        clock_value=600.0,
        clock_display="10'",
        scoring_team_id="home",
        scoring_team_name="Home",
        scorer_name="Home Scorer",
        event_type="Goal",
        score_value=1,
        own_goal=False,
        penalty_kick=False,
        shootout=False,
        home_score_after=1,
        away_score_after=0,
    )
    return Match(
        event_id="event-1",
        name="Away at Home",
        start_time_utc=datetime(2026, 6, 25, 20, 0, tzinfo=timezone.utc),
        home_team=home_team,
        away_team=away_team,
        status=status,
        scoring_plays=(scoring_play,),
    )


if __name__ == "__main__":
    unittest.main()
