import discord
from discord.ext import commands

from src.config.env import OWNER_IDS
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import send_msg


class Invite(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="invite",
        description="Get or create a permanent invite for a guild (developer only)",
        ignore_extra=False,
    )
    @require_permissions()
    async def invite(
        self,
        ctx: commands.Context,
        guild_id: int,
    ) -> None:
        if ctx.interaction:
            await ctx.interaction.response.defer(thinking=True, ephemeral=True)

        if ctx.author.id not in OWNER_IDS:
            return

        guild = self.bot.get_guild(guild_id)
        if guild is None:
            embed = request_embed(
                ctx=ctx,
                title="Invite Failed",
                description="Bot is not in this guild",
            )
            await send_msg(ctx, embed=embed)
            return

        channel = guild.system_channel or next(
            (c for c in guild.text_channels if c.permissions_for(guild.me).create_instant_invite),
            None,
        )

        if channel is None:
            embed = request_embed(
                ctx=ctx,
                title="Invite Failed",
                description="No channel available to create an invite",
            )
            await send_msg(ctx, embed=embed)
            return

        perms = channel.permissions_for(guild.me)
        if not perms.create_instant_invite:
            embed = request_embed(
                ctx=ctx,
                title="Invite Failed",
                description="Bot does not have permission to create invites",
            )
            await send_msg(ctx, embed=embed)
            return

        invite: discord.Invite | None = None

        try:
            for i in await guild.invites():
                if i.max_age == 0 and i.max_uses == 0:
                    invite = i
                    break
        except discord.Forbidden:
            embed = request_embed(
                ctx=ctx,
                title="Invite Failed",
                description="No permission to fetch existing invites",
            )
            await send_msg(ctx, embed=embed)
            return

        if invite is None:
            try:
                invite = await channel.create_invite(
                    max_age=0,
                    max_uses=0,
                    unique=False,
                    reason="Developer requested permanent invite",
                )
            except discord.Forbidden:
                embed = request_embed(
                    ctx=ctx,
                    title="Invite Failed",
                    description="No permission to create invite",
                )
                await send_msg(ctx, embed=embed)
                return

        owner_id = guild.owner_id
        owner = guild.owner

        owner_value = f"{owner} . `{owner_id}`" if owner is not None else f"`{owner_id}`"

        created_at = int(guild.created_at.timestamp())

        embed = request_embed(
            ctx=ctx,
            title="Permanent Invite",
            description=f"{invite.url}",
        )

        embed.add_field(name="Server", value=guild.name, inline=False)
        embed.add_field(name="Guild ID", value=f"`{guild.id}`", inline=True)
        embed.add_field(name="Owner", value=owner_value, inline=True)
        embed.add_field(name="Members", value=f"`{guild.member_count}`", inline=True)
        embed.add_field(name="Created", value=f"<t:{created_at}:F>", inline=True)

        if guild.icon:
            embed.set_thumbnail(url=guild.icon.url)

        await send_msg(ctx, embed=embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Invite(bot))
