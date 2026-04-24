import discord
from discord.ext import commands

from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import defer_interaction, send_msg


class RoleInfo(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="roleinfo",
        aliases=["rinfo"],
        description="Show information about a role",
        ignore_extra=False,
    )
    @require_permissions()
    @hybrid_cooldown(1, 5)
    async def roleinfo(
        self,
        ctx: commands.Context,
        role: discord.Role | None = None,
    ) -> None:
        await defer_interaction(ctx)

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

        perm_str = ", ".join(perms) if perms else "None"
        embed.add_field(
            name="Permissions",
            value=perm_str[:1021] + "..." if len(perm_str) > 1024 else perm_str,
            inline=False,
        )

        if role.icon:
            embed.set_thumbnail(url=role.icon.url)

        await send_msg(
            ctx,
            embed=embed,
            ephemeral=ctx.interaction is not None,
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(RoleInfo(bot))
