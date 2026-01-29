from types import SimpleNamespace

from discord import UserFlags

SYSTEM_EMOJIS = SimpleNamespace(
    success="✅",
    failed="❌",
    loading="⏳",
    warning="⚠️",
)

USER_BADGE_EMOJIS: dict[UserFlags, str] = {
    UserFlags.staff: "<:staff:1466359505297215582>",
    UserFlags.partner: "<:partner:1466359503393128526>",
    UserFlags.hypesquad: "<:hypesquad:1466359501144854528>",
    UserFlags.bug_hunter: "<:bug_hunter:1466359498997371048>",
    UserFlags.mfa_sms: "",
    UserFlags.premium_promo_dismissed: "",
    UserFlags.hypesquad_bravery: "<:hypesquad_bravery:1466341595933708489>",
    UserFlags.hypesquad_brilliance: "<:hypesquad_brilliance:1466341591521296518>",
    UserFlags.hypesquad_balance: "<:hypesquad_balance:1466341593819643905>",
    UserFlags.early_supporter: "<:early_supporter:1466360238998556695>",
    UserFlags.team_user: "",
    UserFlags.system: "<:system:1466364903894814979>",
    UserFlags.has_unread_urgent_messages: "",
    UserFlags.bug_hunter_level_2: "<:bug_hunter_level_2:1466359496862334997>",
    UserFlags.verified_bot: "<:verified_bot:1466364713599504477>",
    UserFlags.verified_bot_developer: "<:verified_bot_developer:1466361158268096625>",
    UserFlags.discord_certified_moderator: "<:discord_certified_moderator:1466361272210559141>",
    UserFlags.bot_http_interactions: "",
    UserFlags.spammer: "",
    UserFlags.active_developer: "<:active_developer:1466340565174980761>",
}

SERVER_EMOJIS = SimpleNamespace(
    owner="<:server_owner:1466366338346909727>",
    user="<:user:1466382115670196224>",
    bot="<:bot:1466382117666689044>",
)

MESSAGE_EMOJIS = SimpleNamespace(
    success="<:success:1466370749529981018>",
    failed="<:failed:1466370747323781140>",
    warning="<:warning:1466373854589882558>",
)
