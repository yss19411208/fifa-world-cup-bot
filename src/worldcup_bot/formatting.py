from __future__ import annotations

from datetime import datetime, tzinfo

from .espn import Match, MatchStatus, ScoringPlay, StandingGroup
from .localization import localized_country_name, localized_group_name, localized_team_name


def match_title(match: Match) -> str:
    return f"{localized_team_name(match.home_team)} vs {localized_team_name(match.away_team)}"


def current_score(match: Match) -> str:
    return _score_line(match, match.home_team.score, match.away_team.score)


def goal_score(match: Match, scoring_play: ScoringPlay) -> str:
    return _score_line(match, scoring_play.home_score_after, scoring_play.away_score_after)


def phase_label(status: MatchStatus) -> str:
    status_name = status.name.upper()
    description = status.description.lower()
    detail = status.detail or status.short_detail

    if "HALFTIME" in status_name or "half time" in description or description == "halftime":
        return "ハーフタイム"
    if "FULL_TIME" in status_name or status.completed:
        return "試合終了"
    if "FIRST_HALF" in status_name or (status.state == "in" and status.period == 1):
        return "前半"
    if "SECOND_HALF" in status_name or (status.state == "in" and status.period == 2):
        return "後半"
    if status.period == 3 and status.state == "in":
        return "延長前半"
    if status.period == 4 and status.state == "in":
        return "延長後半"
    if "PENALTY" in status_name or "penalties" in description:
        return "PK戦"
    if detail:
        return detail
    if status.state == "pre":
        return "試合前"
    if status.state == "in":
        return "試合中"
    if status.state == "post":
        return "試合後"
    return "状況不明"


def phase_key(status: MatchStatus) -> str:
    status_name = status.name.upper()
    label = phase_label(status)
    if "FIRST_HALF" in status_name or label == "前半":
        return "first_half"
    if "HALFTIME" in status_name or label == "ハーフタイム":
        return "halftime"
    if "SECOND_HALF" in status_name or label == "後半":
        return "second_half"
    if label == "延長前半":
        return "extra_first_half"
    if label == "延長後半":
        return "extra_second_half"
    if label == "PK戦":
        return "penalties"
    if "FULL_TIME" in status_name or status.completed or label == "試合終了":
        return "full_time"
    return f"status:{status.state}:{status.period}:{status_name}:{status.detail}"


def format_kickoff(match: Match) -> str:
    return "\n".join(
        [
            "【キックオフ】",
            match_title(match),
            f"{phase_label(match.status)} {match.status.display_clock} / {current_score(match)}".strip(),
        ]
    )


def format_goal(match: Match, scoring_play: ScoringPlay) -> str:
    goal_type_parts: list[str] = []
    if scoring_play.own_goal:
        goal_type_parts.append("オウンゴール")
    if scoring_play.penalty_kick:
        goal_type_parts.append("PK")
    if scoring_play.shootout:
        goal_type_parts.append("PK戦")

    goal_type = f" ({', '.join(goal_type_parts)})" if goal_type_parts else ""
    minute = scoring_play.clock_display or "時刻不明"
    return "\n".join(
        [
            f"【ゴール{goal_type}】",
            goal_score(match, scoring_play),
            f"{minute} {localized_country_name(scoring_play.scoring_team_name)}: {scoring_play.scorer_name}",
            f"状況: {phase_label(match.status)} {match.status.display_clock}".strip(),
        ]
    )


def format_phase_change(match: Match) -> str:
    label = phase_label(match.status)
    return "\n".join(
        [
            f"【{label}】",
            current_score(match),
            f"状況: {match.status.detail or match.status.display_clock or label}",
        ]
    )


def format_standings(groups: list[StandingGroup]) -> str:
    if not groups:
        return "順位情報が取得できませんでした。"

    lines = ["【全グループ順位】", "表記: 順位 チーム 勝点 試合 勝-分-敗 得失点 得点/失点"]
    for group in groups:
        lines.append("")
        lines.append(localized_group_name(group.name))
        for team in group.teams:
            note_suffix = " *" if team.note else ""
            lines.append(
                f"{team.rank}. {localized_country_name(team.display_name)}{note_suffix} "
                f"{team.points}pt {team.played}試合 "
                f"{team.wins}-{team.draws}-{team.losses} "
                f"GD {team.goal_difference} GF/GA {team.goals_for}/{team.goals_against}"
            )
    lines.append("")
    lines.append("* ESPN上で勝ち上がり注記があるチーム")
    return "\n".join(lines)


def format_next_matches(
    matches: list[Match],
    display_timezone: tzinfo,
    limit: int,
    current_time: datetime | None = None,
) -> str:
    reference_time = current_time or datetime.now(display_timezone)
    upcoming_matches = [
        match
        for match in matches
        if match.status.state == "pre" and match.start_time_utc >= reference_time.astimezone(match.start_time_utc.tzinfo)
    ]
    upcoming_matches.sort(key=lambda match: match.start_time_utc)
    selected_matches = upcoming_matches[:limit]

    if not selected_matches:
        return "今後の試合はESPNから取得できませんでした。"

    lines = [f"【次の試合】直近{len(selected_matches)}試合"]
    for index, match in enumerate(selected_matches, start=1):
        local_start_time = match.start_time_utc.astimezone(display_timezone)
        lines.append(
            f"{index}. {local_start_time:%m/%d %H:%M} "
            f"{localized_team_name(match.home_team)} vs {localized_team_name(match.away_team)}"
        )
    return "\n".join(lines)


def split_discord_messages(message: str, max_length: int = 1900) -> list[str]:
    if len(message) <= max_length:
        return [message]

    chunks: list[str] = []
    current_lines: list[str] = []
    current_length = 0
    for line in message.splitlines():
        line_length = len(line) + 1
        if current_lines and current_length + line_length > max_length:
            chunks.append("\n".join(current_lines))
            current_lines = []
            current_length = 0
        if line_length > max_length:
            chunks.extend(_split_long_line(line, max_length))
            continue
        current_lines.append(line)
        current_length += line_length

    if current_lines:
        chunks.append("\n".join(current_lines))
    return chunks


def _score_line(match: Match, home_score: int, away_score: int) -> str:
    return f"{localized_team_name(match.home_team)} {home_score}-{away_score} {localized_team_name(match.away_team)}"


def _split_long_line(line: str, max_length: int) -> list[str]:
    return [line[start_index : start_index + max_length] for start_index in range(0, len(line), max_length)]
