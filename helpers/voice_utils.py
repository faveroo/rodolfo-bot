import asyncio
import logging
import discord

logger = logging.getLogger("voice")


async def ensure_voice_connection(bot, channel: discord.VoiceChannel):
    """Garante uma única conexão de voz por guild, sem reentrar em chamadas concorrentes."""
    if not isinstance(channel, discord.VoiceChannel):
        raise TypeError("channel precisa ser um discord.VoiceChannel")

    if not hasattr(bot, "voice_connecting"):
        bot.voice_connecting = {}

    guild_id = channel.guild.id
    state = bot.voice_connecting

    permissions = channel.permissions_for(channel.guild.me)
    if not permissions.connect:
        raise PermissionError("O bot não tem permissão para entrar neste canal de voz.")
    if not permissions.speak:
        raise PermissionError("O bot não tem permissão para falar neste canal de voz.")

    if state.get(guild_id):
        await asyncio.sleep(0.5)
        current = channel.guild.voice_client
        if current and current.is_connected():
            if current.channel != channel:
                await current.move_to(channel)
            return current

    state[guild_id] = True
    try:
        current = channel.guild.voice_client

        if current and current.is_connected():
            if current.channel != channel:
                logger.info("Movendo o bot de %s para %s", current.channel.name if current.channel else "?", channel.name)
                await current.move_to(channel)
            return current

        if current and not current.is_connected():
            logger.warning("Conexão antiga encontrada em estado inválido; desconectando antes de reconectar")
            await current.disconnect(force=True)
            await asyncio.sleep(0.5)

        logger.info("Conectando o bot ao canal %s", channel.name)
        try:
            return await asyncio.wait_for(
                channel.connect(reconnect=False, self_deaf=True, self_mute=False, timeout=15.0),
                timeout=20.0,
            )
        except discord.errors.ConnectionClosed as exc:
            logger.exception("Conexão de voz rejeitada pelo Discord (4017) no canal %s", channel.name)
            raise RuntimeError("O Discord rejeitou a conexão de voz do bot. Verifique token, permissões e configuração do bot no portal.") from exc
        except Exception:
            logger.exception("Falha ao conectar no canal de voz %s", channel.name)
            raise
    finally:
        state[guild_id] = False
