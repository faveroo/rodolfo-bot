import logging
import os

import discord
from discord import app_commands
from discord.ext import commands
from dotenv import load_dotenv

from custom.CustomHelp import CustomHelp
from database import is_user_banned
from handlers.global_errors import install_error_handlers

logger = logging.getLogger("rodolfo")

# Explicit inventory: one entry per extension, never two callbacks for the same command.
EXTENSIONS = {
    "prefix": (
        "economy", "fun", "games", "geral", "moderation", "logs",
        "music", "owner", "utilidades", "voiceTTS",
    ),
    "slash": ("geral",),
    "hybrid": ("essenciais", "interacao"),
}


def flag(key: str, default: bool = False) -> bool:
    value = os.getenv(key)
    return default if value is None else value.strip().lower() in {"1", "true", "yes"}


class RodolfoTree(app_commands.CommandTree):
    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.guild_id is not None and await is_user_banned(interaction.user):
            await interaction.response.send_message("⛔ Você está banido de usar o bot.", ephemeral=True)
            return False
        return True


class RodolfoBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        privileged = flag("ENABLE_PRIVILEGED_INTENTS")
        intents.message_content = flag("ENABLE_MESSAGE_CONTENT", privileged)
        intents.members = privileged
        intents.presences = privileged
        super().__init__(command_prefix="!", intents=intents, help_command=CustomHelp(), tree_cls=RodolfoTree)
        self.add_check(self.prefix_ban_check)
        install_error_handlers(self)

    async def load_command_extensions(self):
        for mode, modules in EXTENSIONS.items():
            for module in modules:
                path = f"cogs.{mode}.{module}"
                if path not in self.extensions:
                    await self.load_extension(path)
        if os.getenv("GOOGLE_API_KEY") and "cogs.prefix.IA" not in self.extensions:
            try:
                await self.load_extension("cogs.prefix.IA")
            except commands.ExtensionError as exc:
                logger.warning("Cog opcional de IA não foi carregado (%s).", type(exc).__name__)

    async def setup_hook(self):
        # setup_hook runs once per login, not on every gateway reconnect.
        await self.load_command_extensions()
        if not flag("SYNC_SLASH_COMMANDS", True):
            return
        guild_value = os.getenv("DISCORD_TEST_GUILD_ID", "").strip()
        try:
            guild = discord.Object(id=int(guild_value)) if guild_value else None
        except ValueError:
            logger.error("DISCORD_TEST_GUILD_ID deve ser numérico; sincronização ignorada.")
            return
        if guild is not None:
            self.tree.copy_global_to(guild=guild)
        try:
            synced = await self.tree.sync(guild=guild)
        except discord.HTTPException as exc:
            logger.error("Falha na sincronização slash (HTTP %s).", exc.status)
        else:
            logger.info("%s comandos slash sincronizados (%s).", len(synced), guild or "global")

    async def prefix_ban_check(self, ctx: commands.Context) -> bool:
        # Hybrid slash invocations were already checked in RodolfoTree.
        if ctx.interaction is not None or ctx.guild is None:
            return True
        if await is_user_banned(ctx.author):
            await ctx.send("⛔ Você está banido de usar o bot.")
            return False
        return True

    async def on_ready(self):
        await self.change_presence(activity=discord.Game("Explorando o Universo"))
        logger.info("Bot conectado como %s.", self.user)
        if not self.intents.message_content:
            logger.info("Prefixo textual desativado. Para habilitar, use ENABLE_MESSAGE_CONTENT e ative Message Content no Discord.")

    async def on_voice_state_update(self, member, before, after):
        if self.user and member.id == self.user.id:
            left = before.channel.name if before.channel else None
            joined = after.channel.name if after.channel else None
            logger.info("Estado de voz do bot alterado: %s -> %s", left, joined)


def main():
    load_dotenv()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    token = os.getenv("TOKEN")
    if not token:
        raise SystemExit("Configure TOKEN no ambiente antes de iniciar.")
    RodolfoBot().run(token, log_handler=None)


if __name__ == "__main__":
    main()
