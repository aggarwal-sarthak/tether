import datetime

import discord
from discord.ext import commands

from src.constants.colors import EMBED_COLOR
from src.utils.badges import format_user_badges

IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))


class Userinfo(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="userinfo",
        aliases=["user", "ui", "about"],
        description="Show detailed information about a user",
        with_app_command=True,
    )
    @commands.bot_has_permissions(embed_links=True)
    @commands.cooldown(1, 10, commands.BucketType.user)
    async def userinfo(
        self,
        ctx: commands.Context,
        member: discord.Member | None = None,
    ) -> None:
        member = member or ctx.author

        roles = [role.mention for role in member.roles if role != member.guild.default_role]
        roles_display = ", ".join(roles) if roles else "None"

        permissions = sorted(name.replace("_", " ").title() for name, value in member.guild_permissions if value)
        permissions_display = ", ".join(permissions) if permissions else "None"

        if member.id == ctx.guild.owner_id:
            acknowledgement = "Server Owner"
        elif member.guild_permissions.administrator:
            acknowledgement = "Administrator"
        elif member.guild_permissions.manage_guild:
            acknowledgement = "Moderator"
        else:
            acknowledgement = "Server Member"

        badges = format_user_badges(member)

        now = datetime.datetime.now(tz=IST)
        created_at = member.created_at.astimezone(IST)
        joined_at = member.joined_at.astimezone(IST) if member.joined_at else None

        embed = discord.Embed(
            color=EMBED_COLOR,
            timestamp=now,
        )

        embed.add_field(
            name="General Information",
            value=(
                f"Name: {member}\n"
                f"ID: {member.id}\n"
                f"Nickname: {member.nick or 'None'}\n"
                f"Flags: {badges}\n"
                f"Account Created: {discord.utils.format_dt(created_at, 'R')}\n"
                f"Server Joined: "
                f"{discord.utils.format_dt(joined_at, 'R') if joined_at else 'Unknown'}"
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
            name="Acknowledgement",
            value=f"```{acknowledgement}```",
            inline=False,
        )

        embed.set_thumbnail(url=member.display_avatar.url)

        if member.banner:
            embed.set_image(url=member.banner.url)

        requester = ctx.author or member
        embed.set_footer(
            text=f"Requested by {requester}",
            icon_url=requester.display_avatar.url,
        )

        if ctx.interaction:
            interaction = ctx.interaction

            if not interaction.response.is_done():
                await interaction.response.send_message(
                    embed=embed,
                    ephemeral=True,
                )
            else:
                await interaction.followup.send(
                    embed=embed,
                    ephemeral=True,
                )
        else:
            await ctx.reply(embed=embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Userinfo(bot))
