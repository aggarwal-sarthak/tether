import time

import discord
from discord.ext import commands

from src.constants.colors import EMBED_COLOR
from src.constants.emojis import SYSTEM_EMOJIS


class ErrorHandler(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.Cog.listener()
    async def on_command_error(
        self,
        ctx: commands.Context,
        error: commands.CommandError,
    ) -> None:
        if isinstance(error, commands.CommandNotFound):
            return

        if isinstance(error, (commands.MissingPermissions, commands.BotMissingPermissions)):
            permission_type = "Bot" if isinstance(error, commands.BotMissingPermissions) else "You"
            missing = ", ".join(error.missing_perms)
            await ctx.reply(f"{SYSTEM_EMOJIS.failed} | {permission_type} lack `{missing}` permission(s).")
            return

        if isinstance(error, commands.CommandOnCooldown):
            available_at = int(time.time() + error.retry_after)

            embed = discord.Embed(
                title="Cooldown",
                description=(f"This command is on cooldown.\n\n**Available:** <t:{available_at}:R>"),
                color=EMBED_COLOR,
            )

            await ctx.send(embed=embed, delete_after=10)
            return

        raise error


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(ErrorHandler(bot))
