from __future__ import annotations

import urllib.parse

import aiohttp
import discord
from discord.ext import commands

from src.constants.emojis import MESSAGE_EMOJIS
from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import defer_interaction, send_msg

_TRANSLATE_URL = "https://translate.googleapis.com/translate_a/single"
_MAX_TEXT = 1500

_LANG_NAMES: dict[str, str] = {
    "af": "Afrikaans",
    "sq": "Albanian",
    "am": "Amharic",
    "ar": "Arabic",
    "hy": "Armenian",
    "az": "Azerbaijani",
    "eu": "Basque",
    "be": "Belarusian",
    "bn": "Bengali",
    "bs": "Bosnian",
    "bg": "Bulgarian",
    "ca": "Catalan",
    "ceb": "Cebuano",
    "zh": "Chinese",
    "zh-cn": "Chinese (Simplified)",
    "zh-tw": "Chinese (Traditional)",
    "co": "Corsican",
    "hr": "Croatian",
    "cs": "Czech",
    "da": "Danish",
    "nl": "Dutch",
    "en": "English",
    "eo": "Esperanto",
    "et": "Estonian",
    "fi": "Finnish",
    "fr": "French",
    "fy": "Frisian",
    "gl": "Galician",
    "ka": "Georgian",
    "de": "German",
    "el": "Greek",
    "gu": "Gujarati",
    "ht": "Haitian Creole",
    "ha": "Hausa",
    "haw": "Hawaiian",
    "he": "Hebrew",
    "hi": "Hindi",
    "hmn": "Hmong",
    "hu": "Hungarian",
    "is": "Icelandic",
    "ig": "Igbo",
    "id": "Indonesian",
    "ga": "Irish",
    "it": "Italian",
    "ja": "Japanese",
    "jv": "Javanese",
    "kn": "Kannada",
    "kk": "Kazakh",
    "km": "Khmer",
    "ko": "Korean",
    "ku": "Kurdish",
    "ky": "Kyrgyz",
    "lo": "Lao",
    "la": "Latin",
    "lv": "Latvian",
    "lt": "Lithuanian",
    "lb": "Luxembourgish",
    "mk": "Macedonian",
    "mg": "Malagasy",
    "ms": "Malay",
    "ml": "Malayalam",
    "mt": "Maltese",
    "mi": "Maori",
    "mr": "Marathi",
    "mn": "Mongolian",
    "my": "Myanmar",
    "ne": "Nepali",
    "no": "Norwegian",
    "ny": "Nyanja",
    "or": "Odia",
    "ps": "Pashto",
    "fa": "Persian",
    "pl": "Polish",
    "pt": "Portuguese",
    "pa": "Punjabi",
    "ro": "Romanian",
    "ru": "Russian",
    "sm": "Samoan",
    "gd": "Scots Gaelic",
    "sr": "Serbian",
    "st": "Sesotho",
    "sn": "Shona",
    "sd": "Sindhi",
    "si": "Sinhala",
    "sk": "Slovak",
    "sl": "Slovenian",
    "so": "Somali",
    "es": "Spanish",
    "su": "Sundanese",
    "sw": "Swahili",
    "sv": "Swedish",
    "tl": "Filipino",
    "tg": "Tajik",
    "ta": "Tamil",
    "tt": "Tatar",
    "te": "Telugu",
    "th": "Thai",
    "tr": "Turkish",
    "tk": "Turkmen",
    "uk": "Ukrainian",
    "ur": "Urdu",
    "ug": "Uyghur",
    "uz": "Uzbek",
    "vi": "Vietnamese",
    "cy": "Welsh",
    "xh": "Xhosa",
    "yi": "Yiddish",
    "yo": "Yoruba",
    "zu": "Zulu",
}


_NAME_TO_CODE: dict[str, str] = {name.lower(): code for code, name in _LANG_NAMES.items()}


def _lang_name(code: str) -> str:
    return _LANG_NAMES.get(code.lower(), code.upper())


def _resolve_lang(value: str) -> str:
    """Return language code from a code ('es') or full name ('Spanish')."""
    v = value.strip().lower()
    if v in _LANG_NAMES:
        return v
    return _NAME_TO_CODE.get(v, v)


async def _translate(text: str, target: str, source: str = "auto") -> tuple[str, str]:
    params = {
        "client": "gtx",
        "sl": source,
        "tl": target,
        "dt": "t",
        "q": text,
    }
    async with (
        aiohttp.ClientSession() as session,
        session.get(
            _TRANSLATE_URL,
            params=params,
            timeout=aiohttp.ClientTimeout(total=10),
        ) as resp,
    ):
        if resp.status != 200:
            msg = f"HTTP {resp.status}"
            raise RuntimeError(msg)
        data = await resp.json(content_type=None)

    translated = "".join(part[0] for part in data[0] if part[0])
    detected = data[2] if len(data) > 2 and data[2] else source
    return translated, detected


class Translate(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="translate",
        description="Translate text to another language",
        aliases=["tr", "trans"],
        ignore_extra=False,
    )
    @require_permissions()
    @hybrid_cooldown(1, 5)
    async def translate(
        self,
        ctx: commands.Context,
        target: str,
        *,
        text: str,
    ) -> None:
        await defer_interaction(ctx)

        target = _resolve_lang(target)

        if len(text) > _MAX_TEXT:
            embed = request_embed(
                ctx=ctx,
                title="Text Too Long",
                description=f"{MESSAGE_EMOJIS.failed} Text must be under {_MAX_TEXT} characters.",
            )
            await send_msg(ctx, embed=embed)
            return

        try:
            result, detected = await _translate(text, target)
        except Exception as exc:
            embed = request_embed(
                ctx=ctx,
                title="Translation Failed",
                description=f"{MESSAGE_EMOJIS.failed} `{exc}`",
            )
            await send_msg(ctx, embed=embed)
            return

        embed = request_embed(
            ctx=ctx,
            title="Translation",
        )
        embed.add_field(
            name=f"From - {_lang_name(detected)}",
            value=f"```{text[:1000]}```",
            inline=False,
        )
        embed.add_field(
            name=f"To - {_lang_name(target)}",
            value=f"```{result[:1000]}```",
            inline=False,
        )
        await send_msg(ctx, embed=embed)

    @translate.error
    async def translate_error(self, ctx: commands.Context, error: commands.CommandError) -> None:
        if isinstance(error, commands.MissingRequiredArgument):
            embed = request_embed(
                ctx=ctx,
                title="Usage",
                description=(
                    "`translate <language> <text>`\n\n"
                    "**Examples:**\n"
                    "`translate es Hello world` → Spanish\n"
                    "`translate fr Good morning` → French\n"
                    "`translate ja こんにちは` → Japanese\n\n"
                    "Use language codes: `en` `es` `fr` `de` `ja` `zh` `hi` `ar` ..."
                ),
            )
            await send_msg(ctx, embed=embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Translate(bot))
