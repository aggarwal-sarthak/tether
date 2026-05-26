from __future__ import annotations

from discord.ext import commands

from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.services.henrik import HenrikClient
from src.core.storage.users import (
    get_user_valorant,
    set_user_valorant,
    unset_user_valorant,
)
from src.core.utils.riot import parse_riot_id
from src.core.utils.send import defer_interaction, send_msg


class VAccount(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @property
    def henrik(self) -> HenrikClient:
        return self.bot.henrik

    @commands.hybrid_group(
        name="vaccount",
        description="Manage your saved Valorant account",
        aliases=["valacc", "vacc", "valorantaccount"],
        invoke_without_command=True,
        ignore_extra=False,
    )
    @require_permissions()
    @hybrid_cooldown(1, 300)
    async def vaccount(self, ctx: commands.Context) -> None:
        embed = request_embed(
            ctx=ctx,
            title="Valorant Account",
            description="Subcommands: `set`, `view`, `remove`",
        )

        await send_msg(
            ctx,
            embed=embed,
            ephemeral=ctx.interaction is not None,
        )

    @vaccount.command(name="set")
    @require_permissions()
    @hybrid_cooldown(1, 300)
    async def set_account(
        self,
        ctx: commands.Context,
        *,
        riot: str,
    ) -> None:
        await defer_interaction(ctx)

        parsed = parse_riot_id(riot)

        if parsed is None:
            return

        riot_name, riot_tag = parsed

        account = await self.henrik.get_account(
            riot_name,
            riot_tag,
        )

        if account is None or account.get("data") is None:
            embed = request_embed(
                ctx=ctx,
                title="Account Not Found",
                description="The account does not exist or is private.",
            )
            await send_msg(ctx, embed=embed, ephemeral=True)
            return

        data = account["data"]

        puuid = data["puuid"]
        region = data.get("region")
        platforms = data.get("platforms") or []

        if not platforms:
            embed = request_embed(
                ctx=ctx,
                title="No Platform Data",
                description="This account has no platform information.",
            )
            await send_msg(ctx, embed=embed, ephemeral=True)
            return

        platform = platforms[0]

        await set_user_valorant(
            self.bot,
            ctx.author.id,
            {
                "puuid": puuid,
                "region": region,
                "platform": platform,
                "name": riot_name,
                "tag": riot_tag,
            },
        )

        embed = request_embed(
            ctx=ctx,
            title="Account Saved",
            description=f"Saved `{riot_name}#{riot_tag}` as your default Valorant account.",
        )

        await send_msg(ctx, embed=embed, ephemeral=True)

    @vaccount.command(name="view")
    @require_permissions()
    @hybrid_cooldown(1, 30)
    async def view_account(self, ctx: commands.Context) -> None:
        await defer_interaction(ctx)

        valorant = await get_user_valorant(self.bot, ctx.author.id)

        if not valorant:
            embed = request_embed(
                ctx=ctx,
                title="No Account Saved",
                description="Save a Valorant account first.",
            )
            await send_msg(ctx, embed=embed, ephemeral=True)
            return

        embed = request_embed(
            ctx=ctx,
            title="Saved Valorant Account",
            description=f"**{valorant['name']}#{valorant['tag']}**",
        )

        embed.add_field(
            name="Region",
            value=valorant["region"],
            inline=True,
        )

        embed.add_field(
            name="Platform",
            value=valorant["platform"],
            inline=True,
        )

        embed.add_field(
            name="PUUID",
            value=valorant["puuid"],
            inline=False,
        )

        await send_msg(ctx, embed=embed, ephemeral=True)

    @vaccount.command(name="remove")
    @require_permissions()
    @hybrid_cooldown(1, 300)
    async def remove_account(self, ctx: commands.Context) -> None:
        await defer_interaction(ctx)

        removed = await unset_user_valorant(self.bot, ctx.author.id)

        if not removed:
            embed = request_embed(
                ctx=ctx,
                title="Nothing to Remove",
                description="You do not have a saved account.",
            )
            await send_msg(ctx, embed=embed, ephemeral=True)
            return

        embed = request_embed(
            ctx=ctx,
            title="Account Removed",
            description="Your saved Valorant account has been removed.",
        )

        await send_msg(ctx, embed=embed, ephemeral=True)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(VAccount(bot))
