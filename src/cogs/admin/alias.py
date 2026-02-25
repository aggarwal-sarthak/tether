from discord.ext import commands

from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import send_msg


class Alias(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_group(
        invoke_without_command=True,
        cooldown_after_parsing=True,
        ignore_extra=False,
    )
    @require_permissions(author=["manage_guild"])
    async def alias(self, ctx: commands.Context) -> None:
        embed = request_embed(
            ctx=ctx,
            title="Alias Commands",
            description=("`alias add <name> <command>`\n`alias remove <name>`\n`alias list`"),
        )
        await send_msg(ctx, embed=embed)

    @alias.command(name="add")
    @require_permissions(author=["manage_guild"])
    @hybrid_cooldown(1, 10)
    async def add(
        self,
        ctx: commands.Context,
        name: str,
        *,
        target: str,
    ) -> None:
        if ctx.interaction:
            await ctx.interaction.response.defer(thinking=True, ephemeral=True)

        name = name.lower()
        guilds = self.bot.mongo.collection("guilds")

        if ctx.bot.get_command(name):
            embed = request_embed(
                ctx=ctx,
                title="Alias Creation Failed",
                description=f"`{name}` conflicts with an existing command.",
            )
            await send_msg(ctx, embed=embed)
            return

        base_command = target.split()[0]
        if ctx.bot.get_command(base_command) is None:
            embed = request_embed(
                ctx=ctx,
                title="Invalid Target Command",
                description=f"`{base_command}` does not exist.",
            )
            await send_msg(ctx, embed=embed)
            return

        await guilds.update_one(
            {"_id": ctx.guild.id},
            {"$set": {f"aliases.{name}": target}},
            upsert=True,
        )

        embed = request_embed(
            ctx=ctx,
            title="Alias Added",
            description=f"`{name}` → `{target}`",
        )
        await send_msg(ctx, embed=embed)

    @alias.command(name="remove")
    @require_permissions(author=["manage_guild"])
    @hybrid_cooldown(1, 10)
    async def remove(
        self,
        ctx: commands.Context,
        name: str,
    ) -> None:
        if ctx.interaction:
            await ctx.interaction.response.defer(thinking=True, ephemeral=True)

        name = name.lower()
        guilds = self.bot.mongo.collection("guilds")

        result = await guilds.update_one(
            {"_id": ctx.guild.id},
            {"$unset": {f"aliases.{name}": ""}},
        )

        if result.modified_count == 0:
            embed = request_embed(
                ctx=ctx,
                title="Alias Not Found",
                description=f"No alias named `{name}` exists.",
            )
            await send_msg(ctx, embed=embed)
            return

        embed = request_embed(
            ctx=ctx,
            title="Alias Removed",
            description=f"`{name}`",
        )
        await send_msg(ctx, embed=embed)

    @alias.command(name="list")
    @require_permissions(author=["manage_guild"])
    @hybrid_cooldown(1, 10)
    async def list(self, ctx: commands.Context) -> None:
        if ctx.interaction:
            await ctx.interaction.response.defer(thinking=True, ephemeral=True)

        guilds = self.bot.mongo.collection("guilds")

        doc = await guilds.find_one(
            {"_id": ctx.guild.id},
            {"aliases": 1},
        )

        aliases = doc.get("aliases") if doc else None
        if not aliases:
            embed = request_embed(
                ctx=ctx,
                title="No Aliases Configured",
                description="This server has no custom aliases.",
            )
            await send_msg(ctx, embed=embed)
            return

        lines = "\n".join(f"`{k}` → `{v}`" for k, v in aliases.items())
        embed = request_embed(
            ctx=ctx,
            title="Configured Aliases",
            description=lines,
        )
        await send_msg(ctx, embed=embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Alias(bot))
