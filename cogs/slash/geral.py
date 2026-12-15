import random

import discord
from discord import app_commands
from discord.ext import commands

from custom.CustomHelp import help_catalog


class GeralSlash(commands.Cog, name="Geral slash"):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="number", description="Sorteia um número de 1 a 100.")
    async def number(self, interaction: discord.Interaction):
        await interaction.response.send_message(f"Seu número aleatório é: {random.randint(1, 100)}")

    @app_commands.command(name="ajuda", description="Lista os comandos por modalidade e categoria.")
    @app_commands.choices(modo=[
        app_commands.Choice(name="Todos", value="todos"),
        app_commands.Choice(name="Prefixo (!)", value="prefixo"),
        app_commands.Choice(name="Slash (/)", value="slash"),
    ])
    async def ajuda(self, interaction: discord.Interaction, modo: app_commands.Choice[str] | None = None):
        await interaction.response.send_message(
            embed=help_catalog(self.bot, modo.value if modo else "todos"), ephemeral=True
        )


async def setup(bot: commands.Bot):
    await bot.add_cog(GeralSlash(bot))
