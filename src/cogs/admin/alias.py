from discord import Embed, app_commands
from discord.ext import commands

from src.constants.colors import EMBED_COLOR


class Alias(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    async def _respond(
        self,
        ctx: commands.Context,
        embed: Embed,
    ) -> None:
        if ctx.interaction:
            await ctx.interaction.response.send_message(
                embed=embed,
                ephemeral=True,
            )
        else:
            await ctx.send(embed=embed)

    @commands.hybrid_group(
        invoke_without_command=True,
        cooldown_after_parsing=True,
    )
    @commands.guild_only()
    @commands.has_permissions(manage_guild=True)
    @app_commands.default_permissions(manage_guild=True)
    async def alias(self, ctx: commands.Context) -> None:
        embed = Embed(
            title="Alias Commands",
            description=("`alias add <name> <command>`\n`alias remove <name>`\n`alias list`"),
            color=EMBED_COLOR,
        )
        await self._respond(ctx, embed)

    @alias.command(name="add")
    @commands.cooldown(3, 10, commands.BucketType.guild)
    async def add(
        self,
        ctx: commands.Context,
        name: str,
        *,
        target: str,
    ) -> None:
        name = name.lower()
        guilds = self.bot.mongo.collection("guilds")

        if ctx.bot.get_command(name):
            embed = Embed(
                title="Alias Creation Failed",
                description=f"`{name}` conflicts with an existing command.",
                color=EMBED_COLOR,
            )
            await self._respond(ctx, embed)
            return

        base_command = target.split()[0]
        if ctx.bot.get_command(base_command) is None:
            embed = Embed(
                title="Invalid Target Command",
                description=f"`{base_command}` does not exist.",
                color=EMBED_COLOR,
            )
            await self._respond(ctx, embed)
            return

        await guilds.update_one(
            {"_id": ctx.guild.id},
            {"$set": {"aliases": {}}},
            upsert=True,
        )

        await guilds.update_one(
            {"_id": ctx.guild.id},
            {"$set": {f"aliases.{name}": target}},
        )

        embed = Embed(
            title="Alias Added",
            description=f"`{name}` → `{target}`",
            color=EMBED_COLOR,
        )
        embed.set_footer(text=f"Requested by {ctx.author}")
        await self._respond(ctx, embed)

    @alias.command(name="remove")
    @commands.cooldown(3, 10, commands.BucketType.guild)
    async def remove(
        self,
        ctx: commands.Context,
        name: str,
    ) -> None:
        name = name.lower()
        guilds = self.bot.mongo.collection("guilds")

        result = await guilds.update_one(
            {"_id": ctx.guild.id},
            {"$unset": {f"aliases.{name}": ""}},
        )

        if result.modified_count == 0:
            embed = Embed(
                title="Alias Not Found",
                description=f"No alias named `{name}` exists.",
                color=EMBED_COLOR,
            )
            await self._respond(ctx, embed)
            return

        embed = Embed(
            title="Alias Removed",
            description=f"`{name}`",
            color=EMBED_COLOR,
        )
        embed.set_footer(text=f"Requested by {ctx.author}")
        await self._respond(ctx, embed)

    @alias.command(name="list")
    async def list(self, ctx: commands.Context) -> None:
        guilds = self.bot.mongo.collection("guilds")

        doc = await guilds.find_one(
            {"_id": ctx.guild.id},
            {"aliases": 1},
        )

        aliases = doc.get("aliases") if doc else None
        if not aliases:
            embed = Embed(
                title="No Aliases Configured",
                description="This server has no custom aliases.",
                color=EMBED_COLOR,
            )
            await self._respond(ctx, embed)
            return

        lines = "\n".join(f"`{k}` → `{v}`" for k, v in aliases.items())
        embed = Embed(
            title="Configured Aliases",
            description=lines,
            color=EMBED_COLOR,
        )
        await self._respond(ctx, embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Alias(bot))
