from __future__ import annotations

import discord


class ConfirmationView(discord.ui.View):
    def __init__(
        self,
        author_id: int,
        timeout: float = 60,
    ) -> None:
        super().__init__(timeout=timeout)

        self.author_id = author_id
        self.confirmed: bool | None = None

    async def interaction_check(
        self,
        interaction: discord.Interaction,
    ) -> bool:
        return interaction.user.id == self.author_id

    async def _disable_buttons(
        self,
        interaction: discord.Interaction,
    ) -> None:
        for child in self.children:
            child.disabled = True

        await interaction.response.edit_message(
            view=self,
        )

    @discord.ui.button(
        label="Confirm",
        style=discord.ButtonStyle.success,
    )
    async def confirm(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button,
    ) -> None:
        self.confirmed = True

        await self._disable_buttons(interaction)

        self.stop()

    @discord.ui.button(
        label="Cancel",
        style=discord.ButtonStyle.danger,
    )
    async def cancel(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button,
    ) -> None:
        self.confirmed = False

        await self._disable_buttons(interaction)

        self.stop()

    async def on_timeout(self) -> None:
        for child in self.children:
            child.disabled = True
