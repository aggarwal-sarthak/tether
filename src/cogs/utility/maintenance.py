from discord.ext import commands


class Maintenance(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.group(name="maintenance", aliases=["mm", "mmode"])
    async def maintenance(self, ctx: commands.Context) -> None:
        if ctx.invoked_subcommand is None:
            await ctx.send("Invalid maintenance command passed.")

    @maintenance.command(name="on", aliases=["lock", "enable"], help="Enable hard maintenance mode (hide all channels)")
    async def maintenance_lock(self, ctx: commands.Context) -> None:
        if ctx.guild is None:
            await ctx.send("Guild-only command.")
            return

        await ctx.send("Entering **hard maintenance mode**.")

        guild = ctx.guild

        for channel in guild.channels:
            overwrites = channel.overwrites

            for target, overwrite in overwrites.items():
                overwrite.view_channel = False
                await channel.set_permissions(
                    target,
                    overwrite=overwrite,
                    reason="Hard maintenance mode",
                )

            everyone = guild.default_role
            base = channel.overwrites_for(everyone)
            base.view_channel = False
            await channel.set_permissions(
                everyone,
                overwrite=base,
                reason="Hard maintenance mode",
            )

        await ctx.send("Hard maintenance mode **enabled**. All channels are hidden.")


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Maintenance(bot))
