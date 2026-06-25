from __future__ import annotations

import sys
import unittest
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from worldcup_bot.espn import _parse_match, _parse_standings


class ESPNParsingTests(unittest.TestCase):
    def test_parse_scoring_plays_computes_goal_scores_in_order(self) -> None:
        event_payload = {
            "id": "event-1",
            "name": "Away at Home",
            "date": "2026-06-25T20:00Z",
            "competitions": [
                {
                    "status": {
                        "period": 1,
                        "displayClock": "42'",
                        "type": {
                            "state": "in",
                            "name": "STATUS_FIRST_HALF",
                            "description": "First Half",
                            "detail": "42'",
                            "shortDetail": "42'",
                            "completed": False,
                        },
                    },
                    "competitors": [
                        {
                            "homeAway": "home",
                            "score": "1",
                            "team": {"id": "home", "displayName": "Home", "abbreviation": "HOM"},
                        },
                        {
                            "homeAway": "away",
                            "score": "1",
                            "team": {"id": "away", "displayName": "Away", "abbreviation": "AWY"},
                        },
                    ],
                    "details": [
                        {
                            "type": {"id": "70", "text": "Goal"},
                            "clock": {"value": 2400.0, "displayValue": "40'"},
                            "team": {"id": "away"},
                            "scoreValue": 1,
                            "scoringPlay": True,
                            "athletesInvolved": [{"id": "player-2", "displayName": "Away Scorer"}],
                        },
                        {
                            "type": {"id": "70", "text": "Goal"},
                            "clock": {"value": 600.0, "displayValue": "10'"},
                            "team": {"id": "home"},
                            "scoreValue": 1,
                            "scoringPlay": True,
                            "athletesInvolved": [{"id": "player-1", "displayName": "Home Scorer"}],
                        },
                    ],
                }
            ],
        }

        match = _parse_match(event_payload)

        self.assertIsNotNone(match)
        assert match is not None
        self.assertEqual(match.home_team.display_name, "Home")
        self.assertEqual(match.away_team.display_name, "Away")
        self.assertEqual(len(match.scoring_plays), 2)
        self.assertEqual(match.scoring_plays[0].scorer_name, "Home Scorer")
        self.assertEqual(match.scoring_plays[0].home_score_after, 1)
        self.assertEqual(match.scoring_plays[0].away_score_after, 0)
        self.assertEqual(match.scoring_plays[1].scorer_name, "Away Scorer")
        self.assertEqual(match.scoring_plays[1].home_score_after, 1)
        self.assertEqual(match.scoring_plays[1].away_score_after, 1)

    def test_parse_standings_extracts_group_table(self) -> None:
        standings_payload = {
            "children": [
                {
                    "name": "Group A",
                    "standings": {
                        "entries": [
                            {
                                "team": {"displayName": "Mexico", "abbreviation": "MEX"},
                                "note": {"description": "Advance to Round of 32"},
                                "stats": [
                                    {"name": "rank", "value": 1, "displayValue": "1"},
                                    {"name": "gamesPlayed", "value": 3, "displayValue": "3"},
                                    {"name": "wins", "value": 3, "displayValue": "3"},
                                    {"name": "ties", "value": 0, "displayValue": "0"},
                                    {"name": "losses", "value": 0, "displayValue": "0"},
                                    {"name": "points", "value": 9, "displayValue": "9"},
                                    {"name": "pointDifferential", "value": 6, "displayValue": "+6"},
                                    {"name": "pointsFor", "value": 6, "displayValue": "6"},
                                    {"name": "pointsAgainst", "value": 0, "displayValue": "0"},
                                ],
                            }
                        ]
                    },
                }
            ]
        }

        groups = _parse_standings(standings_payload)

        self.assertEqual(len(groups), 1)
        self.assertEqual(groups[0].name, "Group A")
        self.assertEqual(groups[0].teams[0].display_name, "Mexico")
        self.assertEqual(groups[0].teams[0].points, 9)
        self.assertEqual(groups[0].teams[0].goal_difference, "+6")


if __name__ == "__main__":
    unittest.main()
