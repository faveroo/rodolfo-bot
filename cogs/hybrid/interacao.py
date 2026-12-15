"""Comandos híbridos de interação, sem banco ou serviços externos."""

from datetime import timedelta
import random
import re
from unicodedata import normalize

import discord
from discord import app_commands
from discord.ext import commands


_DICE_PATTERN = re.compile(r"(?:(\d{1,2})?\s*[dD]\s*)?(\d{1,4})", re.ASCII)
_NO_MENTIONS = discord.AllowedMentions.none()


def parse_dice(expression: str) -> tuple[int, int]:
    """Parse 2d6, d20 or 20; bound both dice count and sides."""
    token = expression.strip()
    match = _DICE_PATTERN.fullmatch(token) if len(token) <= 12 else None
    if match is None:
        raise ValueError("Use uma expressão como `2d6`, `d20` ou `20`.")
    count = int(match[1] or 1)
    sides = int(match[2])
    if not (1 <= count <= 20 and 2 <= sides <= 1000):
        raise ValueError("Role de 1 a 20 dados, cada um com 2 a 1.000 lados.")
    return count, sides


def _discord_len(label: str) -> int:
    # Conservative bound for text containing supplementary Unicode characters.
    return len(label.encode("utf-16-le")) // 2


def _unique_key(label: str) -> str:
    return normalize("NFKC", label).casefold()


def parse_options(
    raw: str, *, max_length: int, max_count: int = 10
) -> list[str]:
    """Split on pipes, rejecting missing, oversized and repeated choices."""
    options = [" ".join(option.split()) for option in raw.split("|", max_count)]
    if not (2 <= len(options) <= max_count) or not all(options):
        raise ValueError(
            f"Separe de 2 a {max_count} opções com `|`, sem deixar opções vazias."
        )
    if any(_discord_len(option) > max_length for option in options):
        raise ValueError(f"Cada opção pode ter até {max_length} caracteres.")
    if len({_unique_key(option) for option in options}) != len(options):
        raise ValueError("Use opções diferentes, sem repetir.")
    return options


async def _feedback(ctx: commands.Context, message: str) -> None:
    await ctx.send(
        message, ephemeral=ctx.interaction is not None,
        allowed_mentions=_NO_MENTIONS,
    )


class Interacao(commands.Cog, name="Interação"):
    """Dados, escolhas aleatórias e enquetes do Discord."""

    @commands.hybrid_command(
        name="dados",
        description="Rola dados. Ex.: 2d6, d20 ou 20.",
        usage="[expressão]",
    )
    @app_commands.describe(expressao="Quantidade e lados, como 2d6 ou d20 (padrão: d6)")
    @commands.cooldown(1, 4, commands.BucketType.user)
    async def dados(self, ctx: commands.Context, *, expressao: str = "d6") -> None:
        try:
            count, sides = parse_dice(expressao)
        except ValueError as error:
            await _feedback(ctx, str(error))
            return

        rolls = [random.randint(1, sides) for _ in range(count)]
        result = " + ".join(map(str, rolls))
        await ctx.send(
            f"🎲 **{count}d{sides}:** {result} = **{sum(rolls)}**",
            allowed_mentions=_NO_MENTIONS,
        )

    @commands.hybrid_command(
        name="escolher",
        description="Sorteia uma opção da lista. Separe as opções com |.",
        usage="<opção A | opção B>",
    )
    @app_commands.describe(opcoes="De 2 a 10 opções, separadas por |")
    @commands.cooldown(1, 4, commands.BucketType.user)
    async def escolher(self, ctx: commands.Context, *, opcoes: str) -> None:
        try:
            options = parse_options(opcoes, max_length=100)
        except ValueError as error:
            await _feedback(ctx, str(error))
            return

        result = discord.utils.escape_markdown(
            discord.utils.escape_mentions(random.choice(options)), ignore_links=False,
        )
        await ctx.send(
            f"🎯 Rodolfo escolheu: **{result}**",
            allowed_mentions=_NO_MENTIONS,
            suppress_embeds=True,
        )

    @commands.hybrid_command(
        name="enquete",
        description="Cria uma enquete nativa de 24 horas, com um voto por pessoa.",
        usage='"<pergunta>" <opção A | opção B>',
    )
    @app_commands.describe(pergunta="Pergunta da enquete", opcoes="De 2 a 10 opções, separadas por |")
    @app_commands.guild_only()
    @commands.guild_only()
    @commands.cooldown(1, 30, commands.BucketType.user)
    async def enquete(
        self, ctx: commands.Context, pergunta: str, *, opcoes: str
    ) -> None:
        if not ctx.permissions.send_polls:
            await _feedback(ctx, "Você precisa da permissão de enviar enquetes neste canal.")
            return
        if not ctx.bot_permissions.send_polls:
            await _feedback(ctx, "O Rodolfo precisa da permissão de enviar enquetes neste canal.")
            return

        question = discord.utils.escape_mentions(" ".join(pergunta.split()))
        try:
            if not question or _discord_len(question) > 300:
                raise ValueError("A pergunta deve ter entre 1 e 300 caracteres.")
            options = [
                discord.utils.escape_mentions(option)
                for option in parse_options(opcoes, max_length=55)
            ]
            if any(_discord_len(option) > 55 for option in options):
                raise ValueError("Cada opção pode ter até 55 caracteres.")
        except ValueError as error:
            await _feedback(ctx, str(error))
            return

        poll = discord.Poll(question, duration=timedelta(hours=24), multiple=False)
        for option in options:
            poll.add_answer(text=option)
        await ctx.send(poll=poll, allowed_mentions=_NO_MENTIONS)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Interacao())
