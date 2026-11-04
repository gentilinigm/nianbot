import discord
import psutil
import os
from discord import app_commands
from discord.ext import commands
from discord.ext.commands import errors
from utils import utils, dataIO
from utils import permissions

# todo fix missing permissions alert
# improved errors handler?


class errorsHandler(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.config = dataIO.get_Info("config.json")
        self.process = psutil.Process(os.getpid())

        self.__old_on_error = bot.on_error
        bot.on_error = self.on_error

    def cog_unload(self):
        self.bot.on_error = self.__old_on_error

    async def on_error(self, event_method, *args, **kwargs):
        print(f'Error in on_{event_method}')
        print(event_method.error)

    @commands.Cog.listener()
    async def on_command_error(self, ctx, err):
        if isinstance(err, errors.HybridCommandError):
            err = err.original  # errors raised by the slash side (e.g. invalid option)

        if ctx.interaction is not None:
            return await self.on_slash_error(ctx, err)

        if isinstance(err, errors.CommandNotFound) and ctx.prefix and ctx.prefix.startswith('<@'):
            return  # "@Mio hi" is a chat message (auto-answers), not a typo'd command

        if not isinstance(ctx.channel, discord.channel.DMChannel) and ctx.channel.id != 684786580937900043:
            if not any(role.id in self.config.moderator_roles for role in ctx.author.roles) and not await permissions.check_guild_permissions(ctx, {'ban_members': True}):
                return

        if isinstance(err, errors.MissingRequiredArgument) or isinstance(err, errors.BadArgument):
            await ctx.send(f'Invalid argument')

        elif isinstance(err, errors.MissingPermissions):
            pass

        elif isinstance(err, errors.CommandInvokeError):
            error = err.original

            if "2000 or fewer" in str(err) and len(ctx.message.clean_content) > 1900:
                return await ctx.send(
                    f"You attempted to make the command display more than 2,000 characters...\n"
                    f"Both error and command will be ignored."
                )

            print(error)

        elif isinstance(err, errors.CommandNotFound):
            await ctx.send(
                f'Command not found'
            )

        elif isinstance(err, errors.CommandOnCooldown):
            await ctx.send(f"This command is on cooldown... try again in {err.retry_after:.2f} seconds.")

        elif isinstance(err, errors.CheckFailure):
            pass

    async def on_slash_error(self, ctx, err):
        # Slash commands must always get an answer, otherwise Discord shows "The application did not respond".
        # Replies are ephemeral (only the user sees them), so they don't spam channels.
        if isinstance(err, errors.CommandOnCooldown):
            text = f"This command is on cooldown... try again in {err.retry_after:.2f} seconds."
        elif isinstance(err, errors.CheckFailure):
            text = "You can't use this command here."
        elif isinstance(err, (errors.BadArgument, errors.MissingRequiredArgument, app_commands.AppCommandError)):
            text = "Invalid argument"
        else:
            print(f"error in /{ctx.command}:", getattr(err, 'original', err))
            text = "Something went wrong, please tell the devs."

        try:
            await ctx.send(text, ephemeral=True)
        except discord.HTTPException:
            pass


async def setup(bot):
    await bot.add_cog(errorsHandler(bot))
