import discord
import os
import asyncio
import logging
from discord.utils import utcnow, snowflake_time
import time
from custom.CustomHelp import CustomHelp
from database import is_user_banned
from handlers.global_errors import setup_global_error_handler
from discord.ext import commands
from discord import app_commands
from dotenv import load_dotenv

logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(name)s: %(message)s')
logger = logging.getLogger("bot")

# Carrega variáveis de ambiente
load_dotenv()
token = os.getenv("TOKEN")

# Lista de cogs para carregar
COGS = [
    'cogs.prefix.economy',
    'cogs.slash.economy',
    'cogs.prefix.fun',
    'cogs.prefix.games',
    'cogs.prefix.geral',
    'cogs.slash.geral',
    'cogs.prefix.moderation',
    'cogs.prefix.logs',
    'cogs.prefix.music',
    'cogs.prefix.owner',
    'cogs.prefix.utilidades',
    'cogs.slash.utilidades',
    'cogs.prefix.voiceTTS',
    'cogs.prefix.IA'
]

intents = discord.Intents.default()
intents.guilds = True
intents.reactions = True
intents.messages = True
intents.bans = True
intents.guild_messages = True

# Intents privilegiados: precisam estar habilitados no portal do Discord.
# Mantemos isso desativado por padrão para evitar o erro 4017.
enable_privileged_intents = os.getenv("ENABLE_PRIVILEGED_INTENTS", "false").lower() in {"1", "true", "yes"}
if enable_privileged_intents:
    intents.message_content = True
    intents.members = True
    intents.presences = True

if enable_privileged_intents:
    print("⚠️ Intents privilegiados habilitados manualmente.")
else:
    print("ℹ️ Intents privilegiados desativados por padrão para evitar o erro 4017.")

help_cmd = CustomHelp()
help_cmd.aliases = ['ajuda']

bot = commands.Bot(
    command_prefix="!",
    intents=intents,
    help_command=help_cmd # CustomHelp
)

# ------------------------------------------------
# Evento bot pronto
# ------------------------------------------------


@bot.check
async def global_ban_check(ctx):
    if ctx.guild is None:
        return True
    
    if await is_user_banned(ctx.author):
        await ctx.send("⛔ Você está banido de usar o bot.")
        return False

    return True

@bot.event
async def on_ready():
    await bot.change_presence(
        activity=discord.Activity(
            type=discord.ActivityType.playing,
            name="Explorando o Universo"
        )
    )

    # Registra alias do help
    if "ajuda" not in [cmd.name for cmd in bot.commands]:
        bot.all_commands["ajuda"] = bot.all_commands["help"]

    print(f"🤖 Bot conectado como {bot.user}")

    try:
        synced = await bot.tree.sync()
        print(f"✅ {len(synced)} comando(s) slash sincronizados")
    except Exception as e:
        print(f"❌ Erro ao sincronizar slash commands: {e}")


@bot.event
async def on_voice_state_update(member, before, after):
    if member.id != bot.user.id:
        return

    before_channel = before.channel.name if before.channel else None
    after_channel = after.channel.name if after.channel else None
    logger.info("Estado de voz do bot alterado: %s -> %s", before_channel, after_channel)


@bot.event
async def on_disconnect():
    logger.warning("Bot desconectado do gateway do Discord.")


@bot.event
async def on_error(event_method, *args, **kwargs):
    logger.exception("Erro não tratado no evento %s", event_method)

    # Sincroniza slash commands
# ------------------------------------------------
# Slash command: /ping
# ------------------------------------------------
@bot.tree.command(name="ping", description="Responde com Pong!")
async def ping(interaction: discord.Interaction):
    t1 = snowflake_time(interaction.id)
    msg = await interaction.response.send_message("Calculando...", ephemeral=False)
    msg = await interaction.original_response()
    t2 = snowflake_time(msg.id)

    # print("t1:", t1)
    # print("t2:", t2)
    # print((t2 - t1))
    # print((t2 - t1).total_seconds())
    delay = (t2 - t1).total_seconds() * 1000

    await interaction.edit_original_response(
        content=(
            f"🏓 Pong!\n"
            f"Latência API: `{round(bot.latency * 1000)} ms`\n"
            f"Latência Slash (invocação → resposta): `{round(delay)} ms`"
        )
    )

# ------------------------------------------------
# Inicia o bot
# ------------------------------------------------
async def main():
    print("\n🔄 Iniciando carregamento dos cogs...")
    for cog in COGS:
        try:
            print(f"⚙️ Carregando {cog}...")
            await bot.load_extension(cog)
            print(f"✅ Cog {cog} carregado com sucesso!")
        except Exception as e:
            print(f"❌ Erro ao carregar {cog}: {e}")

            
    await setup_global_error_handler(bot)
    await bot.start(token)


if __name__ == "__main__":
    asyncio.run(main())
