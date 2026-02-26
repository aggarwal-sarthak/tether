from __future__ import annotations

from contextlib import suppress
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Any, Optional

from discord import (
    ButtonStyle,
    CategoryChannel,
    ChannelType,
    Colour,
    Embed,
    ForumChannel,
    HTTPException,
    Interaction,
    SelectOption,
    StageChannel,
    TextStyle,
)
from discord.ext import commands
from discord.ui import (
    Button,
    ChannelSelect,
    Item,
    Modal,
    Select,
    TextInput,
    View,
    button,
    select,
)

if TYPE_CHECKING:
    from collections.abc import Callable

from src.constants.emojis import MESSAGE_EMOJIS
from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import send_msg


class ChannelSelectPrompt(View):
    def __init__(self, placeholder: str, ephemeral: bool = False, max_values: int = 1) -> None:
        super().__init__()
        self.values = None
        self.ephemeral = ephemeral
        self.children[0].placeholder = placeholder
        self.children[0].max_values = max_values

    @select(
        cls=ChannelSelect,
        channel_types=[
            ChannelType.text,
            ChannelType.private_thread,
            ChannelType.public_thread,
            ChannelType.news,
        ],
    )
    async def callback(self, interaction: Interaction, select: ChannelSelect) -> None:
        await interaction.response.defer(ephemeral=self.ephemeral)
        if self.ephemeral:
            await interaction.delete_original_response()
        else:
            with suppress(Exception):
                await interaction.message.delete()
        self.values = [interaction.guild.get_channel(i.id) for i in select.values]
        self.stop()


class SelectPrompt(View):
    def __init__(
        self,
        placeholder: str,
        options: list[SelectOption],
        max_values: int = 1,
        ephemeral: bool = False,
    ) -> None:
        super().__init__()
        self.children[0].placeholder = placeholder
        self.children[0].max_values = max_values
        self.children[0].options = options
        self.values = None
        self.ephemeral = ephemeral

    @select()
    async def select_callback(self, interaction: Interaction, select: Select) -> None:
        await interaction.response.defer(ephemeral=self.ephemeral)
        if self.ephemeral:
            await interaction.delete_original_response()
        else:
            with suppress(Exception):
                await interaction.message.delete()
        self.values = select.values
        self.stop()


class ModalInput(Modal):
    def __init__(
        self,
        *,
        title: str,
        timeout: Optional[float] = None,
        custom_id: str = "modal_input",
        ephemeral: bool = False,
    ) -> None:
        super().__init__(title=title, timeout=timeout, custom_id=custom_id)
        self.ephemeral = ephemeral

    async def on_submit(self, interaction: Interaction) -> None:
        with suppress(Exception):
            await interaction.response.defer(ephemeral=self.ephemeral)


