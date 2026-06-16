import discord
from discord.ext import commands

from src.constants.emojis import MESSAGE_EMOJIS
from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import defer_interaction, send_msg
from src.core.views.steal import EMOJI_REGEX, StealView


async def fetch_emoji_bytes(
    bot: commands.Bot,
    *,
    emoji_id: int,
    animated: bool,
) -> bytes:
    import aiohttp

    ext = "gif" if animated else "png"
    url = f"https://cdn.discordapp.com/emojis/{emoji_id}.{ext}"

    async with aiohttp.ClientSession() as session, session.get(url) as resp:
        if resp.status != 200:
            raise commands.BadArgument("Failed to fetch emoji from CDN")
        return await resp.read()


def emoji_slots_available(guild: discord.Guild, animated: bool) -> bool:
    limit = guild.emoji_limit
    emojis = guild.emojis

    if animated:
        return sum(e.animated for e in emojis) < limit

    return sum(not e.animated for e in emojis) < limit


class Steal(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="steal",
        aliases=["import", "copy", "grab", "add"],
        description="Steal an emoji or sticker",
        ignore_extra=False,
    )
    @require_permissions(
        author=["manage_emojis_and_stickers"],
        bot=["manage_emojis_and_stickers"],
    )
    @hybrid_cooldown(1, 15)
    async def steal(
        self,
        ctx: commands.Context,
        target: str | None = None,
        *,
        name: str | None = None,
    ) -> None:
        await defer_interaction(ctx)

        guild = ctx.guild
        if guild is None:
            return

        image: bytes
        final_name: str
        is_animated = False
        source: str
        sticker_description: str | None = None

        if target:
            match = EMOJI_REGEX.match(target)
            if not match:
                raise commands.BadArgument("Invalid emoji format")

            animated, emoji_name, emoji_id = match.groups()

            image = await fetch_emoji_bytes(
                self.bot,
                emoji_id=int(emoji_id),
                animated=bool(animated),
            )

            final_name = name or emoji_name
            is_animated = bool(animated)
            source = "emoji"

        else:
            ref = ctx.message.reference
            if not ref or not isinstance(ref.resolved, discord.Message):
                raise commands.BadArgument("Reply to a message containing an emoji or sticker")

            message = ref.resolved

            if message.stickers:
                sticker = message.stickers[0]

                if sticker.format is discord.StickerFormatType.lottie:
                    raise commands.BadArgument("Lottie stickers cannot be stolen")

                image = await sticker.read()
                final_name = name or sticker.name
                source = "sticker"
                sticker_description = None

            else:
                matches = EMOJI_REGEX.findall(message.content)
                if not matches:
                    raise commands.BadArgument("No emoji or sticker found")

                animated, emoji_name, emoji_id = matches[0]

                image = await fetch_emoji_bytes(
                    self.bot,
                    emoji_id=int(emoji_id),
                    animated=bool(animated),
                )

                final_name = name or emoji_name
                is_animated = bool(animated)
                source = "emoji"

        emoji_available = emoji_slots_available(guild, is_animated)
        sticker_available = len(guild.stickers) < guild.sticker_limit

        embed = request_embed(
            ctx=ctx,
            title="Steal Asset",
        )
        embed.description = "Choose how you want to add this asset."

        if not emoji_available:
            embed.add_field(
                name="Emoji Slots Full",
                value=f"{MESSAGE_EMOJIS.failed} No available emoji slots in this server.",
                inline=False,
            )

        if not sticker_available:
            embed.add_field(
                name="Sticker Slots Full",
                value=f"{MESSAGE_EMOJIS.failed} No available sticker slots in this server.",
                inline=False,
            )

        view = StealView(
            ctx=ctx,
            image=image,
            name=final_name,
            is_animated=is_animated,
            source=source,
            sticker_description=sticker_description,
            emoji_available=emoji_available,
            sticker_available=sticker_available,
        )

        await send_msg(
            ctx,
            embed=embed,
            view=view,
            ephemeral=ctx.interaction is not None,
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Steal(bot))
