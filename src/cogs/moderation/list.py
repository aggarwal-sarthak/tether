import discord
from discord.ext import commands

from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import send_msg
from src.core.views.pagination import SimplePagination


class List(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_group(
        name="list",
        invoke_without_command=True,
        description="List guild specific information",
        ignore_extra=False,
    )
    @require_permissions(author=["administrator"])
    @hybrid_cooldown(1, 15)
    async def list_(self, ctx: commands.Context) -> None:
        embed = request_embed(
            ctx=ctx,
            title="List",
        )
        embed.add_field(name="Roles", value="`list roles`", inline=False)
        embed.add_field(name="Members", value="`list members`", inline=False)
        embed.add_field(name="Bots", value="`list bots`", inline=False)
        embed.add_field(name="Admins", value="`list admins`", inline=False)
        embed.add_field(name="Boosters", value="`list boosters`", inline=False)
        embed.add_field(name="Emojis", value="`list emojis`", inline=False)
        embed.add_field(name="Text Channels", value="`list text`", inline=False)
        embed.add_field(name="Voice Channels", value="`list vc`", inline=False)

        await send_msg(ctx, embed=embed)

    @list_.command(name="roles")
    async def list_roles(self, ctx: commands.Context) -> None:
        data = ctx.guild.roles[::-1]
        pages = self.build_pages(
            ctx,
            [f"{r.mention} `{r.id}`" for r in data],
            f"Roles . {len(data)}",
        )
        await SimplePagination(pages=pages).start(
            ctx,
            ephemeral=ctx.interaction is not None,
        )

    @list_.command(name="members")
    async def list_members(self, ctx: commands.Context) -> None:
        data = ctx.guild.members
        pages = self.build_pages(
            ctx,
            [f"{m.mention} `{m.id}`" for m in data],
            f"Members . {len(data)}",
        )
        await SimplePagination(pages=pages).start(
            ctx,
            ephemeral=ctx.interaction is not None,
        )

    @list_.command(name="bots")
    async def list_bots(self, ctx: commands.Context) -> None:
        data = [m for m in ctx.guild.members if m.bot]
        pages = self.build_pages(
            ctx,
            [f"{m.mention} `{m.id}`" for m in data],
            f"Bots . {len(data)}",
        )
        await SimplePagination(pages=pages).start(
            ctx,
            ephemeral=ctx.interaction is not None,
        )

    @list_.command(name="admins")
    async def list_admins(self, ctx: commands.Context) -> None:
        data = [m for m in ctx.guild.members if m.guild_permissions.administrator and not m.bot]
        pages = self.build_pages(
            ctx,
            [f"{m.mention} `{m.id}`" for m in data],
            f"Admins . {len(data)}",
        )
        await SimplePagination(pages=pages).start(
            ctx,
            ephemeral=ctx.interaction is not None,
        )

    @list_.command(name="boosters")
    async def list_boosters(self, ctx: commands.Context) -> None:
        data = ctx.guild.premium_subscribers
        pages = self.build_pages(
            ctx,
            [f"{m.mention} `{m.id}`" for m in data],
            f"Boosters . {len(data)}",
        )
        await SimplePagination(pages=pages).start(
            ctx,
            ephemeral=ctx.interaction is not None,
        )

    @list_.command(name="emojis")
    async def list_emojis(self, ctx: commands.Context) -> None:
        data = ctx.guild.emojis

        if not data:
            await ctx.reply(
                "No emojis found in this server",
                ephemeral=ctx.interaction is not None,
            )
            return

        pages = self.build_pages(
            ctx,
            [f"{e} `{e.name}`" for e in data],
            f"Emojis . {len(data)}",
        )

        await SimplePagination(pages=pages).start(
            ctx,
            ephemeral=ctx.interaction is not None,
        )

    @list_.command(name="text")
    async def list_text_channels(self, ctx: commands.Context) -> None:
        data = ctx.guild.text_channels
        pages = self.build_pages(
            ctx,
            [c.mention for c in data],
            f"Text Channels . {len(data)}",
        )
        await SimplePagination(pages=pages).start(
            ctx,
            ephemeral=ctx.interaction is not None,
        )

    @list_.command(name="vc")
    async def list_voice_channels(self, ctx: commands.Context) -> None:
        data = ctx.guild.voice_channels
        pages = self.build_pages(
            ctx,
            [c.mention for c in data],
            f"Voice Channels . {len(data)}",
        )
        await SimplePagination(pages=pages).start(
            ctx,
            ephemeral=ctx.interaction is not None,
        )

    def build_pages(
        self,
        ctx: commands.Context,
        lines: list[str],
        title: str,
    ) -> list[discord.Embed]:
        pages: list[discord.Embed] = []

        for i in range(0, len(lines), 20):
            embed = request_embed(
                ctx=ctx,
                title=title,
                description="\n".join(f"**{j + 1}.** {line}" for j, line in enumerate(lines[i : i + 20], start=i)),
            )
            pages.append(embed)

        return pages


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(List(bot))
