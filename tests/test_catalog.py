import os
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import discord
from discord.ext import commands

from bot import RodolfoBot
from custom.CustomHelp import help_catalog
from helpers.calculator import calculate


class CalculatorTests(unittest.TestCase):
    def test_arithmetic(self):
        self.assertEqual(calculate("(2 + 3) * 4"), 20)
        self.assertEqual(calculate("-2 + 2**3 % 5"), 1)
        self.assertEqual(calculate("9 // 2"), 4)
        self.assertAlmostEqual(calculate("9 / 2"), 4.5)

    def test_rejects_nonnumeric_or_excessive_input(self):
        for expression in ("", "2 / 0", "2 ** 17", "1e99", "4 +",
                           "n + 2", "'texto'", "funcao(2)", "1 + " * 35 + "1"):
            with self.subTest(expression=expression):
                with self.assertRaises(ValueError):
                    calculate(expression)


class CatalogTests(unittest.IsolatedAsyncioTestCase):
    async def test_all_extensions_register_both_modes_and_legacy_aliases(self):
        with patch.dict(os.environ, {"GOOGLE_API_KEY": "", "ENABLE_MESSAGE_CONTENT": "true"}):
            async with RodolfoBot() as bot:
                await bot.load_command_extensions()
                self.assertEqual(len(bot.extensions), 13)
                prefix = set(bot.all_commands)
                slash = {command.name for command in bot.tree.get_commands()}
                self.assertTrue({
                    "help", "ajuda", "balance", "saldo", "money", "temperatura", "temp",
                    "temperature", "openWeather", "calculator", "calc", "ping",
                    "dados", "escolher", "enquete", "play", "remind", "clear",
                } <= prefix)
                self.assertEqual(slash, {"ajuda", "saldo", "clima", "number", "ping", "calc",
                                         "dados", "escolher", "enquete"})
                for name in ("dados", "escolher", "enquete", "saldo", "clima", "calc", "ping"):
                    self.assertIsInstance(bot.get_command(name), commands.HybridCommand)
                p = help_catalog(bot, "prefixo")
                s = help_catalog(bot, "slash")
                p_fields = " ".join(x.value for x in p.fields)
                s_fields = " ".join(x.value for x in s.fields)
                self.assertIn("`!dados`", p_fields)
                self.assertNotIn("`/dados`", p_fields)
                self.assertIn("`/dados`", s_fields)
                self.assertNotIn("`!dados`", s_fields)
                self.assertNotIn("reseteconomy", p_fields)
                self.assertLess(len(help_catalog(bot)), 6000)

    async def test_sync_off_and_guild_sync_do_not_touch_global_commands(self):
        bot = RodolfoBot()
        with patch.object(bot, "load_command_extensions", new=AsyncMock()) as load:
            with patch.object(bot.tree, "sync", new=AsyncMock(return_value=[])) as sync:
                with patch.object(bot.tree, "copy_global_to") as copy:
                    with patch.dict(os.environ, {"SYNC_SLASH_COMMANDS": "false"}):
                        await bot.setup_hook()
                        load.assert_awaited_once()
                        sync.assert_not_awaited()
                    with patch.dict(os.environ, {"SYNC_SLASH_COMMANDS": "true", "DISCORD_TEST_GUILD_ID": "123"}):
                        await bot.setup_hook()
                        copy.assert_called_once_with(guild=discord.Object(id=123))
                        sync.assert_awaited_once_with(guild=discord.Object(id=123))
        await bot.close()

    async def test_ban_applies_to_native_and_hybrid_slash_entrypoint(self):
        bot = RodolfoBot()
        i = SimpleNamespace(guild_id=456, user=object(), response=SimpleNamespace(send_message=AsyncMock()))
        with patch("bot.is_user_banned", new=AsyncMock(return_value=True)) as banned:
            self.assertFalse(await bot.tree.interaction_check(i))
            banned.assert_awaited_once_with(i.user)
            self.assertTrue(i.response.send_message.await_args.kwargs["ephemeral"])
        await bot.close()
