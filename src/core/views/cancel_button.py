import discord

from src.core.views.base import TetherView


class CancelProgressView(TetherView):
    def __init__(self, *, timeout: float | None = None) -> None:
        super().__init__(timeout=timeout)
        self.cancelled: bool = False

    @discord.ui.button(label="Cancel", style=discord.ButtonStyle.danger)
    async def cancel(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button,
    ) -> None:
        self.cancelled = True
        await self._disable_all()
        await interaction.response.edit_message(view=self)
        self.stop()
