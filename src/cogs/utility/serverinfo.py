import discord
from discord.ext import commands

from src.constants.emojis import MESSAGE_EMOJIS, SERVER_EMOJIS
from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import send_msg


class Serverinfo(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="serverinfo",
        aliases=["server", "si"],
        description="Show information about the server",
        ignore_extra=False,
    )
    @require_permissions()
    @hybrid_cooldown(1, 5)
    async def serverinfo(self, ctx: commands.Context) -> None:
        if ctx.interaction:
            await ctx.interaction.response.defer(thinking=True, ephemeral=True)

        guild = ctx.guild
        if guild is None:
            await send_msg(
                ctx,
                content="This command can only be used in a server.",
                ephemeral=True,
            )
            return

        humans = sum(1 for m in guild.members if not m.bot)
        bots = guild.member_count - humans

        owner = guild.owner
        if owner is None:
            try:
                owner = await guild.fetch_member(guild.owner_id)
            except discord.HTTPException:
                try:
                    owner = await self.bot.fetch_user(guild.owner_id)
                except discord.HTTPException:
                    owner = None

        owner_name = str(owner) if owner else "Unknown"
        owner_mention = owner.mention if owner else f"<@{guild.owner_id}>"

        embed = request_embed(
            ctx=ctx,
            title=guild.name,
        )

        embed.add_field(
            name="About",
            value=(
                f"**ID:** `{guild.id}`\n"
                f"**Owner:** {owner_name} ({owner_mention})\n"
                f"**Created:** <t:{int(guild.created_at.timestamp())}:R>\n"
                f"**Members:** {guild.member_count} "
                f"({SERVER_EMOJIS.user} {humans} | {SERVER_EMOJIS.bot} {bots})"
            ),
            inline=False,
        )

        embed.add_field(
            name="Server Settings",
            value=(
                f"**Verification:** {guild.verification_level.name.replace('_', ' ').title()}\n"
                f"**Notifications:** {guild.default_notifications.name.replace('_', ' ').title()}\n"
                f"**Explicit Filter:** {guild.explicit_content_filter.name.replace('_', ' ').title()}\n"
                f"**2FA Required:** "
                f"{MESSAGE_EMOJIS.success if guild.mfa_level == discord.MFALevel.require_2fa else MESSAGE_EMOJIS.failed}"
            ),
            inline=False,
        )

        embed.add_field(
            name="Limits",
            value=(
                f"**Max Members:** {guild.max_members}\n"
                f"**Max Presences:** {guild.max_presences or 'Unlimited'}\n"
                f"**Max Video Users:** {guild.max_video_channel_users or 'N/A'}"
            ),
            inline=True,
        )

        embed.add_field(
            name="Discovery",
            value=(
                f"**Vanity URL:** "
                f"{f'https://discord.gg/{guild.vanity_url_code}' if guild.vanity_url_code else 'None'}\n"
                f"**Discoverable:** "
                f"{MESSAGE_EMOJIS.success if 'DISCOVERABLE' in guild.features else MESSAGE_EMOJIS.failed}"
            ),
            inline=True,
        )

        embed.add_field(
            name="Moderation",
            value=(
                f"**AFK Channel:** {guild.afk_channel.mention if guild.afk_channel else 'None'}\n"
                f"**AFK Timeout:** {guild.afk_timeout // 60} min\n"
                f"**System Channel:** {guild.system_channel.mention if guild.system_channel else 'None'}"
            ),
            inline=True,
        )

        embed.add_field(
            name="Locale & Safety",
            value=(f"**Locale:** {guild.preferred_locale}\n**NSFW Level:** {guild.nsfw_level.name.replace('_', ' ').title()}"),
            inline=True,
        )

        embed.add_field(
            name="Community",
            value=(
                f"**Community Enabled:** "
                f"{MESSAGE_EMOJIS.success if 'COMMUNITY' in guild.features else MESSAGE_EMOJIS.failed}\n"
                f"**Welcome Screen:** "
                f"{MESSAGE_EMOJIS.success if guild.welcome_screen else MESSAGE_EMOJIS.failed}"
            ),
            inline=True,
        )

        embed.add_field(
            name="Channels",
            value=(
                f"**Total:** {len(guild.channels)}\n"
                f"**Text:** {len(guild.text_channels)}\n"
                f"**Voice:** {len(guild.voice_channels)}\n"
                f"**Rules:** "
                f"{guild.rules_channel.mention if guild.rules_channel else 'None'}"
            ),
            inline=True,
        )

        embed.add_field(
            name="Boosts",
            value=(f"**Level:** {guild.premium_tier}\n**Boosts:** {guild.premium_subscription_count}"),
            inline=True,
        )

        embed.add_field(
            name="Emojis & Media",
            value=(
                f"**Static Emojis:** {sum(not e.animated for e in guild.emojis)}\n"
                f"**Animated Emojis:** {sum(e.animated for e in guild.emojis)}\n"
                f"**Stickers:** {len(guild.stickers)}"
            ),
            inline=True,
        )

        embed.add_field(
            name="Events",
            value=f"**Scheduled Events:** {len(guild.scheduled_events)}",
            inline=True,
        )

        role_count = len(guild.roles) - 1
        if role_count == 0:
            roles_value = "None"
        elif role_count > 20:
            roles_value = "Too many roles to show."
        else:
            roles_value = ", ".join(role.mention for role in guild.roles[1:])

        embed.add_field(
            name=f"Roles ({role_count})",
            value=roles_value,
            inline=False,
        )

        top_role = guild.roles[-1] if role_count > 0 else None
        bot_member = guild.me

        embed.add_field(
            name="Role Hierarchy",
            value=(
                f"**Top Role:** {top_role.mention if top_role else 'None'}\n"
                f"**Bot Highest Role:** "
                f"{bot_member.top_role.mention if bot_member else 'Unknown'}"
            ),
            inline=True,
        )

        if bot_member:
            perms = bot_member.guild_permissions
            embed.add_field(
                name="Bot Permissions",
                value=(
                    f"{MESSAGE_EMOJIS.success if perms.administrator else MESSAGE_EMOJIS.failed} Administrator\n"
                    f"{MESSAGE_EMOJIS.success if perms.manage_guild else MESSAGE_EMOJIS.failed} Manage Server\n"
                    f"{MESSAGE_EMOJIS.success if perms.manage_channels else MESSAGE_EMOJIS.failed} Manage Channels\n"
                    f"{MESSAGE_EMOJIS.success if perms.manage_roles else MESSAGE_EMOJIS.failed} Manage Roles"
                ),
                inline=True,
            )

        if guild.features:
            embed.add_field(
                name="Features",
                value="\n".join(f"{MESSAGE_EMOJIS.success} {feature.replace('_', ' ').title()}" for feature in guild.features),
                inline=False,
            )

        if guild.icon:
            embed.set_thumbnail(url=guild.icon.url)

        if guild.banner:
            embed.set_image(url=guild.banner.url)

        await send_msg(
            ctx,
            embed=embed,
            ephemeral=True,
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Serverinfo(bot))
