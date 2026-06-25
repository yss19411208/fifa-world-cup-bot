from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any


SCOREBOARD_URL_TEMPLATE = "https://site.api.espn.com/apis/site/v2/sports/soccer/{league_slug}/scoreboard"
STANDINGS_URL_TEMPLATE = "https://site.web.api.espn.com/apis/v2/sports/soccer/{league_slug}/standings"


@dataclass(frozen=True)
class Team:
    team_id: str
    display_name: str
    abbreviation: str
    home_away: str
    score: int


@dataclass(frozen=True)
class MatchStatus:
    state: str
    name: str
    description: str
    detail: str
    short_detail: str
    period: int
    display_clock: str
    completed: bool


@dataclass(frozen=True)
class ScoringPlay:
    key: str
    clock_value: float
    clock_display: str
    scoring_team_id: str
    scoring_team_name: str
    scorer_name: str
    event_type: str
    score_value: int
    own_goal: bool
    penalty_kick: bool
    shootout: bool
    home_score_after: int
    away_score_after: int


@dataclass(frozen=True)
class Match:
    event_id: str
    name: str
    start_time_utc: datetime
    home_team: Team
    away_team: Team
    status: MatchStatus
    scoring_plays: tuple[ScoringPlay, ...]


@dataclass(frozen=True)
class StandingTeam:
    rank: int
    display_name: str
    abbreviation: str
    played: int
    wins: int
    draws: int
    losses: int
    goals_for: int
    goals_against: int
    goal_difference: str
    points: int
    note: str


@dataclass(frozen=True)
class StandingGroup:
    name: str
    teams: tuple[StandingTeam, ...]


class ESPNClient:
    def __init__(self, session: Any, league_slug: str) -> None:
        self._session = session
        self._scoreboard_url = SCOREBOARD_URL_TEMPLATE.format(league_slug=league_slug)
        self._standings_url = STANDINGS_URL_TEMPLATE.format(league_slug=league_slug)

    async def fetch_matches(self, start_date: datetime, end_date: datetime) -> list[Match]:
        date_range = f"{start_date:%Y%m%d}-{end_date:%Y%m%d}"
        payload = await self._fetch_json(self._scoreboard_url, {"dates": date_range})
        events = payload.get("events", [])
        if not isinstance(events, list):
            return []
        matches = [_parse_match(event) for event in events if isinstance(event, dict)]
        return [match for match in matches if match is not None]

    async def fetch_standings(self, season: int) -> list[StandingGroup]:
        payload = await self._fetch_json(self._standings_url, {"season": str(season)})
        return _parse_standings(payload)

    async def _fetch_json(self, url: str, params: dict[str, str]) -> dict[str, Any]:
        last_error: Exception | None = None
        for attempt_number in range(3):
            try:
                async with self._session.get(url, params=params) as response:
                    response.raise_for_status()
                    payload = await response.json(content_type=None)
                    if isinstance(payload, dict):
                        return payload
                    raise ValueError("ESPN response was not a JSON object.")
            except (asyncio.TimeoutError, ValueError) as error:
                last_error = error
                await asyncio.sleep(2 * (attempt_number + 1))
            except Exception as error:
                if not _is_aiohttp_error(error):
                    raise
                last_error = error
                await asyncio.sleep(2 * (attempt_number + 1))
        raise RuntimeError(f"Failed to fetch ESPN scoreboard: {last_error}") from last_error


def _parse_match(event: dict[str, Any]) -> Match | None:
    competitions = event.get("competitions", [])
    if not competitions or not isinstance(competitions[0], dict):
        return None

    competition = competitions[0]
    competitors = competition.get("competitors", [])
    if not isinstance(competitors, list):
        return None

    teams = [_parse_team(competitor) for competitor in competitors if isinstance(competitor, dict)]
    valid_teams = [team for team in teams if team is not None]
    if len(valid_teams) < 2:
        return None

    home_team = next((team for team in valid_teams if team.home_away == "home"), valid_teams[0])
    away_team = next((team for team in valid_teams if team.home_away == "away"), valid_teams[1])
    status = _parse_status(competition.get("status") or event.get("status") or {})
    scoring_plays = _parse_scoring_plays(competition, home_team, away_team)

    event_date = str(event.get("date", ""))
    try:
        start_time_utc = datetime.fromisoformat(event_date.replace("Z", "+00:00"))
    except ValueError:
        start_time_utc = datetime.fromtimestamp(0, tz=timezone.utc)

    return Match(
        event_id=str(event.get("id", "")),
        name=str(event.get("name", "")),
        start_time_utc=start_time_utc,
        home_team=home_team,
        away_team=away_team,
        status=status,
        scoring_plays=tuple(scoring_plays),
    )


