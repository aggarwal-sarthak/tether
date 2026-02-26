from discord.ext import commands

from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import send_msg


class VoiceUnmute(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="voiceunmute",
        description="Remove the server mute from one or more members in voice channels",
        ignore_extra=False,
    )
    @require_permissions(author=["mute_members"], bot=["mute_members"])
    @hybrid_cooldown(1, 10)
    async def voiceunmute(
        self,
        ctx: commands.Context,
        members: commands.Greedy[commands.MemberConverter],
        *,
        reason: str | None = None,
    ) -> None:
        if ctx.interaction:
            await ctx.interaction.response.defer(thinking=True, ephemeral=True)

        if ctx.guild is None:
            return

        if not members:
            embed = request_embed(ctx=ctx, title="No Members Provided")
            embed.add_field(
                name="Error",
                value="Please provide at least one member to voice unmute.",
                inline=False,
            )
            await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
            return

        unmuted: list[str] = []
        skipped: list[str] = []

        for member in members:
            if member.voice is None:
                skipped.append(f"{member} (`{member.id}`)")
                continue
            await member.edit(mute=False, reason=reason)
            unmuted.append(f"{member} (`{member.id}`)")

        embed = request_embed(ctx=ctx, title="Member(s) Voice Unmuted")
        embed.add_field(
            name="Moderator",
            value=f"{ctx.author} (`{ctx.author.id}`)",
            inline=False,
        )
        embed.add_field(
            name="Reason",
            value=reason or "No reason provided.",
            inline=False,
        )
        if unmuted:
            embed.add_field(
                name=f"Unmuted ({len(unmuted)})",
                value="\n".join(unmuted),
                inline=False,
            )
        if skipped:
            embed.add_field(
                name=f"Skipped — Not in Voice ({len(skipped)})",
                value="\n".join(skipped),
                inline=False,
            )

        await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(VoiceUnmute(bot))
