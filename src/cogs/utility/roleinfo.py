import discord
from discord.ext import commands

from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import send_msg


class RoleInfo(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="roleinfo",
        aliases=["rinfo"],
        description="Show information about a role",
    )
    # @commands.guild_only()
    # @commands.cooldown(1, 10, type=commands.BucketType.user)
    # @app_commands.checks.cooldown(1, 10)
    # @app_commands.guild_only()
    @require_permissions()
    @hybrid_cooldown(1, 10)
    async def roleinfo(
        self,
        ctx: commands.Context,
        role: discord.Role | None = None,
    ) -> None:
        role = role or ctx.author.top_role

        perms = [name.replace("_", " ").title() for name, value in role.permissions if value]

        embed = request_embed(
            ctx=ctx,
            title="Role Info",
        )

        embed.add_field(
            name="Name",
            value=role.name,
            inline=True,
        )
        embed.add_field(
            name="ID",
            value=str(role.id),
            inline=True,
        )
        embed.add_field(
            name="Members",
            value=str(len(role.members)),
            inline=True,
        )

        embed.add_field(
            name="Position",
            value=str(role.position),
            inline=True,
        )
        embed.add_field(
            name="Hoisted",
            value=str(role.hoist),
            inline=True,
        )
        embed.add_field(
            name="Mentionable",
            value=str(role.mentionable),
            inline=True,
        )

        embed.add_field(
            name="Created",
            value=discord.utils.format_dt(role.created_at, style="R"),
            inline=False,
        )

        embed.add_field(
            name="Permissions",
            value=", ".join(perms) if perms else "None",
            inline=False,
        )

        if role.icon:
            embed.set_thumbnail(url=role.icon.url)

        message = await send_msg(
            ctx,
            embed=embed,
            ephemeral=ctx.interaction is not None,
        )

        if ctx.interaction:
            await ctx.interaction.original_response()


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(RoleInfo(bot))
