import time
import traceback

import discord
from discord.ext import commands

from src.constants.channels import LOG_CHANNELS
from src.constants.emojis import MESSAGE_EMOJIS
from src.core.embed.factory import request_embed


class ErrorHandler(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    async def _get_log_channel(self, channel_id: int) -> discord.TextChannel | None:
        channel = self.bot.get_channel(channel_id)
        if channel is not None:
            return channel

        try:
            return await self.bot.fetch_channel(channel_id)
        except (discord.NotFound, discord.Forbidden):
            return None

    @commands.Cog.listener()
    async def on_command_error(
        self,
        ctx: commands.Context,
        error: commands.CommandError,
    ) -> None:
        if isinstance(error, commands.CommandNotFound):
            return

        if isinstance(error, commands.MissingRequiredArgument):
            await ctx.reply(f"{MESSAGE_EMOJIS.failed} | Missing required argument: `{error.param.name}`.")
            return

        if isinstance(error, commands.CommandOnCooldown):
            available_at = int(time.time() + error.retry_after)

            embed = request_embed(
                ctx=ctx,
                title="Cooldown",
                description=(f"This command is on cooldown.\n\n**Available:** <t:{available_at}:R>"),
            )

            await ctx.reply(embed=embed, delete_after=10)
            return

        if isinstance(
            error,
            (commands.MissingPermissions, commands.BotMissingPermissions),
        ):
            permission_type = "Bot" if isinstance(error, commands.BotMissingPermissions) else "You"
            missing = ", ".join(error.missing_permissions)

            await ctx.reply(f"{MESSAGE_EMOJIS.failed} | {permission_type} lack `{missing}` permission(s).")
            return

        if isinstance(error, commands.CheckFailure):
            await ctx.reply(f"{MESSAGE_EMOJIS.failed} | The command is disabled or you do not have permission to use it.")
            return

        if isinstance(error, commands.CommandInvokeError):
            original = error.original

            if isinstance(original, discord.Forbidden):
                await ctx.reply(
                    f"{MESSAGE_EMOJIS.failed} | I do not have permission to perform this action. Check my role position and permissions."
                )
                return

        log_channel_id = LOG_CHANNELS.ERROR_LOGS
        if isinstance(log_channel_id, int):
            log_channel = await self._get_log_channel(log_channel_id)
            if log_channel:
                tb = "".join(
                    traceback.format_exception(
                        type(error),
                        error,
                        error.__traceback__,
                    )
                )

                description = (
                    f"**Command:** `{ctx.command}`\n"
                    f"**User:** {ctx.author} . `{ctx.author.id}`\n"
                    f"**Guild:** "
                    f"{ctx.guild.name if ctx.guild else 'DM'}"
                    f"{f' . `{ctx.guild.id}`' if ctx.guild else ''}\n"
                    f"**Channel:** "
                    f"{ctx.channel if ctx.guild else 'DM'}"
                    f"{f' . `{ctx.channel.id}`' if ctx.guild else ''}"
                )

                embed = discord.Embed(
                    title="Unhandled Command Error",
                    description=description,
                    color=discord.Color.red(),
                )

                embed.add_field(
                    name="Traceback",
                    value=f"```py\n{tb[:1900]}\n```",
                    inline=False,
                )

                await log_channel.send(embed=embed)

        raise error

    @commands.Cog.listener()
    async def on_guild_join(self, guild: discord.Guild) -> None:
        members = guild.member_count
        owner_id = guild.owner_id

        invite_value = "Not available"

        channel = guild.system_channel or next(
            (c for c in guild.text_channels if c.permissions_for(guild.me).view_channel),
            None,
        )

        if channel:
            perms = channel.permissions_for(guild.me)

            try:
                for invite in await guild.invites():
                    if invite.max_age == 0 and invite.max_uses == 0:
                        invite_value = invite.url
                        break
            except discord.Forbidden:
                invite_value = "Invite perms missing"

            if invite_value == "Not available":
                if perms.create_instant_invite:
                    try:
                        invite = await channel.create_invite(
                            max_age=0,
                            max_uses=0,
                            reason="Bot joined guild",
                        )
                        invite_value = invite.url
                    except discord.Forbidden:
                        invite_value = "Invite perms missing"
                else:
                    invite_value = "Invite perms missing"

        embed = discord.Embed(
            title="Joined Server",
            color=discord.Color.green(),
        )

        embed.add_field(name="Server", value=guild.name, inline=False)
        embed.add_field(name="Guild ID", value=f"`{guild.id}`", inline=True)
        embed.add_field(name="Owner ID", value=f"`{owner_id}`", inline=True)
        embed.add_field(name="Members", value=f"`{members}`", inline=True)
        embed.add_field(name="Invite", value=invite_value, inline=False)

        if guild.icon:
            embed.set_thumbnail(url=guild.icon.url)

        log_channel_id = LOG_CHANNELS.JOIN_LOGS
        if isinstance(log_channel_id, int):
            log_channel = await self._get_log_channel(log_channel_id)
            if log_channel:
                await log_channel.send(embed=embed)

    @commands.Cog.listener()
    async def on_guild_remove(self, guild: discord.Guild) -> None:
        members = guild.member_count
        owner_id = guild.owner_id

        embed = discord.Embed(
            title="Left Server",
            color=discord.Color.red(),
        )

        embed.add_field(name="Server", value=guild.name, inline=False)
        embed.add_field(name="Guild ID", value=f"`{guild.id}`", inline=True)
        embed.add_field(name="Owner ID", value=f"`{owner_id}`", inline=True)
        embed.add_field(name="Members", value=f"`{members}`", inline=True)

        if guild.icon:
            embed.set_thumbnail(url=guild.icon.url)

        log_channel_id = LOG_CHANNELS.LEAVE_LOGS
        if isinstance(log_channel_id, int):
            log_channel = await self._get_log_channel(log_channel_id)
            print(log_channel)
            if log_channel:
                await log_channel.send(embed=embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(ErrorHandler(bot))
