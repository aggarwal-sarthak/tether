import datetime

import discord
from discord.ext import commands

from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import send_msg
from src.core.views.pagination import SimplePagination

IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))


class List(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    async def _list_members(
        self,
        ctx: commands.Context,
        predicate,
        title: str,
        role: discord.Role | None = None,
    ) -> None:
        source = role.members if role else ctx.guild.members
        data = [m for m in source if predicate(m)]

        if not data:
            await ctx.reply(
                "No members found",
                ephemeral=ctx.interaction is not None,
            )
            return

        pages = self.build_pages(
            ctx,
            [f"{m.mention} `{m.id}`" for m in data],
            f"{title} . {len(data)}",
        )

        await SimplePagination(pages=pages).start(
            ctx,
            ephemeral=ctx.interaction is not None,
        )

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
        embed.add_field(name="Oldest Accounts", value="`list oldest [count]`", inline=False)

        await send_msg(ctx, embed=embed)

    @list_.command(name="roles")
    async def list_roles(self, ctx: commands.Context) -> None:
        if ctx.interaction:
            await ctx.interaction.response.defer(thinking=True, ephemeral=True)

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
    async def list_members(
        self,
        ctx: commands.Context,
        role: discord.Role | None = None,
    ) -> None:
        if ctx.interaction:
            await ctx.interaction.response.defer(thinking=True, ephemeral=True)

        title = f"Members in {role.name}" if role else "Members"

        await self._list_members(
            ctx,
            predicate=lambda m: True,
            title=title,
            role=role,
        )

    @list_.command(name="bots")
    async def list_bots(
        self,
        ctx: commands.Context,
        role: discord.Role | None = None,
    ) -> None:
        if ctx.interaction:
            await ctx.interaction.response.defer(thinking=True, ephemeral=True)

        title = f"Bots in {role.name}" if role else "Bots"

        await self._list_members(
            ctx,
            predicate=lambda m: m.bot,
            title=title,
            role=role,
        )

    @list_.command(name="admins")
    async def list_admins(
        self,
        ctx: commands.Context,
        role: discord.Role | None = None,
    ) -> None:
        if ctx.interaction:
            await ctx.interaction.response.defer(thinking=True, ephemeral=True)

        title = f"Admins in {role.name}" if role else "Admins"

        await self._list_members(
            ctx,
            predicate=lambda m: m.guild_permissions.administrator and not m.bot,
            title=title,
            role=role,
        )

    @list_.command(name="boosters")
    async def list_boosters(
        self,
        ctx: commands.Context,
        role: discord.Role | None = None,
    ) -> None:
        if ctx.interaction:
            await ctx.interaction.response.defer(thinking=True, ephemeral=True)

        title = f"Boosters in {role.name}" if role else "Boosters"

        await self._list_members(
            ctx,
            predicate=lambda m: m.premium_since is not None,
            title=title,
            role=role,
        )

    @list_.command(name="emojis")
    async def list_emojis(self, ctx: commands.Context) -> None:
        if ctx.interaction:
            await ctx.interaction.response.defer(thinking=True, ephemeral=True)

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
        if ctx.interaction:
            await ctx.interaction.response.defer(thinking=True, ephemeral=True)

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
        if ctx.interaction:
            await ctx.interaction.response.defer(thinking=True, ephemeral=True)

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

    @list_.command(name="oldest")
    async def list_oldest(
        self,
        ctx: commands.Context,
        count: int = 10,
    ) -> None:
        if ctx.interaction:
            await ctx.interaction.response.defer(thinking=True, ephemeral=True)

        count = max(1, min(count, 25))

        members = sorted(
            (m for m in ctx.guild.members if not m.bot),
            key=lambda m: m.created_at,
        )[:count]

        if not members:
            await send_msg(ctx, content="No members found.")
            return

        lines: list[str] = []
        for i, member in enumerate(members, start=1):
            created = member.created_at.astimezone(IST)
            lines.append(f"**{i}.** {member.mention} - {discord.utils.format_dt(created, 'D')} ({discord.utils.format_dt(created, 'R')})")

        pages = self.build_pages(
            ctx,
            lines,
            f"Oldest Accounts · Top {len(members)}",
            numbered=False,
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
        numbered: bool = True,
    ) -> list[discord.Embed]:
        pages: list[discord.Embed] = []

        for i in range(0, len(lines), 20):
            chunk = lines[i : i + 20]
            description = "\n".join(f"**{j + 1}.** {line}" for j, line in enumerate(chunk, start=i)) if numbered else "\n".join(chunk)
            embed = request_embed(
                ctx=ctx,
                title=title,
                description=description,
            )
            pages.append(embed)

        return pages


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(List(bot))
