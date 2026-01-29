import discord

from src.constants.colors import EMBED_COLOR

CDN_SIZES = [64, 128, 256, 512, 1024, 2048, 4096]


class AvatarView(discord.ui.View):
    def __init__(
        self,
        target: discord.User | discord.Member,
        owner_id: int,
    ) -> None:
        super().__init__(timeout=60)
        self.target = target
        self.owner_id = owner_id

        self.use_server_avatar = False
        self.size = 1024

        if isinstance(target, discord.Member) and target.guild_avatar:
            self.server_avatar_button.disabled = False
        else:
            self.server_avatar_button.disabled = True

    async def interaction_check(
        self,
        interaction: discord.Interaction,
    ) -> bool:
        if interaction.user.id != self.owner_id:
            await interaction.response.send_message(
                "This interaction is not for you.",
                ephemeral=True,
            )
            return False

        return True

    async def on_timeout(self) -> None:
        for item in self.children:
            item.disabled = True

        if self.message:
            await self.message.edit(view=self)

    def _avatar_url(self) -> str:
        if self.use_server_avatar and isinstance(self.target, discord.Member):
            return self.target.guild_avatar.replace(size=self.size).url

        return self.target.display_avatar.replace(size=self.size).url

    def _embed(self) -> discord.Embed:
        kind = "Server Avatar" if self.use_server_avatar else "Global Avatar"

        embed = discord.Embed(
            title=f"{self.target} . {kind}",
            color=EMBED_COLOR,
        )
        embed.set_image(url=self._avatar_url())
        return embed

    @discord.ui.button(
        label="Global Avatar",
        style=discord.ButtonStyle.primary,
    )
    async def global_avatar_button(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button,
    ) -> None:
        self.use_server_avatar = False
        await interaction.response.edit_message(
            embed=self._embed(),
            view=self,
        )

    @discord.ui.button(
        label="Server Avatar",
        style=discord.ButtonStyle.secondary,
        disabled=True,
    )
    async def server_avatar_button(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button,
    ) -> None:
        self.use_server_avatar = True
        await interaction.response.edit_message(
            embed=self._embed(),
            view=self,
        )

    @discord.ui.select(
        placeholder="Avatar Size",
        options=[discord.SelectOption(label=f"{size}px", value=str(size)) for size in CDN_SIZES],
    )
    async def size_select(
        self,
        interaction: discord.Interaction,
        select: discord.ui.Select,
    ) -> None:
        self.size = int(select.values[0])
        await interaction.response.edit_message(
            embed=self._embed(),
            view=self,
        )
