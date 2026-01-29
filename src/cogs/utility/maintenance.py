import time

import discord
from discord.ext import commands

from src.constants.colors import EMBED_COLOR
from src.constants.emojis import MESSAGE_EMOJIS
from src.core.views.cancel_button import CancelProgressView
from src.core.views.three_button import ThreeButtonView


class Maintenance(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    # ---------- helpers ----------

    def _progress_bar(self, current: int, total: int, width: int = 20) -> str:
        if total == 0:
            return "[████████████████████] 100%"

        ratio = current / total
        filled = int(width * ratio)
        bar = "█" * filled + "░" * (width - filled)
        percent = int(ratio * 100)

        return f"[{bar}] {percent}%"

    async def _send(self, ctx: commands.Context | discord.Interaction, **kwargs) -> discord.Message:
        if isinstance(ctx, commands.Context):
            return await ctx.send(**kwargs)

        if not ctx.response.is_done():
            await ctx.response.defer(ephemeral=False)
        return await ctx.followup.send(**kwargs)

    async def _edit(self, msg: discord.Message, **kwargs) -> None:
        await msg.edit(**kwargs)

    # ---------- hybrid command ----------

    @commands.hybrid_command(
        name="maintenance",
        aliases=["mm", "mmode"],
        description="Enable or disable hard maintenance mode",
        with_app_command=True,
        hidden=True,
    )
    @commands.cooldown(1, 300, commands.BucketType.guild)
    @commands.has_permissions(administrator=True)
    @commands.bot_has_permissions(manage_channels=True)
    async def maintenance(
        self,
        ctx: commands.Context,
    ) -> None:
        author_id = ctx.author.id
        guild = ctx.guild

        if guild is None:
            await self._send(ctx, content="Guild-only command.", ephemeral=True)
            return

        # ---------- prompt ----------
        prompt_embed = discord.Embed(
            title="Hard Maintenance Mode",
            description=(
                "**Enable**\n"
                f"{MESSAGE_EMOJIS.success} Removes all channel permission overwrites\n"
                f"{MESSAGE_EMOJIS.success} Hides every channel\n\n"
                "**Disable**\n"
                f"{MESSAGE_EMOJIS.success} Removes all channel permission overwrites\n"
                f"{MESSAGE_EMOJIS.success} Shows every channel\n\n"
                "**Abort**\n"
                f"{MESSAGE_EMOJIS.success} Cancel operation"
            ),
            color=EMBED_COLOR,
        )

        view = ThreeButtonView(
            author_id=author_id,
            primary="Enable",
            secondary="Disable",
            cancel="Abort",
        ).start()

        prompt_msg = await self._send(ctx, embed=prompt_embed, view=view)
        await view.wait()

        if view.value is None or view.value == "cancel":
            cancelled = discord.Embed(
                title="Maintenance Cancelled",
                description="No changes were made.",
                color=discord.Color.red(),
            )
            await self._edit(prompt_msg, embed=cancelled, view=None)
            return

        # ---------- setup ----------
        everyone = guild.default_role
        channels = list(guild.channels)
        total = len(channels)

        mode = "ON" if view.value == "primary" else "OFF"
        allow_view = view.value == "secondary"

        progress_view = CancelProgressView(timeout=None)

        progress_embed = discord.Embed(
            title=f"Maintenance Mode: {mode}",
            description=self._progress_bar(0, total) + "\nETA: calculating...",
            color=EMBED_COLOR,
        )

        progress_msg = await self._send(ctx, embed=progress_embed, view=progress_view)

        # ---------- smooth ETA ----------
        alpha = 0.2
        avg_per_channel: float | None = None
        last_channel_time = time.monotonic()

        processed = 0
        last_update = last_channel_time

        # ---------- execution ----------
        for channel in channels:
            if progress_view.cancelled:
                progress_embed.title = "Maintenance Cancelled"
                progress_embed.color = discord.Color.red()
                progress_embed.description = self._progress_bar(processed, total) + "\nOperation cancelled mid-way."
                await self._edit(progress_msg, embed=progress_embed, view=None)
                return

            await channel.edit(overwrites={})
            await channel.set_permissions(
                everyone,
                view_channel=allow_view,
                reason=f"Hard maintenance mode {mode}",
            )

            processed += 1
            now = time.monotonic()
            delta = now - last_channel_time
            last_channel_time = now

            avg_per_channel = delta if avg_per_channel is None else alpha * delta + (1 - alpha) * avg_per_channel

            if now - last_update >= 10 or processed == total:
                remaining = total - processed
                eta_seconds = int(avg_per_channel * remaining)
                minutes, seconds = divmod(eta_seconds, 60)

                progress_embed.description = self._progress_bar(processed, total) + f"\nETA: {minutes}m {seconds}s"
                await self._edit(progress_msg, embed=progress_embed)
                last_update = now

        # ---------- final ----------
        final_state = "Enabled" if mode == "ON" else "Disabled"
        progress_embed.title = f"Maintenance {final_state}"
        progress_embed.description = self._progress_bar(total, total)
        progress_embed.color = discord.Color.green()

        await self._edit(progress_msg, embed=progress_embed, view=None)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Maintenance(bot))
