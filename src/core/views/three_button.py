import discord


class ThreeButtonView(discord.ui.View):
    def __init__(
        self,
        *,
        author_id: int,
        primary: str,
        secondary: str,
        cancel: str,
        timeout: float = 30.0,
    ) -> None:
        super().__init__(timeout=timeout)
        self.value: str | None = None

        self.author_id = author_id

        self._primary_label = primary
        self._secondary_label = secondary
        self._cancel_label = cancel

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.author_id:
            await interaction.response.send_message(
                "You cannot interact with this button.",
                ephemeral=True,
            )
            return False
        return True

    async def _disable_all(self) -> None:
        for item in self.children:
            item.disabled = True

    @discord.ui.button(style=discord.ButtonStyle.success)
    async def primary_button(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button,
    ) -> None:
        self.value = "primary"
        await self._disable_all()
        await interaction.response.edit_message(view=self)
        self.stop()

    @discord.ui.button(style=discord.ButtonStyle.secondary)
    async def secondary_button(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button,
    ) -> None:
        self.value = "secondary"
        await self._disable_all()
        await interaction.response.edit_message(view=self)
        self.stop()

    @discord.ui.button(style=discord.ButtonStyle.danger)
    async def cancel_button(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button,
    ) -> None:
        self.value = "cancel"
        await self._disable_all()
        await interaction.response.edit_message(view=self)
        self.stop()

    def _init_labels(self) -> None:
        self.primary_button.label = self._primary_label
        self.secondary_button.label = self._secondary_label
        self.cancel_button.label = self._cancel_label

    async def on_timeout(self) -> None:
        await self._disable_all()

    def start(self) -> "ThreeButtonView":
        self._init_labels()
        return self
