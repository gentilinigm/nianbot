import asyncio
import discord
from discord.ext import commands
from utils import dataIO
from utils.help_format import HelpFormat
from core.nianbot import NianBot
import os


async def main():
    config = dataIO.get_Info('config.json')

    intents = discord.Intents.default()
    intents.members = True
    intents.message_content = True  # TODO: turn off once everyone uses / and @MioChan (then remove from the portal)

    bot = NianBot(
        # "@MioChan <command>" keeps working without the Message Content intent; ">" only while it's on
        command_prefix=commands.when_mentioned_or(*config.prefix),
        prefix=config.prefix,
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
