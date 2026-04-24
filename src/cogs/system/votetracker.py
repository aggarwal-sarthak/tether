import logging

from discord.ext import commands, tasks

from src.core.cron.votetracker import VoteTrackerSync

log = logging.getLogger(__name__)


class VoteSyncCog(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    async def cog_load(self) -> None:
        self.sync_task.start()

    def cog_unload(self) -> None:
        self.sync_task.cancel()

    @tasks.loop(hours=12)
    async def sync_task(self) -> None:
        try:
            await VoteTrackerSync(self.bot).sync()
        except Exception:
            log.exception("VoteTrackerSync failed")

    @sync_task.before_loop
    async def before_sync(self) -> None:
        await self.bot.wait_until_ready()


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(VoteSyncCog(bot))
