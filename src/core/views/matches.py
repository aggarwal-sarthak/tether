from __future__ import annotations

from typing import Any, Callable, Coroutine

import discord


class ModeSelect(discord.ui.Select):
    def __init__(self, modes: list[str], current: str) -> None:
        options = [discord.SelectOption(label=m, value=m, default=(m == current)) for m in modes]
        super().__init__(
            placeholder="Filter by mode",
            options=options,
            custom_id="mode_select",
            row=0,
        )

    async def callback(self, interaction: discord.Interaction) -> None:
        view: MatchSelectorView = self.view  # type: ignore
        await view.on_mode_change(interaction, self.values[0])


class MatchSelect(discord.ui.Select):
    def __init__(self, matches: list[dict[str, Any]], current_id: str | None) -> None:
        options = _build_match_options(matches, current_id)
        super().__init__(
            placeholder="Select a match",
            options=options or [discord.SelectOption(label="No matches", value="none")],
            disabled=not options,
            custom_id="match_select",
            row=1,
        )

    async def callback(self, interaction: discord.Interaction) -> None:
        view: MatchSelectorView = self.view  # type: ignore
        await view.on_match_change(interaction, self.values[0])


def _build_match_options(
    matches: list[dict[str, Any]],
    current_id: str | None,
) -> list[discord.SelectOption]:
    options = []
    for m in matches[:25]:  # Discord max 25 options
        meta = m.get("meta", {})
        match_id = meta.get("id", "")
        mode = meta.get("mode", "Unknown")
        map_name = meta.get("map", {}).get("name", "Unknown")
        started_at = meta.get("started_at", "")
        date_str = started_at[:10] if started_at else "Unknown date"
        label = f"{map_name} · {date_str}"
        description = mode
        options.append(
            discord.SelectOption(
                label=label[:100],
                value=match_id,
                description=description[:100],
                default=(match_id == current_id),
            )
        )
    return options


class MatchSelectorView(discord.ui.View):
    """
    Two-dropdown view: mode filter + match picker.

    Parameters
    ----------
    all_matches:
        Full list of recent matches from get_stored_matches.
    current_match_id:
        The match currently displayed.
    on_match_select:
        Async callback(interaction, match_id) called when the user picks a match.
        Should edit the original response with the new scoreboard image.
    """

    def __init__(
        self,
        all_matches: list[dict[str, Any]],
        current_match_id: str,
        on_match_select: Callable[[discord.Interaction, str], Coroutine],
    ) -> None:
        super().__init__(timeout=300)
        self._all_matches = all_matches
        self._current_id = current_match_id
        self._on_match_select = on_match_select

        self._modes = _extract_modes(all_matches)
        self._current_mode = _mode_of(all_matches, current_match_id) or self._modes[0]

        filtered = _filter_matches(all_matches, self._current_mode)

        self._mode_select = ModeSelect(self._modes, self._current_mode)
        self._match_select = MatchSelect(filtered, current_match_id)

        self.add_item(self._mode_select)
        self.add_item(self._match_select)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _rebuild_match_select(self, filtered: list[dict[str, Any]], current_id: str | None) -> None:
        self.remove_item(self._match_select)
        self._match_select = MatchSelect(filtered, current_id)
        self.add_item(self._match_select)

    # ------------------------------------------------------------------
    # Callbacks
    # ------------------------------------------------------------------

    async def on_mode_change(self, interaction: discord.Interaction, mode: str) -> None:
        self._current_mode = mode

        # Rebuild mode dropdown with new default
        self.remove_item(self._mode_select)
        self._mode_select = ModeSelect(self._modes, mode)
        self.add_item(self._mode_select)

        # Rebuild match dropdown — don't change the displayed image
        filtered = _filter_matches(self._all_matches, mode)
        self._rebuild_match_select(filtered, current_id=None)

        await interaction.response.edit_message(view=self)

    async def on_match_change(self, interaction: discord.Interaction, match_id: str) -> None:
        if match_id == "none":
            await interaction.response.defer()
            return

        self._current_id = match_id

        # Update match dropdown default
        filtered = _filter_matches(self._all_matches, self._current_mode)
        self._rebuild_match_select(filtered, match_id)

        # Defer the interaction — the callback will edit with the new image
        await interaction.response.defer()
        await self._on_match_select(interaction, match_id)

    async def on_timeout(self) -> None:
        for item in self.children:
            item.disabled = True  # type: ignore


# ------------------------------------------------------------------
# Pure helpers
# ------------------------------------------------------------------


def _extract_modes(matches: list[dict[str, Any]]) -> list[str]:
    seen: list[str] = ["All"]
    for m in matches:
        mode = m.get("meta", {}).get("mode", "Unknown")
        if mode not in seen:
            seen.append(mode)
    return seen


def _filter_matches(matches: list[dict[str, Any]], mode: str) -> list[dict[str, Any]]:
    if mode == "All":
        return matches
    return [m for m in matches if m.get("meta", {}).get("mode", "") == mode]


def _mode_of(matches: list[dict[str, Any]], match_id: str) -> str | None:
    for m in matches:
        if m.get("meta", {}).get("id") == match_id:
            return m.get("meta", {}).get("mode")
    return None
