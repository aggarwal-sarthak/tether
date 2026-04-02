import discord
from discord.ext import commands

from src.config.env import OWNER_IDS
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import send_msg
from src.core.views.pagination import SimplePagination


class Servers(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="servers",
        description="View all servers the bot is in",
        ignore_extra=False,
    )
    @require_permissions()
    async def servers(self, ctx: commands.Context) -> None:
        if ctx.interaction:
            await ctx.interaction.response.defer(thinking=True, ephemeral=True)

        if ctx.author.id not in OWNER_IDS:
            return

        guilds = sorted(
            self.bot.guilds,
            key=lambda g: g.member_count or 0,
            reverse=True,
        )

        if not guilds:
            embed = request_embed(
                ctx=ctx,
                title="Servers",
                description="The bot is not in any servers",
            )
            await send_msg(ctx, embed=embed)
            return

        pages: list[discord.Embed] = []

        for i in range(0, len(guilds), 20):
            chunk = guilds[i : i + 20]

            description = "\n".join(
                f"**{i + j + 1}.** {g.name} . `{g.id}` . `{g.member_count}` (`{sum(m.status != discord.Status.offline for m in g.members)}`)"
                for j, g in enumerate(chunk)
            )

            embed = request_embed(
                ctx=ctx,
                title=f"Bot Servers . {len(guilds)}",
                description=description,
            )

            pages.append(embed)

        await SimplePagination(pages=pages).start(
            ctx,
            ephemeral=ctx.interaction is not None,
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Servers(bot))
