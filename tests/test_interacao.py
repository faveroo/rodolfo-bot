import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import discord
from discord.ext import commands

from cogs.hybrid.interacao import Interacao, parse_dice, parse_options, setup


class ParserTests(unittest.TestCase):
    def test_valid_dice_expressions(self):
        for expression, expected in (
            ("d6", (1, 6)),
            (" 3D20 ", (3, 20)),
            ("20", (1, 20)),
            ("20 d 1000", (20, 1000)),
        ):
            with self.subTest(expression=expression):
                self.assertEqual(parse_dice(expression), expected)

    def test_invalid_or_over_budget_dice_expressions(self):
        for expression in ("", "0d6", "21d6", "1d1", "2d1001", "d6+4", "⒉d6"):
            with self.subTest(expression=expression):
                with self.assertRaises(ValueError):
                    parse_dice(expression)

    def test_choices_strip_and_collapse_whitespace(self):
        self.assertEqual(
            parse_options("  Modo   normal | Difícil  ", max_length=55),
            ["Modo normal", "Difícil"],
        )

    def test_invalid_choices_are_rejected(self):
        for value in (
            "a",
            "a||b",
            "a| ",
            "Luz|LUZ",
            "Ｃafé|Café",
            "a|" + "x" * 56,
            "a|" + "🧩" * 28,
            "|".join(map(str, range(11))),
        ):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    parse_options(value, max_length=55)


class HybridCommandTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.bot = commands.Bot(command_prefix="!", intents=discord.Intents.none())
        self.addAsyncCleanup(self.bot.close)
        await setup(self.bot)
        self.cog = self.bot.get_cog("Interação")

    def context(self, *, user_polls=True, bot_polls=True, slash=False):
        return SimpleNamespace(
            interaction=object() if slash else None,
            permissions=discord.Permissions(send_polls=user_polls),
            bot_permissions=discord.Permissions(send_polls=bot_polls),
            send=AsyncMock(),
        )

    async def test_same_commands_register_both_prefix_and_slash(self):
        for name in ("dados", "escolher", "enquete"):
            with self.subTest(name=name):
                prefix = self.bot.get_command(name)
                self.assertIsInstance(prefix, commands.HybridCommand)
                self.assertIs(self.bot.tree.get_command(name), prefix.app_command)

    @patch("cogs.hybrid.interacao.random.randint", side_effect=[2, 6])
    async def test_dados_sends_each_roll_and_sum(self, randint):
        ctx = self.context()
        await self.cog.dados.callback(self.cog, ctx, expressao="2d6")
        self.assertEqual(randint.call_count, 2)
        ctx.send.assert_awaited_once()
        self.assertIn("2 + 6 = **8**", ctx.send.await_args.args[0])
        self.assertEqual(ctx.send.await_args.kwargs["allowed_mentions"].to_dict(), {"parse": []})

    @patch("cogs.hybrid.interacao.random.choice", return_value="@everyone *xadrez*")
    async def test_escolher_escapes_mentions_and_formatting(self, _choice):
        ctx = self.context()
        await self.cog.escolher.callback(self.cog, ctx, opcoes="@everyone *xadrez* | futebol")
        ctx.send.assert_awaited_once()
        message = ctx.send.await_args.args[0]
        self.assertNotIn("@everyone", message)
        self.assertIn(r"\*xadrez\*", message)
        self.assertTrue(ctx.send.await_args.kwargs["suppress_embeds"])

    async def test_invalid_slash_argument_gets_private_feedback(self):
        ctx = self.context(slash=True)
        await self.cog.dados.callback(self.cog, ctx, expressao="2d1")
        self.assertTrue(ctx.send.await_args.kwargs["ephemeral"])

    async def test_enquete_sends_native_poll(self):
        ctx = self.context(slash=True)
        await self.cog.enquete.callback(self.cog, ctx, "Qual jogo?", opcoes="Xadrez | Futebol")
        ctx.send.assert_awaited_once()
        sent = ctx.send.await_args.kwargs["poll"]
        self.assertIsInstance(sent, discord.Poll)
        self.assertEqual(sent.question, "Qual jogo?")
        self.assertEqual([answer.text for answer in sent.answers], ["Xadrez", "Futebol"])
        self.assertEqual(sent.duration.total_seconds(), 86400)
        self.assertFalse(sent.multiple)
        self.assertEqual(ctx.send.await_args.kwargs["allowed_mentions"].to_dict(), {"parse": []})

    async def test_enquete_checks_user_and_bot_permissions(self):
        for user_polls, bot_polls in ((False, True), (True, False)):
            with self.subTest(user=user_polls, bot=bot_polls):
                ctx = self.context(user_polls=user_polls, bot_polls=bot_polls)
                await self.cog.enquete.callback(self.cog, ctx, "Qual jogo?", opcoes="Xadrez | Futebol")
                ctx.send.assert_awaited_once()
                self.assertIn("permissão", ctx.send.await_args.args[0])
                self.assertNotIn("poll", ctx.send.await_args.kwargs)


if __name__ == "__main__":
    unittest.main()
