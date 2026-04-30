import discord

from src.constants.emojis import USER_BADGE_EMOJIS


def format_user_badges(user: discord.Member | discord.User) -> str:
    badges = [emoji for flag in user.public_flags.all() if (emoji := USER_BADGE_EMOJIS.get(flag))]
    return " ".join(badges) if badges else "None"
