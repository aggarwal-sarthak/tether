from discord.ext import commands

from src.core.embed.factory import request_embed
from src.core.storage.prefix import clear_guild_prefix, set_guild_prefix
from src.core.utils.send import send_msg


class Prefix(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_group(
        name="prefix",
        invoke_without_command=True,
        description="Manage the server command prefix",
    )
    @commands.has_permissions(administrator=True)
    @commands.bot_has_permissions(send_messages=True)
    async def prefix(self, ctx: commands.Context) -> None:
        embed = request_embed(
            ctx=ctx,
            title="Server Prefix",
        )
        embed.add_field(
            name="Add Prefix",
            value="`prefix add <prefix>`",
            inline=False,
        )
        embed.add_field(
            name="Remove Prefix",
            value="`prefix remove`",
            inline=False,
        )

        await send_msg(
            ctx,
            embed=embed,
        )

    @prefix.command(
        name="add",
        aliases=["set", "update"],
        description="Set a custom server prefix",
    )
    @commands.has_permissions(administrator=True)
    @commands.bot_has_permissions(send_messages=True)
    @commands.cooldown(
        rate=1,
        per=10,
        type=commands.BucketType.guild,
    )
    async def add(
        self,
        ctx: commands.Context,
        prefix: str,
    ) -> None:
        if ctx.guild is None:
            return

        await set_guild_prefix(self.bot, ctx.guild.id, prefix)

        embed = request_embed(
            ctx=ctx,
            title="Prefix Updated",
            description=f"Server prefix set to `{prefix}`",
        )

        await send_msg(
            ctx,
            embed=embed,
        )

    @prefix.command(
        name="remove",
        aliases=["delete", "reset", "clear"],
        description="Remove the custom server prefix",
    )
    @commands.has_permissions(administrator=True)
    @commands.bot_has_permissions(send_messages=True)
    @commands.cooldown(
        rate=1,
        per=10,
        type=commands.BucketType.guild,
    )
    async def remove(self, ctx: commands.Context) -> None:
        if ctx.guild is None:
            return

        await clear_guild_prefix(self.bot, ctx.guild.id)

        embed = request_embed(
            ctx=ctx,
            title="Prefix Removed",
            description="Default prefix has been restored.",
        )

        await send_msg(
            ctx,
            embed=embed,
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Prefix(bot))