class CreatorMethods:
    def __init__(self, embed: Embed, author_id: int) -> None:
        self.embed = embed
        self.author_id = author_id
        self._content: str | None = None
        self.callbacks: dict[str, Callable] = {
            "author": self.edit_author,
            "message": self.edit_message,
            "thumbnail": self.edit_thumbnail,
            "image": self.edit_image,
            "footer": self.edit_footer,
            "color": self.edit_colour,
            "addfield": self.add_field,
            "removefield": self.remove_field,
            "timestamp": self.toggle_timestamp,
            "content": self.edit_content,
        }

    def _check_user(self, interaction: Interaction) -> bool:
        return interaction.user.id == self.author_id

    async def edit_author(self, interaction: Interaction) -> None:
        modal = ModalInput(title="Edit Embed Author")
        modal.add_item(
            TextInput(
                label="Author Name",
                max_length=100,
                default=self.embed.author.name,
                placeholder="Author name to display in the embed",
                required=False,
            )
        )
        modal.add_item(
            TextInput(
                label="Author Icon URL",
                default=self.embed.author.icon_url,
                placeholder="Author icon URL",
                required=False,
            )
        )
        modal.add_item(
            TextInput(
                label="Author URL",
                default=self.embed.author.url,
                placeholder="URL to set as the embed's author link",
                required=False,
            )
        )
        await interaction.response.send_modal(modal)
        await modal.wait()
        try:
            self.embed.set_author(
                name=str(modal.children[0]),
                icon_url=str(modal.children[1]),
                url=str(modal.children[2]),
            )
        except HTTPException:
            self.embed.set_author(name=str(modal.children[0]))

    async def edit_message(self, interaction: Interaction) -> None:
        modal = ModalInput(title="Edit Embed Message")
        modal.add_item(
            TextInput(
                label="Embed Title",
                max_length=256,
                default=self.embed.title,
                placeholder="Title to display in the embed",
                required=False,
            )
        )
        modal.add_item(
            TextInput(
                label="Embed Description",
                default=self.embed.description,
                placeholder="Description to display in the embed",
                style=TextStyle.paragraph,
                required=False,
                max_length=4000,
            )
        )
        await interaction.response.send_modal(modal)
        await modal.wait()
        self.embed.title = str(modal.children[0]) or None
        self.embed.description = str(modal.children[1]) or None

    async def edit_thumbnail(self, interaction: Interaction) -> None:
        modal = ModalInput(title="Edit Embed Thumbnail")
        modal.add_item(
            TextInput(
                label="Thumbnail URL",
                default=self.embed.thumbnail.url,
                placeholder="Thumbnail image URL",
                required=False,
            )
        )
        await interaction.response.send_modal(modal)
        await modal.wait()
        self.embed.set_thumbnail(url=str(modal.children[0]) or None)

    async def edit_image(self, interaction: Interaction) -> None:
        modal = ModalInput(title="Edit Embed Image")
        modal.add_item(
            TextInput(
                label="Image URL",
                default=self.embed.image.url,
                placeholder="Large image URL (bottom of embed)",
                required=False,
            )
        )
        await interaction.response.send_modal(modal)
        await modal.wait()
        self.embed.set_image(url=str(modal.children[0]) or None)

    async def edit_footer(self, interaction: Interaction) -> None:
        modal = ModalInput(title="Edit Embed Footer")
        modal.add_item(
            TextInput(
                label="Footer Text",
                max_length=2048,
                required=False,
                default=self.embed.footer.text,
                placeholder="Text to display in the embed footer",
            )
        )
        modal.add_item(
            TextInput(
                label="Footer Icon URL",
                required=False,
                default=self.embed.footer.icon_url,
                placeholder="Icon URL for the embed footer",
            )
        )
        await interaction.response.send_modal(modal)
        await modal.wait()
        try:
            self.embed.set_footer(
                text=str(modal.children[0]),
                icon_url=str(modal.children[1]),
            )
        except HTTPException:
            self.embed.set_footer(text=str(modal.children[0]))

    async def edit_colour(self, interaction: Interaction) -> None:
        modal = ModalInput(title="Edit Embed Colour")
        modal.add_item(
            TextInput(
                label="Embed Colour",
                placeholder="Hex code, e.g. #FF0000",
                max_length=7,
            )
        )
        await interaction.response.send_modal(modal)
        await modal.wait()
        try:
            self.embed.color = Colour.from_str(str(modal.children[0]))
        except Exception:
            await interaction.followup.send(f"{MESSAGE_EMOJIS.failed} | Invalid hex code. Use format `#FF0000`.", ephemeral=True)

    async def add_field(self, interaction: Interaction) -> None:
        if len(self.embed.fields) >= 25:
            return await interaction.response.send_message(f"{MESSAGE_EMOJIS.failed} | Cannot add more than 25 fields.", ephemeral=True)
        modal = ModalInput(title="Add Field")
        modal.add_item(
            TextInput(
                label="Field Name",
                placeholder="Field name",
                max_length=256,
            ),
        )
        modal.add_item(
            TextInput(
                label="Field Value",
                max_length=1024,
                style=TextStyle.paragraph,
            ),
        )
        modal.add_item(
            TextInput(
                label="Inline? (yes / no)",
                default="no",
                max_length=3,
            ),
        )
        await interaction.response.send_modal(modal)
        await modal.wait()
        inline = str(modal.children[2]).strip().lower() in ("yes", "y", "true")
        self.embed.add_field(
            name=str(modal.children[0]),
            value=str(modal.children[1]),
            inline=inline,
        )
        return None

    async def edit_content(self, interaction: Interaction) -> None:
        modal = ModalInput(title="Edit Message Content")
        modal.add_item(
            TextInput(
                label="Message Content",
                placeholder="Text to send above the embed",
                style=TextStyle.paragraph,
                required=False,
                max_length=2000,
                default=self._content or "",
            )
        )
        await interaction.response.send_modal(modal)
        await modal.wait()
        self._content = str(modal.children[0]).strip() or None

    async def toggle_timestamp(self, interaction: Interaction) -> None:
        if self.embed.timestamp is None:
            self.embed.timestamp = datetime.now(timezone.utc)
        else:
            self.embed.timestamp = None
        await interaction.response.defer()

    async def remove_field(self, interaction: Interaction) -> None:
        if not self.embed.fields:
            return await interaction.response.send_message(f"{MESSAGE_EMOJIS.failed} | No fields to remove.", ephemeral=True)
        options = [
            SelectOption(
                label=str(f.name)[:100],
                value=str(i),
            )
            for i, f in enumerate(self.embed.fields)
        ]
        prompt = SelectPrompt(
            placeholder="Select a field to remove...",
            options=options,
            max_values=len(options),
            ephemeral=True,
        )
        await interaction.response.send_message(view=prompt, ephemeral=True)
        await prompt.wait()
        if prompt.values:
            for idx in sorted((int(v) for v in prompt.values), reverse=True):
                self.embed.remove_field(idx)
        return None


