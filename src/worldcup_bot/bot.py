from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import aiohttp
import discord
from discord import app_commands

from .config import BotConfig, load_config
from .espn import ESPNClient, Match
from .formatting import format_next_matches, format_standings, split_discord_messages
from .notifications import build_notifications
from .state import BotState


LOGGER = logging.getLogger("worldcup_bot")


class WorldCupBot(discord.Client):
    def __init__(self, config: BotConfig) -> None:
        intents = discord.Intents.default()
        super().__init__(intents=intents)
        self.tree = app_commands.CommandTree(self)
        self._config = config
        self._state = BotState.load(config.state_file)
        self._http_session: aiohttp.ClientSession | None = None
        self._espn_client: ESPNClient | None = None
        self._poll_task: asyncio.Task[None] | None = None
        self._channel: discord.abc.Messageable | None = None
        self._commands_synced = False
        self._timezone = _load_timezone(config.timezone_name)
        self._register_commands()

    async def setup_hook(self) -> None:
        timeout = aiohttp.ClientTimeout(total=20)
        self._http_session = aiohttp.ClientSession(timeout=timeout)
        self._espn_client = ESPNClient(self._http_session, self._config.espn_league_slug)
        self._poll_task = asyncio.create_task(self._poll_loop(), name="worldcup-scoreboard-poller")

    async def close(self) -> None:
        if self._poll_task is not None:
            self._poll_task.cancel()
            try:
                await self._poll_task
            except asyncio.CancelledError:
                pass
        if self._http_session is not None:
            await self._http_session.close()
        await super().close()

    async def on_ready(self) -> None:
        LOGGER.info("Logged in as %s", self.user)
        self._channel = await self._resolve_channel()
        LOGGER.info("Resolved notification channel: %s", self._channel)
        await self._sync_commands_once()

    async def _resolve_channel(self) -> discord.abc.Messageable:
        channel = self.get_channel(self._config.discord_channel_id)
        if channel is None:
            channel = await self.fetch_channel(self._config.discord_channel_id)
        if not hasattr(channel, "send"):
            raise RuntimeError("DISCORD_CHANNEL_ID does not point to a sendable channel.")
        return channel

    async def _poll_loop(self) -> None:
        await self.wait_until_ready()
        while not self.is_closed():
            try:
                await self._poll_once()
            except asyncio.CancelledError:
                raise
            except Exception:
                LOGGER.exception("Polling failed")
            await asyncio.sleep(self._config.poll_seconds)

    async def _poll_once(self) -> None:
        if self._espn_client is None:
            raise RuntimeError("ESPN client is not initialized.")
        if self._channel is None:
            self._channel = await self._resolve_channel()

        now = datetime.now(self._timezone)
        start_date = now - timedelta(days=self._config.lookback_days)
        end_date = now + timedelta(days=self._config.lookahead_days)
        matches = await self._espn_client.fetch_matches(start_date, end_date)
        filtered_matches = _filter_matches(matches, self._config.team_filters)
        notifications = build_notifications(
            filtered_matches,
            self._state,
            announce_catch_up=self._config.announce_catch_up,
        )

        for notification in notifications:
            await self._channel.send(notification.message)

        self._state.save(self._config.state_file)

    def _register_commands(self) -> None:
        @self.tree.command(name="standings", description="全グループの順位を表示します")
        async def standings_command(interaction: discord.Interaction) -> None:
            await interaction.response.defer(thinking=True)
            try:
                espn_client = self._require_espn_client()
                standings = await espn_client.fetch_standings(self._config.espn_season)
                message = format_standings(standings)
                await _send_interaction_chunks(interaction, split_discord_messages(message))
            except Exception:
                LOGGER.exception("Standings command failed")
                await _send_interaction_chunks(interaction, ["順位情報の取得に失敗しました。時間を置いてもう一度試してください。"])

        @self.tree.command(name="next", description="次の試合を表示します")
        @app_commands.describe(count="表示する試合数。1から25の範囲で指定できます。")
        async def next_matches_command(interaction: discord.Interaction, count: int = 8) -> None:
            await interaction.response.defer(thinking=True)
            try:
                limited_count = max(1, min(count, 25))
                now = datetime.now(self._timezone)
                espn_client = self._require_espn_client()
                matches = await espn_client.fetch_matches(now, now + timedelta(days=30))
                message = format_next_matches(matches, self._timezone, limited_count, current_time=now)
                await _send_interaction_chunks(interaction, split_discord_messages(message))
            except Exception:
                LOGGER.exception("Next matches command failed")
                await _send_interaction_chunks(interaction, ["次の試合情報の取得に失敗しました。時間を置いてもう一度試してください。"])

    async def _sync_commands_once(self) -> None:
        if self._commands_synced:
            return

        try:
            guild = getattr(self._channel, "guild", None)
            if guild is not None:
                guild_object = discord.Object(id=guild.id)
                self.tree.copy_global_to(guild=guild_object)
                synced_commands = await self.tree.sync(guild=guild_object)
                LOGGER.info("Synced %s slash commands to guild %s", len(synced_commands), guild.id)
            else:
                synced_commands = await self.tree.sync()
                LOGGER.info("Synced %s global slash commands", len(synced_commands))
            self._commands_synced = True
        except discord.Forbidden:
            LOGGER.exception("Failed to sync slash commands. Re-invite the bot with the applications.commands scope.")
        except discord.HTTPException:
            LOGGER.exception("Failed to sync slash commands due to a Discord HTTP error.")

    def _require_espn_client(self) -> ESPNClient:
        if self._espn_client is None:
            raise RuntimeError("ESPN client is not initialized.")
        return self._espn_client


def run() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    config = load_config()
    client = WorldCupBot(config)
    client.run(config.discord_token)


def _filter_matches(matches: list[Match], team_filters: tuple[str, ...]) -> list[Match]:
    if not team_filters:
        return matches

    filtered_matches: list[Match] = []
    for match in matches:
        searchable_values = {
            match.home_team.display_name.lower(),
            match.home_team.abbreviation.lower(),
            match.away_team.display_name.lower(),
            match.away_team.abbreviation.lower(),
        }
        if any(team_filter in value for team_filter in team_filters for value in searchable_values):
            filtered_matches.append(match)
    return filtered_matches


def _load_timezone(timezone_name: str) -> ZoneInfo:
    try:
        return ZoneInfo(timezone_name)
    except ZoneInfoNotFoundError as error:
        raise ValueError(f"Unknown TIMEZONE: {timezone_name}") from error


async def _send_interaction_chunks(interaction: discord.Interaction, chunks: list[str]) -> None:
    messages = chunks if chunks else ["表示する情報がありません。"]
    for message in messages:
        await interaction.followup.send(message)