def _parse_standings(payload: dict[str, Any]) -> list[StandingGroup]:
    children = payload.get("children", [])
    if not isinstance(children, list):
        return []

    groups: list[StandingGroup] = []
    for child in children:
        if not isinstance(child, dict):
            continue
        standings = child.get("standings", {})
        if not isinstance(standings, dict):
            continue
        entries = standings.get("entries", [])
        if not isinstance(entries, list):
            continue

        teams = [_parse_standing_team(entry) for entry in entries if isinstance(entry, dict)]
        valid_teams = [team for team in teams if team is not None]
        valid_teams.sort(key=lambda team: team.rank)
        if valid_teams:
            groups.append(
                StandingGroup(
                    name=str(child.get("name") or child.get("abbreviation") or "Group"),
                    teams=tuple(valid_teams),
                )
            )
    return groups


def _parse_standing_team(entry: dict[str, Any]) -> StandingTeam | None:
    team = entry.get("team", {})
    if not isinstance(team, dict):
        return None
    stats = entry.get("stats", [])
    if not isinstance(stats, list):
        stats = []
    note = entry.get("note", {})
    if not isinstance(note, dict):
        note = {}

    display_name = str(team.get("displayName") or team.get("name") or "")
    if not display_name:
        return None

    return StandingTeam(
        rank=_stat_int(stats, "rank", default_value=999),
        display_name=display_name,
        abbreviation=str(team.get("abbreviation") or ""),
        played=_stat_int(stats, "gamesPlayed", default_value=0),
        wins=_stat_int(stats, "wins", default_value=0),
        draws=_stat_int(stats, "ties", default_value=0),
        losses=_stat_int(stats, "losses", default_value=0),
        goals_for=_stat_int(stats, "pointsFor", default_value=0),
        goals_against=_stat_int(stats, "pointsAgainst", default_value=0),
        goal_difference=_stat_display(stats, "pointDifferential", default_value="0"),
        points=_stat_int(stats, "points", default_value=0),
        note=str(note.get("description") or ""),
    )


def _parse_team(competitor: dict[str, Any]) -> Team | None:
    team = competitor.get("team", {})
    if not isinstance(team, dict):
        return None

    team_id = str(team.get("id") or competitor.get("id") or "")
    if not team_id:
        return None

    score = _safe_int(competitor.get("score"), default_value=0)
    return Team(
        team_id=team_id,
        display_name=str(team.get("displayName") or team.get("name") or team_id),
        abbreviation=str(team.get("abbreviation") or ""),
        home_away=str(competitor.get("homeAway") or ""),
        score=score,
    )


def _parse_status(status_payload: dict[str, Any]) -> MatchStatus:
    status_type = status_payload.get("type", {})
    if not isinstance(status_type, dict):
        status_type = {}
    return MatchStatus(
        state=str(status_type.get("state") or ""),
        name=str(status_type.get("name") or ""),
        description=str(status_type.get("description") or ""),
        detail=str(status_type.get("detail") or ""),
        short_detail=str(status_type.get("shortDetail") or ""),
        period=_safe_int(status_payload.get("period"), default_value=0),
        display_clock=str(status_payload.get("displayClock") or ""),
        completed=bool(status_type.get("completed", False)),
    )


