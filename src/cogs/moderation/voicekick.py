from discord import Member
from discord.ext import commands

from src.constants.emojis import MESSAGE_EMOJIS
from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import defer_interaction, send_msg


class VoiceKick(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="voicekick",
        aliases=["vk", "vkick"],
        description="Disconnect a member from their voice channel",
        ignore_extra=False,
    )
    @require_permissions(author=["move_members"], bot=["move_members"])
    @hybrid_cooldown(1, 10)
    async def voicekick(
        self,
        ctx: commands.Context,
        member: Member,
    ) -> None:
        await defer_interaction(ctx)

        if member.voice is None or member.voice.channel is None:
            await send_msg(
                ctx,
                embed=request_embed(ctx=ctx, title="Not in Voice", description=f"{MESSAGE_EMOJIS.failed} That member is not connected to a voice channel."),
                ephemeral=True,
            )
            return

        channel = member.voice.channel
        await member.move_to(None)

        embed = request_embed(
            ctx=ctx,
            title=f"{MESSAGE_EMOJIS.success} Voice Kick",
        )
        embed.add_field(
            name="Member",
            value=f"{member.mention}",
            inline=True,
        )
        embed.add_field(
            name="Channel",
            value=f"{channel.name}",
            inline=True,
        )

        await send_msg(
            ctx,
            embed=embed,
            ephemeral=ctx.interaction is not None,
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(VoiceKick(bot))
