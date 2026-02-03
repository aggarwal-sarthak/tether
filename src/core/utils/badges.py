import discord

from src.constants.emojis import USER_BADGE_EMOJIS


def format_user_badges(member: discord.Member) -> str:
    flags = member.public_flags.all()
    badges = [USER_BADGE_EMOJIS[flag] for flag in flags if flag in USER_BADGE_EMOJIS]

    return " ".join(badges) if badges else "None"
