from discord.ext import commands

from src.config.env import GUILD_COLLECTION
from src.constants.emojis import MESSAGE_EMOJIS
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

        col = self.bot.mongo.collection(GUILD_COLLECTION)
        doc = await col.find_one({"_id": ctx.guild.id}) or {}

        def status(enabled: bool) -> str:
            return MESSAGE_EMOJIS.success if enabled else MESSAGE_EMOJIS.failed

        aliases = doc.get("aliases", {})
        disabled_commands = doc.get("disabled_commands", [])
        stickies = doc.get("stickies", {})
        autonick_configs = doc.get("autonick", {}).get("configs", [])
        auto_slowmode = doc.get("slowmode", {}).get("auto_channels", [])
        statusrole = doc.get("statusrole", {})
        statusrole_enabled = bool(statusrole) and statusrole.get("enabled", False)
        autonick_enabled = any(c.get("enabled") for c in autonick_configs)
        stickies_enabled = any(s.get("is_active") for s in stickies.values())

        modules = [
            ("Aliases", bool(aliases)),
            ("Disabled Cmds", bool(disabled_commands)),
            ("Sticky Messages", stickies_enabled),
            ("Autonick", autonick_enabled),
            ("Auto-Slowmode", bool(auto_slowmode)),
            ("Status Role", statusrole_enabled),
        ]

        embed = request_embed(
            ctx=ctx,
            title="Server Settings",
            description=f"**Prefix:** `{doc.get('prefix', self.bot.default_prefix)}`",
        )

        embed.add_field(
            name="Modules",
            value="\n".join(f"{status(enabled)} {name}" for name, enabled in modules),
            inline=False,
        )

        embed.set_thumbnail(url=self.bot.user.display_avatar.url)
        await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Settings(bot))
