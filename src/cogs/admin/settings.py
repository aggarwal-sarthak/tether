from discord.ext import commands

from src.config.env import GUILD_COLLECTION
from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import send_msg


class Settings(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="settings",
        aliases=["config"],
        description="View this server's bot configuration",
        ignore_extra=False,
    )
    @require_permissions()
    @hybrid_cooldown(1, 10)
    async def settings(self, ctx: commands.Context) -> None:
        if ctx.interaction:
            await ctx.interaction.response.defer(thinking=True, ephemeral=True)

        if ctx.guild is None:
            return

        guild_id = ctx.guild.id

        col = self.bot.mongo.collection(GUILD_COLLECTION)
        doc = await col.find_one({"_id": guild_id}) or {}

        prefix = doc.get("prefix", self.bot.default_prefix)
        aliases = doc.get("aliases", {})
        disabled_commands = doc.get("disabled_commands", [])

        embed = request_embed(
            ctx=ctx,
            title="Server Settings",
            description="Current bot configuration for this server.",
        )

        embed.add_field(
            name="Prefix",
            value=f"`{prefix}`",
            inline=False,
        )

        formatted_aliases = "\n".join(f"`{alias}` → `{target}`" for alias, target in aliases.items()) if aliases else "None"

        embed.add_field(
            name="Aliases",
            value=formatted_aliases,
            inline=False,
        )

        formatted_commands = "\n".join(f"`{name}`" for name in disabled_commands) if disabled_commands else "None"

        embed.add_field(
            name="Disabled Commands",
            value=formatted_commands,
            inline=False,
        )

        embed.set_thumbnail(url=self.bot.user.display_avatar.url)

        await send_msg(
            ctx,
            embed=embed,
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Settings(bot))
