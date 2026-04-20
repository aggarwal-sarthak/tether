from discord import Color, Embed
from discord.utils import utcnow

from src.constants.colors import EMBED_COLOR


def base_embed(
    *,
    title: str | None = None,
    description: str | None = None,
    color: Color | int | None = None,
) -> Embed:
    return Embed(
        title=title,
        description=description,
        color=color if color is not None else EMBED_COLOR,
        timestamp=utcnow(),
    )
