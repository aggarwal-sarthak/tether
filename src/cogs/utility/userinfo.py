import datetime

import discord
from discord.ext import commands

from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.badges import format_user_badges
from src.core.utils.send import send_msg

IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))


class Userinfo(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="userinfo",
        aliases=["user", "ui", "whois"],
        description="Show detailed information about a user",
        ignore_extra=False,
    )
    @require_permissions()
    @hybrid_cooldown(1, 5)
    async def userinfo(
        self,
        ctx: commands.Context,
        member: discord.Member | None = None,
    ) -> None:
        if ctx.interaction:
            await ctx.interaction.response.defer(thinking=True, ephemeral=True)

        if ctx.guild is None:
            await send_msg(
                ctx,
                content="This command can only be used in a server.",
                ephemeral=True,
            )
            return

        member = member or ctx.author
        user = member._user

        roles = [role.mention for role in member.roles if role != member.guild.default_role]
        roles_display = ", ".join(roles) if roles else "None"

        permissions = sorted(name.replace("_", " ").title() for name, value in member.guild_permissions if value)
        permissions_display = ", ".join(permissions) if permissions else "None"

        if member.id == member.guild.owner_id:
            acknowledgement = "Server Owner"
        elif member.guild_permissions.administrator:
            acknowledgement = "Administrator"
        elif member.guild_permissions.manage_guild:
            acknowledgement = "Moderator"
        else:
            acknowledgement = "Server Member"

        badges = format_user_badges(user)

        created_at = member.created_at.astimezone(IST)
        joined_at = member.joined_at.astimezone(IST) if member.joined_at else None

        if self.bot.intents.presences:
            status = member.status.name.title()
            platforms: list[str] = []

            if member.desktop_status != discord.Status.offline:
                platforms.append("Desktop")
            if member.mobile_status != discord.Status.offline:
                platforms.append("Mobile")
            if member.web_status != discord.Status.offline:
                platforms.append("Web")

            platforms_display = ", ".join(platforms) if platforms else "None"
        else:
            status = "Unavailable"
            platforms_display = "Unavailable"

        timeout_until = getattr(member, "communication_disabled_until", None)
        timed_out_display = discord.utils.format_dt(timeout_until, "R") if timeout_until else "No"

        boosting_display = discord.utils.format_dt(member.premium_since, "R") if member.premium_since else "No"

        sorted_members = sorted(
            member.guild.members,
            key=lambda m: m.joined_at or datetime.datetime.max,
        )
        join_position = sorted_members.index(member) + 1 if member in sorted_members else "Unknown"

        embed = request_embed(
            ctx=ctx,
            title=str(member),
        )

        embed.add_field(
            name="General Information",
            value=(
                f"**ID:** `{member.id}`\n"
                f"**Nickname:** {member.nick or 'None'}\n"
                f"**Bot Account:** {'Yes' if member.bot else 'No'}\n"
                f"**Badges:** {badges}\n"
                f"**Account Created:** {discord.utils.format_dt(created_at, 'R')}\n"
                f"**Server Joined:** "
                f"{discord.utils.format_dt(joined_at, 'R') if joined_at else 'Unknown'}\n"
                f"**Join Position:** #{join_position}"
            ),
            inline=False,
        )

        embed.add_field(
            name=f"Roles ({len(roles)})",
            value=roles_display[:1024],
            inline=False,
        )

        embed.add_field(
            name="Permissions",
            value=f"```{permissions_display[:1000]}```",
            inline=False,
        )

        embed.add_field(
            name="Presence",
            value=(f"**Status:** {status}\n**Platforms:** {platforms_display}"),
            inline=True,
        )

        embed.add_field(
            name="Moderation",
            value=(f"**Acknowledgement:** {acknowledgement}\n**Timed Out:** {timed_out_display}"),
            inline=True,
        )

        embed.add_field(
            name="Boosting",
            value=f"**Boosting Since:** {boosting_display}",
            inline=True,
        )

        embed.set_thumbnail(url=member.display_avatar.url)

        if member.banner:
            embed.set_image(url=member.banner.url)

        await send_msg(
            ctx,
            embed=embed,
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Userinfo(bot))
