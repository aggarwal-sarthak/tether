from __future__ import annotations

import aiohttp
from discord.ext import commands

from src.constants.emojis import MESSAGE_EMOJIS
from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import defer_interaction, send_msg

_GEOCODE_URL = "https://nominatim.openstreetmap.org/search"
_WEATHER_URL = "https://api.open-meteo.com/v1/forecast"
_HEADERS = {"User-Agent": "TetherBot/1.0"}

_WMO_CODES: dict[int, tuple[str, str]] = {
    0: ("Clear Sky", "☀️"),
    1: ("Mainly Clear", "🌤️"),
    2: ("Partly Cloudy", "⛅"),
    3: ("Overcast", "☁️"),
    45: ("Fog", "🌫️"),
    48: ("Icy Fog", "🌫️"),
    51: ("Light Drizzle", "🌦️"),
    53: ("Drizzle", "🌦️"),
    55: ("Heavy Drizzle", "🌧️"),
    61: ("Light Rain", "🌧️"),
    63: ("Rain", "🌧️"),
    65: ("Heavy Rain", "🌧️"),
    71: ("Light Snow", "🌨️"),
    73: ("Snow", "❄️"),
    75: ("Heavy Snow", "❄️"),
    77: ("Snow Grains", "🌨️"),
    80: ("Light Showers", "🌦️"),
    81: ("Showers", "🌧️"),
    82: ("Heavy Showers", "⛈️"),
    85: ("Snow Showers", "🌨️"),
    86: ("Heavy Snow Showers", "❄️"),
    95: ("Thunderstorm", "⛈️"),
    96: ("Thunderstorm w/ Hail", "⛈️"),
    99: ("Thunderstorm w/ Heavy Hail", "⛈️"),
}

_WIND_DIRS = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]


def _wmo(code: int) -> tuple[str, str]:
    return _WMO_CODES.get(code, ("Unknown", "🌡️"))


def _wind_dir(deg: float) -> str:
    return _WIND_DIRS[round(deg / 45) % 8]


def _uv_label(uv: float) -> str:
    if uv < 3:
        return "Low"
    if uv < 6:
        return "Moderate"
    if uv < 8:
        return "High"
    if uv < 11:
        return "Very High"
    return "Extreme"


async def _geocode(session: aiohttp.ClientSession, city: str) -> tuple[float, float, str] | None:
    params = {"q": city, "format": "json", "limit": 1}
    async with session.get(_GEOCODE_URL, params=params, headers=_HEADERS) as resp:
        if resp.status != 200:
            return None
        data = await resp.json()

    if not data:
        return None

    result = data[0]
    lat = float(result["lat"])
    lon = float(result["lon"])
    display = result.get("display_name", city).split(",")[0].strip()
    return lat, lon, display


async def _fetch_weather(session: aiohttp.ClientSession, lat: float, lon: float) -> dict:
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": "temperature_2m,apparent_temperature,relative_humidity_2m,weather_code,wind_speed_10m,wind_direction_10m,uv_index,precipitation,cloud_cover,visibility",
        "wind_speed_unit": "kmh",
        "timezone": "auto",
    }
    async with session.get(_WEATHER_URL, params=params, headers=_HEADERS) as resp:
        if resp.status != 200:
            msg = f"HTTP {resp.status}"
            raise RuntimeError(msg)
        return await resp.json()


class Weather(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="weather",
        description="Get current weather for a city",
        aliases=["w", "forecast"],
        ignore_extra=False,
    )
    @require_permissions()
    @hybrid_cooldown(1, 10)
    async def weather(self, ctx: commands.Context, *, city: str) -> None:
        await defer_interaction(ctx)

        async with aiohttp.ClientSession() as session:
            geo = await _geocode(session, city)
            if geo is None:
                embed = request_embed(
                    ctx=ctx,
                    title="Location Not Found",
                    description=f"{MESSAGE_EMOJIS.failed} No results for `{city}`. Try a more specific location name.",
                )
                await send_msg(ctx, embed=embed)
                return

            lat, lon, place = geo

            try:
                data = await _fetch_weather(session, lat, lon)
            except RuntimeError as exc:
                embed = request_embed(
                    ctx=ctx,
                    title="Weather Unavailable",
                    description=f"{MESSAGE_EMOJIS.failed} `{exc}`",
                )
                await send_msg(ctx, embed=embed)
                return

        cur = data["current"]
        tz = data.get("timezone", "UTC")

        temp: float = cur["temperature_2m"]
        feels: float = cur["apparent_temperature"]
        humidity: int = cur["relative_humidity_2m"]
        wmo_code: int = cur["weather_code"]
        wind_spd: float = cur["wind_speed_10m"]
        wind_deg: float = cur["wind_direction_10m"]
        uv: float = cur.get("uv_index", 0)
        precip: float = cur.get("precipitation", 0)
        cloud: int = cur.get("cloud_cover", 0)
        vis: float = cur.get("visibility", 0)

        condition, emoji = _wmo(wmo_code)
        wind_label = _wind_dir(wind_deg)
        uv_label = _uv_label(uv)
        temp_f = temp * 9 / 5 + 32
        feels_f = feels * 9 / 5 + 32
        vis_km = vis / 1000

        embed = request_embed(
            ctx=ctx,
            title=f"{emoji} {place}",
            description=f"**{condition}** · {tz.replace('_', ' ')}",
        )
        embed.add_field(name="Temperature", value=f"`{temp:.1f}°C` / `{temp_f:.1f}°F`", inline=True)
        embed.add_field(name="Feels Like", value=f"`{feels:.1f}°C` / `{feels_f:.1f}°F`", inline=True)
        embed.add_field(name="Humidity", value=f"`{humidity}%`", inline=True)
        embed.add_field(name="Wind", value=f"`{wind_spd:.0f} km/h {wind_label}`", inline=True)
        embed.add_field(name="UV Index", value=f"`{uv:.1f}` ({uv_label})", inline=True)
        embed.add_field(name="Cloud Cover", value=f"`{cloud}%`", inline=True)
        embed.add_field(name="Precipitation", value=f"`{precip:.1f} mm`", inline=True)
        embed.add_field(name="Visibility", value=f"`{vis_km:.1f} km`", inline=True)

        await send_msg(ctx, embed=embed)

    @weather.error
    async def weather_error(self, ctx: commands.Context, error: commands.CommandError) -> None:
        if isinstance(error, commands.MissingRequiredArgument):
            embed = request_embed(
                ctx=ctx,
                title="Usage",
                description=("`weather <city>`\n\n**Examples:**\n`weather London`\n`weather New York`\n`weather Tokyo, Japan`"),
            )
            await send_msg(ctx, embed=embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Weather(bot))
