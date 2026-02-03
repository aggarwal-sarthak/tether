from discord import Embed
from discord.utils import utcnow

from src.constants.colors import EMBED_COLOR


def base_embed(
    *,
    title: str | None = None,
    description: str | None = None,
) -> Embed:
    embed = Embed(
        title=title,
        description=description,
        color=EMBED_COLOR,
        timestamp=utcnow(),
    )

    return embed
