from discord.ext import commands, tasks

from src.core.cron.votetracker import VoteTrackerSync


class VoteSyncCog(commands.Cog):
    def __init__(self, bot) -> None:
        self.bot = bot
        self.sync_task.start()

    def cog_unload(self) -> None:
        self.sync_task.cancel()

    @tasks.loop(minutes=2)
    async def sync_task(self) -> None:
        await VoteTrackerSync(self.bot).sync()

    @sync_task.before_loop
    async def before_sync(self) -> None:
        await self.bot.wait_until_ready()


async def setup(bot) -> None:
    await bot.add_cog(VoteSyncCog(bot))
