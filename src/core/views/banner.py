import discord

from src.constants.cdn import CDN_SIZES
from src.constants.colors import EMBED_COLOR
from src.constants.views import DEFAULT_TIMEOUT
from src.core.views.base import TetherView


class BannerView(TetherView):
    def __init__(
        self,
        *,
        user: discord.User,
        member: discord.Member | None,
        owner_id: int,
    ) -> None:
        super().__init__(timeout=DEFAULT_TIMEOUT)
        self.user = user
        self.member = member
        self.owner_id = owner_id

        self.use_server_banner = False
        self.size = 1024

        if not member or not member.banner:
            self.server_banner_button.disabled = True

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

    def _banner_url(self) -> str:
        if self.use_server_banner and self.member and self.member.banner:
            return self.member.banner.replace(size=self.size).url

        if self.user.banner:
            return self.user.banner.replace(size=self.size).url

        return ""

    def _embed(self) -> discord.Embed:
        kind = "Server Banner" if self.use_server_banner else "Global Banner"

        embed = discord.Embed(
            title=f"{self.user} . {kind}",
            color=EMBED_COLOR,
        )
        embed.set_image(url=self._banner_url())
        return embed

    @discord.ui.button(
        label="Global Banner",
        style=discord.ButtonStyle.primary,
    )
    async def global_banner_button(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button,
    ) -> None:
        self.use_server_banner = False
        await interaction.response.edit_message(
            embed=self._embed(),
            view=self,
        )

    @discord.ui.button(
        label="Server Banner",
        style=discord.ButtonStyle.secondary,
        disabled=True,
    )
    async def server_banner_button(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button,
    ) -> None:
        self.use_server_banner = True
        await interaction.response.edit_message(
            embed=self._embed(),
            view=self,
        )

    @discord.ui.select(
        placeholder="Banner Size",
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
