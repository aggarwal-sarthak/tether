from __future__ import annotations

import discord

from src.config.env import INVITE_URL, SUPPORT_SERVER_URL, VOTE_URL, WEBAPP_URL


class HelpLinksView(discord.ui.View):
    def __init__(self) -> None:
        super().__init__(timeout=None)
        self.add_item(discord.ui.Button(label="Invite", url=INVITE_URL, style=discord.ButtonStyle.link))
        self.add_item(discord.ui.Button(label="Support", url=SUPPORT_SERVER_URL, style=discord.ButtonStyle.link))
        self.add_item(discord.ui.Button(label="Vote", url=VOTE_URL, style=discord.ButtonStyle.link))
        if WEBAPP_URL:
            self.add_item(discord.ui.Button(label="Website", url=WEBAPP_URL, style=discord.ButtonStyle.link))
