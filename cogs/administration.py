import argparse
import asyncio
import os
import sys
import random
from typing import Literal
import discord
from discord import app_commands
from discord.ext import commands
from utils import permissions, utils, dataIO
from io import BytesIO


# todo improve lastid
# todo new class only for converters (in utils)?
# add guild_only ?

class MessageID(commands.Converter):
    async def convert(self, ctx, argument):
        try:
            m = await commands.MessageConverter().convert(ctx, argument)
        except commands.BadArgument:
            raise commands.BadArgument(f"{argument} is not a valid message link or ID.") from None
        else:
            return m


class Arguments(argparse.ArgumentParser):
    def error(self, message):
        raise RuntimeError(message)


class Administration(commands.Cog):

    def __init__(self, bot):
        self.bot = bot
        self.config = dataIO.get_Info("config.json")

    @commands.hybrid_command(
        name='load',
        help='Loads an extension.',
        description='The load command!',
        aliases=[],
    )
    @app_commands.default_permissions(manage_guild=True)
    @permissions.is_admin()
    async def _load(self, ctx, name: str):
        try:
            await self.bot.load_extension(f"cogs.{name}")
        except Exception as e:
            print(e)
            return await ctx.send(f"Failed: {e}", ephemeral=True)
        await ctx.send(f"Loaded extension **{name}.py**", ephemeral=True)

    @commands.hybrid_command(
        name='unload',
        help='Unloads an extension.',
        description='The unload command!',
        aliases=[],
    )
    @app_commands.default_permissions(manage_guild=True)
    @permissions.is_admin()
    async def _unload(self, ctx, name: str):
        try:
            await self.bot.unload_extension(f"cogs.{name}")
        except Exception as e:
            print(e)
            return await ctx.send(f"Failed: {e}", ephemeral=True)
        await ctx.send(f"Unloaded extension **{name}.py**", ephemeral=True)

    @commands.hybrid_command(
        name='reload',
        help='Reloads an extension.',
        description='The reload command!',
        aliases=[],
    )
    @app_commands.default_permissions(manage_guild=True)
    @permissions.is_admin()
    async def _reload(self, ctx, name: str):
        try:
            await self.bot.reload_extension(f"cogs.{name}")
        except Exception as e:
            print(e)
            return await ctx.send(f"Failed: {e}", ephemeral=True)
        await ctx.send(f"Reloaded extension **{name}.py**", ephemeral=True)

    @commands.hybrid_command(
        name='reloadall',
        help='Reloads all extensions.',
        description='The reload all command!',
        aliases=[],
    )
    @app_commands.default_permissions(manage_guild=True)
    @permissions.is_admin()
    async def _reloadall(self, ctx):
        await ctx.defer(ephemeral=True)
        error_collection = []
        for file in os.listdir("cogs"):
            if file.endswith(".py"):
                name = file[:-3]
                try:
                    await self.bot.reload_extension(f"cogs.{name}")
                except Exception as e:
                    error_collection.append(
                        [file, e]
                    )

        if error_collection:
            output = "\n".join([f"**{g[0]}** ```diff\n- {g[1]}```" for g in error_collection])
            print(f'reloaded all extensions, except: {output}')

        await ctx.send("Successfully reloaded all extensions", ephemeral=True)

    @commands.hybrid_command(
        name='reboot',
        help='Reboot the bot.',
        description='The reboot all command!',
        aliases=[],
    )
    @app_commands.default_permissions(manage_guild=True)
    @permissions.is_admin()
    async def reboot(self, ctx):
        await ctx.send('Rebooting now...')
        await asyncio.sleep(1)
        sys.exit(0)

    @commands.hybrid_command(
        name='dm',
        help='DM the user',
        description='The direct message command!',
        aliases=[],
    )
    @app_commands.default_permissions(manage_guild=True)
    @permissions.is_admin()
    async def _dm(self, ctx, user: discord.User, *, message: str):
        try:
            await user.send(message)
            await ctx.send(f"✉️ Sent a DM to **{user}**", ephemeral=True)
        except discord.Forbidden:
            await ctx.send("This user might be having DMs blocked or it's a bot account...", ephemeral=True)

    @commands.hybrid_command(
        name='say',
        help='Says a message in a text channel',
        description='The say command!',
        aliases=[],
    )
    @app_commands.default_permissions(manage_guild=True)
    @permissions.is_admin()
    async def _say(self, ctx, channel: discord.TextChannel, *, msg: str):
        await channel.send(msg)
        await utils.done(ctx)

    @commands.hybrid_command(
        name='send',
        help='<channel> <attachment>',
        description='Sends a file in a text channel',
        aliases=[],
    )
    @app_commands.default_permissions(manage_guild=True)
    @permissions.is_admin()
    async def _send(self, ctx, channel: discord.TextChannel, attachment: discord.Attachment):
        # attachments come in as a command option, so this doesn't need to read message content
        await ctx.defer(ephemeral=True)
        try:
            await channel.send(file=await attachment.to_file())
        except discord.HTTPException as e:
            print(e)
            return await ctx.send('Could not send the file...', ephemeral=True)
        await utils.done(ctx)

    @commands.hybrid_command(
        name='edit',
        help='edits a message, use message url instead of id',
        description='Edits one of my messages (use the message link)',
        aliases=[]
    )
    @app_commands.default_permissions(manage_guild=True)
    @permissions.is_admin()
    async def _edit(self, ctx, message: MessageID, *, text):

        if len(text) == 0:
            return await ctx.send('You need to insert some text', ephemeral=True)

        try:
            await message.edit(content=text)
        except discord.HTTPException as e:
            print(e)
            return await ctx.send("I can't edit that message (I can only edit my own messages)", ephemeral=True)
        await utils.done(ctx)

    @commands.hybrid_group(
        name='change',
        help='Changes a bot status',
        description='The change commands!',
        aliases=[],
    )
    @app_commands.default_permissions(manage_guild=True)
    @permissions.is_admin()
    async def change(self, ctx):
        if ctx.invoked_subcommand is None:
            await ctx.channel.send(f'you haven\'t specified the argument! type {ctx.prefix}help {ctx.command.name}')
            
    @change.command(
        name='playing',
        help='<activity>',
        description='Changes the playing status.',
        aliases=[],
    )
    @permissions.is_admin()
    async def _change_playing(self, ctx, *, playing: str):

        if self.config.playing_type == "listening":
            playing_type = 2
        elif self.config.playing_type == "watching":
            playing_type = 3
        else:
            playing_type = 0

        try:
            await self.bot.change_presence(
                activity=discord.Activity(type=playing_type, name=str(playing))  # todo remove cast
            )
            dataIO.change_value("config.json", "playing", playing)
            await ctx.send(f"Successfully changed playing status to **{playing}**", ephemeral=True)
        except Exception as e:
            await ctx.send(e)

    @change.command(
        name='status',
        help='<status>',
        description='Changes the bot status',
        aliases=[],
    )
    @permissions.is_admin()
    async def _change_status(self, ctx, status: Literal['online', 'idle', 'dnd', 'invisible']):

        if status == "idle":
            status_type = discord.Status.idle
        elif status == "dnd":
            status_type = discord.Status.dnd
        elif status == "offline":
            status_type = discord.Status.offline
        elif status == "invisible":
            status_type = discord.Status.invisible
        else:
            status_type = discord.Status.online

        try:
            await self.bot.change_presence(
                status=status_type
            )
            dataIO.change_value("config.json", "status_type", status)
            await ctx.send(f"Successfully changed status to **{status}**", ephemeral=True)
        except Exception as e:
            await ctx.send(e)

    @change.command(
        name='nickname',
        help='<new nickname>',
        description='Changes the nickname',
        aliases=[],
    )
    @permissions.is_admin()
    async def _change_nickname(self, ctx, *, name: str = None):
        try:
            await ctx.guild.me.edit(nick=name)
            if name:
                await ctx.send(f"Successfully changed nickname to **{name}**")
            else:
                await ctx.send("Successfully removed nickname")
        except Exception as err:
            await ctx.send(err)

    @commands.hybrid_group(
        name='lastid',
        help='shows/edit lastid of videos and tweets',
        description='The lastid commands!',
        aliases=[],
    )
    @app_commands.default_permissions(manage_guild=True)
    @permissions.is_admin()
    async def _lastid(self, ctx):
        if ctx.invoked_subcommand is None:
            await self._show_lastid(ctx)

    @_lastid.command(
        name='show',
        help='shows last ids',
        description='',
        aliases=[],
    )
    @permissions.is_admin()
    async def _show_lastid(self, ctx):
        loop = [f"last yt id: {self.bot.ww.last_youtube_id}", f"last tw id: {self.bot.ww.last_twitter_id}"]
        await utils.prettyResults(
            ctx, "name", f"Found **{len(loop)}** ids", loop
        )

    @_lastid.command(
        name='set',
        help='set youtube/twitter last id',
        description='',
        aliases=[],
    )
    @permissions.is_admin()
    async def _set_lastid(self, ctx, platform: Literal['youtube', 'twitter'], value: str):
        if platform == 'youtube':
            self.bot.ww.last_youtube_id = value
        else:
            self.bot.ww.last_twitter_id = value
        await utils.done(ctx)

    @commands.hybrid_command(
        name='update',
        help='Updates videos and tweets',
        description='Checks for new videos now',
        aliases=['up'],
    )
    @app_commands.default_permissions(manage_guild=True)
    @permissions.is_admin()
    async def _update(self, ctx):
        self.bot.ww.restart()
        await utils.done(ctx, "Checking for new videos now ✅")

    @commands.hybrid_command(
        name='iniroles',
        help='Gives anyone no faction',
        description='Gives No Faction to everyone without a faction',
        aliases=[],
    )
    @app_commands.default_permissions(manage_guild=True)
    @permissions.is_admin()
    async def _iniroles(self, ctx):
        await ctx.defer()
        members = ctx.guild.members
        faction_roles = [ctx.guild.get_role(role) for role in self.config.faction_roles]
        for member in members:
            if len(member.roles) == 1 or all(role not in faction_roles for role in member.roles):
                if not member.bot:
                    try:
                        await member.add_roles(faction_roles[-1])
                    except:
                        await ctx.send('Unable to update roles')
                        return
        await ctx.send('successfully updated roles')

    @commands.hybrid_command(
        name='reactionslistener',
        help='will add',
        description='Posts a giveaway in a channel, people react to join',
        aliases=["giveaway", "rlistener"]
    )
    @app_commands.default_permissions(manage_guild=True)
    @permissions.is_admin()
    async def _reactions_listener(self, ctx, name: str, channel: discord.TextChannel, *, text: str):
        channel_id = channel.id

        if  self.bot.ww.dbh.get_reactions_listener(name) is not None:
            return await ctx.send('already present')
        
        embed = discord.Embed(title = name, description =text,  color = discord.Color.red())
        embed.set_footer(text="react to this message to join")
        
        message = await channel.send(embed =embed )
        
        reactions_listener = {"name" : name, "message_id" : message.id, "channel_id": channel_id, "reaction": "DokutahStonks", "text" : text}
        if self.bot.ww.dbh.add_reactions_listener(reactions_listener):
            await ctx.send("success")
        else:
            await ctx.send("error")
            await message.delete()
    
    @commands.hybrid_command(
        name='reactionslistenerusers',
        help='will add',
        description='Lists the participants of a giveaway',
        aliases=["giveawayparticipants", "gusers", "gparticipants", "rlusers", "gp"]
    )
    @app_commands.default_permissions(manage_guild=True)
    @permissions.is_admin()
    async def _reactions_listener_users(self, ctx, *, name: str):
        await ctx.defer()
        name = name.replace("\"", "")
        if self.bot.ww.dbh.get_reactions_listener(name) is None:
            return await ctx.send(f'reactions listener {name} doesn\'t exists')
        if name in list(r["name"] for r in self.bot.ww.dbh.get_ended_reactions_listeners()):
            return await ctx.send(f'{name} has ended')
        
        reaction_listener = self.bot.ww.dbh.get_reactions_listener(name)
        message = await ctx.guild.get_channel(reaction_listener["channel_id"]).get_partial_message(reaction_listener["message_id"]).fetch()
        users = []
        
        for reaction in message.reactions:
            if not isinstance(reaction.emoji, str) and reaction.emoji.name == reaction_listener["reaction"]:
                users = [user async for user in reaction.users()]
                
        if len(users) == 0:
            return await ctx.send("0 users")
        
        data = BytesIO("\r\n".join(user.name + "#" + user.discriminator for user in users).encode('utf-8'))
        await ctx.send(
            content=f"list of the {name} participants",
            file=discord.File(data, filename=utils.timetext(f"{name}_users"))
        )
        
    @commands.hybrid_command(
        name='deletereactionslistener',
        help='will add',
        description='Deletes a giveaway',
        aliases=["deletegiveaway", "deleteg"]
    )
    @app_commands.default_permissions(manage_guild=True)
    @permissions.is_admin()
    async def _delete_reactions_listener(self, ctx, *, name: str):
        name = name.replace("\"", "")
        if self.bot.ww.dbh.get_reactions_listener(name) is None:
            return await ctx.send(f'reactions listener {name} doesn\'t exists')
        if name in list(r["name"] for r in self.bot.ww.dbh.get_ended_reactions_listeners()):
            return await ctx.send(f'{name} has ended')
        
        #message = await ctx.guild.get_channel(reaction_listener["channel_id"]).get_partial_message(reaction_listener["message_id"]).fetch()
        #await message.delete()
        
        self.bot.ww.dbh.delete_reactions_listener(name)
        
        return await ctx.send(f'\n{name} has ended!')

    @commands.hybrid_command(
        name='endreactionslistener',
        help='will add',
        description='Ends a giveaway and picks a random winner',
        aliases=["endgiveaway", "endg"]
    )
    @app_commands.default_permissions(manage_guild=True)
    @permissions.is_admin()
    async def _end_reactions_listener(self, ctx, *, name: str):
        await ctx.defer()
        name = name.replace("\"", "")
        if self.bot.ww.dbh.get_reactions_listener(name) is None:
            return await ctx.send(f'reactions listener {name} doesn\'t exists')
        if name in list(r["name"] for r in self.bot.ww.dbh.get_ended_reactions_listeners()):
            return await ctx.send(f'{name} has ended')
        
        reaction_listener = self.bot.ww.dbh.get_reactions_listener(name)
        channel = ctx.guild.get_channel(reaction_listener["channel_id"])
        message = await channel.get_partial_message(reaction_listener["message_id"]).fetch()
        users = []
        
        for reaction in message.reactions:
            if not isinstance(reaction.emoji, str) and reaction.emoji.name == reaction_listener["reaction"]:
                users = [user async for user in reaction.users()]
                
        if len(users) == 0:
            return await ctx.send("0 users")
        
        if not channel:
            return await ctx.send(f"Could not find any ChannelID matching **{channel}**")
        
        winner =  random.choice(users)
        self.bot.ww.dbh.end_reactions_listener(name, winner.name + "#" + winner.discriminator)
        
        return await ctx.send(f'\n{name} has ended!\n\n*the winner is:* {winner.mention}, congratulations!')
        
    @commands.command(
        name='sync',
        help='Re-registers the slash commands with Discord (run after adding/renaming commands)',
        description='The sync command!',
        aliases=[],
    )
    @permissions.is_admin()
    async def _sync(self, ctx):
        synced = await self.bot.sync_app_commands()
        await ctx.send(f"Synced **{len(synced)}** slash commands")


async def setup(client):
    await client.add_cog(Administration(client))