def _parse_scoring_plays(competition: dict[str, Any], home_team: Team, away_team: Team) -> list[ScoringPlay]:
    details = competition.get("details", [])
    if not isinstance(details, list):
        return []

    scoring_details = [
        detail
        for detail in details
        if isinstance(detail, dict) and bool(detail.get("scoringPlay", False))
    ]
    scoring_details.sort(key=lambda detail: _safe_float((detail.get("clock") or {}).get("value"), 0.0))

    running_home_score = 0
    running_away_score = 0
    scoring_plays: list[ScoringPlay] = []

    for detail in scoring_details:
        scoring_team_id = _extract_team_id(detail.get("team"))
        score_value = _safe_int(detail.get("scoreValue"), default_value=1)
        is_shootout = bool(detail.get("shootout", False))

        # Shootout scores should not be added to the normal match score.
        if not is_shootout:
            if scoring_team_id == home_team.team_id:
                running_home_score += score_value
            elif scoring_team_id == away_team.team_id:
                running_away_score += score_value

        scoring_team_name = _team_name_for_id(scoring_team_id, home_team, away_team)
        athletes = detail.get("athletesInvolved", [])
        scorer_name = _scorer_name(athletes)
        clock_payload = detail.get("clock", {})
        type_payload = detail.get("type", {})
        event_type = str(type_payload.get("text") if isinstance(type_payload, dict) else "Goal")
        athlete_ids = _athlete_ids(athletes)
        clock_value = _safe_float(clock_payload.get("value") if isinstance(clock_payload, dict) else None, 0.0)

        scoring_plays.append(
            ScoringPlay(
                key=_scoring_play_key(detail, clock_value, scoring_team_id, athlete_ids),
                clock_value=clock_value,
                clock_display=str(clock_payload.get("displayValue") if isinstance(clock_payload, dict) else ""),
                scoring_team_id=scoring_team_id,
                scoring_team_name=scoring_team_name,
                scorer_name=scorer_name,
                event_type=event_type,
                score_value=score_value,
                own_goal=bool(detail.get("ownGoal", False)),
                penalty_kick=bool(detail.get("penaltyKick", False)),
                shootout=is_shootout,
                home_score_after=running_home_score,
                away_score_after=running_away_score,
            )
        )

    return scoring_plays


def _extract_team_id(team_payload: Any) -> str:
    if isinstance(team_payload, dict):
        return str(team_payload.get("id") or "")
    return ""


def _team_name_for_id(team_id: str, home_team: Team, away_team: Team) -> str:
    if team_id == home_team.team_id:
        return home_team.display_name
    if team_id == away_team.team_id:
        return away_team.display_name
    return "Unknown team"


def _scorer_name(athletes: Any) -> str:
    if not isinstance(athletes, list) or not athletes:
        return "得点者不明"
    first_athlete = athletes[0]
    if not isinstance(first_athlete, dict):
        return "得点者不明"
    return str(first_athlete.get("displayName") or first_athlete.get("fullName") or "得点者不明")


def _athlete_ids(athletes: Any) -> tuple[str, ...]:
    if not isinstance(athletes, list):
        return ()
    return tuple(str(athlete.get("id") or "") for athlete in athletes if isinstance(athlete, dict))


def _scoring_play_key(
    detail: dict[str, Any],
    clock_value: float,
    scoring_team_id: str,
    athlete_ids: tuple[str, ...],
) -> str:
    type_payload = detail.get("type", {})
    type_id = str(type_payload.get("id") if isinstance(type_payload, dict) else "")
    athlete_key = ",".join(athlete_ids) if athlete_ids else "unknown"
    return f"{clock_value:.3f}:{type_id}:{scoring_team_id}:{athlete_key}"


def _safe_int(value: Any, default_value: int) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default_value


def _safe_float(value: Any, default_value: float) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default_value


def _stat_int(stats: list[Any], name: str, default_value: int) -> int:
    value = _stat_value(stats, name)
    return _safe_int(value, default_value=default_value)


def _stat_display(stats: list[Any], name: str, default_value: str) -> str:
    for stat in stats:
        if not isinstance(stat, dict):
            continue
        if str(stat.get("name") or "").lower() == name.lower():
            display_value = str(stat.get("displayValue") or "")
            return display_value if display_value else default_value
    return default_value


def _stat_value(stats: list[Any], name: str) -> Any:
    for stat in stats:
        if not isinstance(stat, dict):
            continue
        if str(stat.get("name") or "").lower() == name.lower():
            return stat.get("value")
    return None


def _is_aiohttp_error(error: Exception) -> bool:
    return error.__class__.__module__.startswith("aiohttp.")
