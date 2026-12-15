import logging

import discord
from discord import app_commands
from discord.ext import commands

log = logging.getLogger(__name__)


def install_error_handlers(bot: commands.Bot):
    @bot.event
    async def on_command_error(ctx, error):
        if ctx.command and ctx.command.has_error_handler():
            return
        if ctx.cog and ctx.cog.has_error_handler():
            return
        if isinstance(error, commands.MissingPermissions):
            message = "🚫 Você não tem as permissões exigidas por este comando."
        elif isinstance(error, commands.BotMissingPermissions):
            message = "🚫 Estou sem uma permissão necessária neste canal."
        elif isinstance(error, commands.CommandOnCooldown):
            message = f"⏳ Aguarde {error.retry_after:.1f}s antes de tentar novamente."
        elif isinstance(error, (commands.MissingRequiredArgument, commands.UserInputError)):
            message = f"Argumentos inválidos. Consulte `!ajuda {ctx.command}`."
        elif isinstance(error, commands.NoPrivateMessage):
            message = "Este comando só pode ser usado em um servidor."
        elif isinstance(error, commands.CommandNotFound):
            return
        elif isinstance(error, commands.CheckFailure):
            return
        else:
            log.warning("Falha no comando %s (%s)", ctx.command, type(error).__name__)
            message = "Não consegui executar o comando agora. Tente novamente mais tarde."
        await ctx.send(message, ephemeral=True, allowed_mentions=discord.AllowedMentions.none())

    @bot.tree.error
    async def on_app_command_error(interaction, error):
        if isinstance(error, app_commands.CommandOnCooldown):
            message = f"⏳ Aguarde {error.retry_after:.1f}s antes de tentar novamente."
        elif isinstance(error, app_commands.CheckFailure):
            if interaction.response.is_done():
                return
            message = "Você não pode usar este comando neste contexto."
        else:
            log.warning("Falha no comando slash (%s).", type(error).__name__)
            message = "Não consegui executar o comando agora. Tente novamente mais tarde."
        send = interaction.followup.send if interaction.response.is_done() else interaction.response.send_message
        await send(message, ephemeral=True, allowed_mentions=discord.AllowedMentions.none())
