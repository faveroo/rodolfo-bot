import logging
import math
import os
import re

import discord
import httpx
from discord import app_commands
from discord.ext import commands

from database import get_currency, get_localizacao
from helpers.calculator import calculate

log = logging.getLogger(__name__)


class Essenciais(commands.Cog, name="Essenciais"):
    @commands.hybrid_command(name="ping", description="Mostra a latência do bot.")
    async def ping(self, ctx: commands.Context):
        latency = ctx.bot.latency
        gateway = f"{round(latency * 1000)} ms" if math.isfinite(latency) else "indisponível"
        if ctx.interaction is None:
            await ctx.send(f"🏓 Pong! Gateway: `{gateway}`.")
            return
        message = await ctx.send(f"🏓 Pong! Gateway: `{gateway}`.")
        elapsed = max(0, round((message.created_at - ctx.interaction.created_at).total_seconds() * 1000))
        await message.edit(content=f"🏓 Pong! Gateway: `{gateway}`. Resposta slash: `{elapsed} ms`.")

    @commands.hybrid_command(
        name="saldo", aliases=["balance", "money"], description="Mostra seu saldo ou o de outro membro."
    )
    @app_commands.describe(member="Membro a consultar. Por padrão, mostra o seu saldo.")
    async def saldo(self, ctx: commands.Context, member: discord.Member | None = None):
        await ctx.defer()
        user = member or ctx.author
        balance = await get_currency(user)
        embed = discord.Embed(
            title=f"Saldo de {user.display_name}",
            description=f"💰 {user.mention} tem **{balance:,}** moedas.",
            color=discord.Color.green(),
        )
        await ctx.send(embed=embed, allowed_mentions=discord.AllowedMentions.none())

    @commands.hybrid_command(
        name="clima", aliases=["temperatura", "temp", "temperature", "openWeather"],
        description="Mostra a temperatura e a umidade de uma cidade.",
    )
    @app_commands.describe(local="Cidade ou local desejado.")
    @commands.cooldown(3, 15, commands.BucketType.user)
    async def clima(self, ctx: commands.Context, *, local: str | None = None):
        key = os.environ.get("WEATHER_KEY")
        if not key:
            await ctx.send("O clima ainda não foi configurado.", ephemeral=True)
            return
        await ctx.defer()
        place = (local or await get_localizacao(ctx.author) or "").strip()
        if not 1 <= len(place) <= 100:
            await ctx.send("Informe uma cidade com até 100 caracteres.", ephemeral=True)
            return
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                geo = await client.get(
                    "https://api.openweathermap.org/geo/1.0/direct",
                    params={"q": place, "limit": 1, "appid": key},
                )
                geo.raise_for_status()
                results = geo.json()
                if not results:
                    await ctx.send("Cidade não encontrada. Tente incluir o país.", ephemeral=True)
                    return
                point = results[0]
                response = await client.get(
                    "https://api.openweathermap.org/data/2.5/weather",
                    params={"lat": point["lat"], "lon": point["lon"], "appid": key,
                            "units": "metric", "lang": "pt"},
                )
                response.raise_for_status()
                weather = response.json()
            summary = weather["weather"][0]
            embed = discord.Embed(
                title=f"🌡 Clima em {weather['name']}, {weather['sys']['country']}"[:256],
                description=summary["description"].capitalize()[:1000],
                color=discord.Color.from_rgb(25, 89, 132),
            )
            embed.add_field(name="Temperatura", value=f"{weather['main']['temp']} °C")
            embed.add_field(name="Umidade", value=f"{weather['main']['humidity']}%")
            if re.fullmatch(r"[0-9]{2}[dn]", summary["icon"]):
                embed.set_thumbnail(url=f"https://openweathermap.org/img/wn/{summary['icon']}@2x.png")
        except (httpx.HTTPError, ValueError, KeyError, TypeError, IndexError) as exc:
            log.warning("Consulta de clima falhou (%s)", type(exc).__name__)
            await ctx.send("Não consegui consultar o clima agora. Tente novamente.", ephemeral=True)
            return
        await ctx.send(embed=embed, allowed_mentions=discord.AllowedMentions.none())

    @commands.hybrid_command(
        name="calc", aliases=["calculator"], description="Calcula uma expressão matemática simples."
    )
    @app_commands.describe(expression="Por exemplo: (2 + 3) * 4")
    async def calc(self, ctx: commands.Context, *, expression: str):
        try:
            result = calculate(expression)
        except ValueError:
            await ctx.send("Use números, parênteses e operadores matemáticos (por exemplo, `(2 + 3) * 4`).",
                           ephemeral=True)
            return
        await ctx.send(f"🧮 Resultado: `{result}`", allowed_mentions=discord.AllowedMentions.none())


async def setup(bot: commands.Bot):
    await bot.add_cog(Essenciais())
