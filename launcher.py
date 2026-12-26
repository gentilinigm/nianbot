import asyncio
import discord
from discord.ext import commands
from utils.help_format import HelpFormat
from core.nianbot import NianBot
import os


async def main():
    intents = discord.Intents.default()
    intents.members = True

    bot = NianBot(
        # no Message Content intent: Discord only sends us the text of messages that mention the bot
        command_prefix=commands.when_mentioned,
        command_attrs=dict(hidden=True),
        case_insensitive=True,
        help_command=HelpFormat(),
        intents=intents
    )

    await bot.discover_exts('cogs')
    # bot.load_extension('jishaku')
    await bot.start(os.getenv('token'))

loop = asyncio.get_event_loop()
loop.run_until_complete(main())
