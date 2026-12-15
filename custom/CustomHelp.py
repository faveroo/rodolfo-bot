import discord
from discord.ext import commands


def help_catalog(bot: commands.Bot, mode: str = "todos") -> discord.Embed:
    """Build an index from registered commands, never a second command list."""
    embed = discord.Embed(
        title="📘 Comandos do Rodolfo",
        description="Veja os comandos por categoria. Use `!ajuda <comando>` para detalhes e atalhos.",
        color=discord.Color.dark_purple(),
    )
    prefix = {}
    if mode != "slash":
        for command in bot.commands:
            if not command.hidden:
                prefix.setdefault(command.cog_name or "Geral", []).append(f"`!{command.name}`")
    slash = {}
    if mode != "prefixo":
        for command in bot.tree.get_commands():
            binding = getattr(command, "binding", None)
            category = getattr(binding, "qualified_name", "Geral")
            slash.setdefault(category, []).append(f"`/{command.name}`")

    for header, groups in (("Prefixo · ", prefix), ("Slash · ", slash)):
        for category, names in sorted(groups.items()):
            # The current catalog is small; keep fields well under Discord's limits.
            text = " · ".join(sorted(names))
            if len(embed.fields) < 24 and len(embed) + len(category) + len(text) < 5700:
                embed.add_field(name=header + category, value=text[:1024], inline=False)
    if not embed.fields:
        embed.description = "Não há comandos registrados neste modo."
    elif not bot.intents.message_content and mode != "slash":
        embed.set_footer(text="O prefixo ! exige a intenção Message Content; use /ajuda se estiver desativada.")
    return embed


class CustomHelp(commands.HelpCommand):
    def __init__(self):
        super().__init__(command_attrs={"aliases": ["ajuda"], "help": "Mostra comandos e atalhos."})

    async def send_bot_help(self, mapping):
        await self.get_destination().send(embed=help_catalog(self.context.bot))

    async def send_command_help(self, command):
        if command.hidden:
            await self.send_error_message("Comando não encontrado.")
            return
        embed = discord.Embed(
            title=f"Ajuda: {command.qualified_name}",
            description=command.help or command.description or "Sem descrição.",
            color=discord.Color.dark_purple(),
        )
        usage = f"{self.context.clean_prefix}{command.qualified_name} {command.signature}".rstrip()
        embed.add_field(name="Uso", value=f"`{usage}`", inline=False)
        if command.aliases:
            embed.add_field(name="Atalhos", value=", ".join(command.aliases), inline=False)
        if isinstance(command, commands.HybridCommand) and command.app_command:
            embed.add_field(name="Também disponível como slash", value=f"`/{command.app_command.name}`", inline=False)
        await self.get_destination().send(embed=embed)

    async def send_cog_help(self, cog):
        cmds = [cmd for cmd in cog.get_commands() if not cmd.hidden]
        await self._send_commands(cog.qualified_name, cmds)

    async def send_group_help(self, group):
        if group.hidden:
            await self.send_error_message("Comando não encontrado.")
            return
        await self._send_commands(group.qualified_name, list(group.commands))

    async def _send_commands(self, name, cmds):
        lines = []
        for cmd in cmds:
            if not cmd.hidden:
                lines.append(
                    f"`{self.context.clean_prefix}{cmd.qualified_name}` · {cmd.short_doc or 'Sem descrição'}"
                )
        desc = "\n".join(sorted(lines))[:4000] or "Nenhum comando listado."
        await self.get_destination().send(embed=discord.Embed(title=name, description=desc))

    async def send_error_message(self, error):
        await self.get_destination().send(error[:1800], allowed_mentions=discord.AllowedMentions.none())
