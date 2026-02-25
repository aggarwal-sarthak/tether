import time

import discord
from discord.ext import commands

from src.constants.emojis import MESSAGE_EMOJIS
from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import send_msg
from src.core.views.cancel_button import CancelProgressView
from src.core.views.three_button import ThreeButtonView


class Maintenance(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    def _progress_bar(self, current: int, total: int, width: int = 20) -> str:
        if total == 0:
            return "[████████████████████] 100%"

        ratio = current / total
        filled = int(width * ratio)
        bar = "█" * filled + "░" * (width - filled)
        percent = int(ratio * 100)

        return f"[{bar}] {percent}%"

    @commands.hybrid_command(
        name="maintenance",
        aliases=["mm", "mmode"],
        description="Enable or disable hard maintenance mode",
        ignore_extra=False,
    )
    @require_permissions(author=["administrator"], bot=["manage_channels"])
    @hybrid_cooldown(1, 300)
    async def maintenance(
        self,
        ctx: commands.Context,
    ) -> None:
        if ctx.interaction:
            await ctx.interaction.response.defer(thinking=True, ephemeral=True)

        if ctx.guild is None:
            await send_msg(
                ctx,
                content="Guild-only command.",
                ephemeral=True,
            )
            return

        author_id = ctx.author.id
        guild = ctx.guild

        prompt_embed = request_embed(
            ctx=ctx,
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
        )

        view = ThreeButtonView(
            author_id=author_id,
            primary="Enable",
            secondary="Disable",
            cancel="Abort",
        ).start()

        prompt_msg = await send_msg(
            ctx,
            embed=prompt_embed,
            view=view,
        )

        if ctx.interaction:
            view.message = await ctx.interaction.original_response()
        else:
            view.message = prompt_msg

        await view.wait()

        if view.value is None or view.value == "cancel":
            cancelled = request_embed(
                ctx=ctx,
                title="Maintenance Cancelled",
                description="No changes were made.",
            )
            cancelled.color = discord.Color.red()
            await view.message.edit(embed=cancelled, view=None)
            return

        everyone = guild.default_role
        channels = list(guild.channels)
        total = len(channels)

        mode = "ON" if view.value == "primary" else "OFF"
        allow_view = view.value == "secondary"

        progress_view = CancelProgressView(timeout=None)

        progress_embed = request_embed(
            ctx=ctx,
            title=f"Maintenance Mode: {mode}",
            description=self._progress_bar(0, total) + "\nETA: calculating...",
        )

        progress_msg = await send_msg(
            ctx,
            embed=progress_embed,
            view=progress_view,
        )

        if ctx.interaction:
            progress_view.message = await ctx.interaction.original_response()
        else:
            progress_view.message = progress_msg

        alpha = 0.2
        avg_per_channel: float | None = None
        last_channel_time = time.monotonic()
        processed = 0
        last_update = last_channel_time

        for channel in channels:
            if progress_view.cancelled:
                progress_embed.title = "Maintenance Cancelled"
                progress_embed.color = discord.Color.red()
                progress_embed.description = self._progress_bar(processed, total) + "\nOperation cancelled mid-way."
                await progress_view.message.edit(embed=progress_embed, view=None)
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
                await progress_view.message.edit(embed=progress_embed)
                last_update = now

        final_state = "Enabled" if mode == "ON" else "Disabled"
        progress_embed.title = f"Maintenance {final_state}"
        progress_embed.description = self._progress_bar(total, total)
        progress_embed.color = discord.Color.green()

        await progress_view.message.edit(embed=progress_embed, view=None)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Maintenance(bot))
