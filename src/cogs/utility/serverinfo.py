import discord
from discord.ext import commands

from src.constants.colors import EMBED_COLOR
from src.constants.emojis import MESSAGE_EMOJIS, SERVER_EMOJIS


class Serverinfo(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="serverinfo",
        aliases=["server", "si"],
        description="Show information about the server",
    )
    @commands.cooldown(
        rate=1,
        per=15,
        type=commands.BucketType.user,
    )
    @commands.bot_has_permissions(embed_links=True)
    @commands.has_permissions(send_messages=True)
    async def serverinfo(
        self,
        ctx: commands.Context,
    ) -> None:
        guild = ctx.guild
        assert guild is not None

        humans = sum(1 for m in guild.members if not m.bot)
        bots = guild.member_count - humans

        owner = guild.owner

        if owner is None:
            try:
                owner = await guild.fetch_member(guild.owner_id)
            except discord.NotFound:
                try:
                    owner = await self.bot.fetch_user(guild.owner_id)
                except discord.HTTPException:
                    owner = None

        owner_name = str(owner) if owner else "Unknown"
        owner_mention = owner.mention if owner else f"<@{guild.owner_id}>"

        embed = discord.Embed(
            title=guild.name,
            color=EMBED_COLOR,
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
            name="Emojis",
            value=(f"**Static:** {sum(not e.animated for e in guild.emojis)}\n**Animated:** {sum(e.animated for e in guild.emojis)}"),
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

        if guild.features:
            embed.add_field(
                name="Features",
                value="\n".join(f"{MESSAGE_EMOJIS.success}{feature.replace('_', ' ').title()}" for feature in guild.features),
                inline=False,
            )

        if guild.icon:
            embed.set_thumbnail(url=guild.icon.url)

        if guild.banner:
            embed.set_image(url=guild.banner.url)

        embed.set_footer(
            text=f"Requested by {ctx.author}",
            icon_url=ctx.author.display_avatar.url,
        )

        if ctx.interaction:
            await ctx.interaction.response.send_message(
                embed=embed,
                ephemeral=True,
            )
        else:
            await ctx.reply(embed=embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Serverinfo(bot))