class EmbedCreator(View):
    def __init__(self, *, author_id: int, ctx: commands.Context, timeout: float = 300) -> None:
        super().__init__(timeout=timeout)
        self.author_id = author_id
        self.embed = self._default_embed(ctx)
        self._methods = CreatorMethods(self.embed, author_id)

        self.children[0].options = [
            SelectOption(label="Edit Author", description="Author name, icon & URL", value="author"),
            SelectOption(label="Edit Title & Description", description="Main embed text", value="message"),
            SelectOption(label="Edit Thumbnail", description="Small top-right image", value="thumbnail"),
            SelectOption(label="Edit Image", description="Large bottom image", value="image"),
            SelectOption(label="Edit Footer", description="Footer text & icon", value="footer"),
            SelectOption(label="Edit Color", description="Embed accent colour", value="color"),
            SelectOption(label="Add Field", description="Add an embed field", value="addfield"),
            SelectOption(label="Remove Field", description="Remove an embed field", value="removefield"),
            SelectOption(label="Toggle Timestamp", description="Enable or disable the embed timestamp", value="timestamp"),
            SelectOption(label="Edit Message Content", description="Text sent above the embed", value="content"),
        ]

    @staticmethod
    def _default_embed(ctx: commands.Context) -> Embed:
        embed = request_embed(ctx=ctx, title=None)
        embed.description = "_ _"
        return embed

    async def interaction_check(self, interaction: Interaction) -> bool:
        if interaction.user.id != self.author_id:
            await interaction.response.send_message(f"{MESSAGE_EMOJIS.failed} | This builder isn't yours.", ephemeral=True)
            return False
        return True

    async def update_embed(self, interaction: Interaction) -> None:
        with suppress(Exception):
            await interaction.message.edit(content=self._methods._content or None, embed=self.embed, view=self)

    async def on_error(self, interaction: Interaction, error: Exception, item: Item[Any]) -> None:
        if isinstance(error, HTTPException) and error.code == 50035:
            self.embed.description = "_ _"
            await self.update_embed(interaction)

    @select(placeholder="Edit a section…", row=0)
    async def edit_select(self, interaction: Interaction, select: Select) -> None:
        await self._methods.callbacks[select.values[0]](interaction)
        await self.update_embed(interaction)

    @button(label="Send", style=ButtonStyle.blurple, row=1)
    async def send_callback(self, interaction: Interaction, button: Button) -> None:
        prompt = ChannelSelectPrompt("Select a channel to send this embed…", ephemeral=True)
        await interaction.response.send_message(view=prompt, ephemeral=True)
        await prompt.wait()
        if prompt.values:
            ch = prompt.values[0]
            if not isinstance(ch, (StageChannel, ForumChannel, CategoryChannel)):
                await ch.send(content=self._methods._content, embed=self.embed)
                with suppress(Exception):
                    await interaction.message.delete()

    @button(label="Cancel", style=ButtonStyle.red, row=1)
    async def cancel_callback(self, interaction: Interaction, button: Button) -> None:
        with suppress(Exception):
            await interaction.message.delete()
        self.stop()


class Announce(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="announce",
        description="Create and send a customizable announcement embed",
        aliases=["embed", "ann"],
        ignore_extra=False,
    )
    @require_permissions(author=["manage_messages"])
    @hybrid_cooldown(1, 60)
    async def announce(self, ctx: commands.Context) -> None:
        if ctx.interaction:
            await ctx.interaction.response.defer(thinking=True, ephemeral=True)

        view = EmbedCreator(author_id=ctx.author.id, ctx=ctx)

        await send_msg(ctx, embed=view.embed, view=view, ephemeral=ctx.interaction is not None)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Announce(bot))
