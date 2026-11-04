import discord
from utils import permissions, dataIO, utils
import time
import psutil
import os
from datetime import datetime
from discord import app_commands
from discord.ext import commands
import random


# todo improve join faction command (ensure future?)
# todo better info system
# todo general commands: {add here}

class RoleID(commands.Converter):
    async def convert(self, ctx, argument: str):
        faction_roles = dataIO.get_Info('config.json').faction_roles

        if argument.lower() in ('random', 'rand'):
            role = random.choice(faction_roles)
            while role in tuple(r.id for r in ctx.author.roles):
                role = random.choice(faction_roles)
            return role

        if argument.lower() in ('nightcats', 'nightcat'):
            return 749263980840747061

        if argument.isdigit():
            faction_role = faction_roles[int(argument) - 1] if int(argument) <= len(
                faction_roles) else 9999999999999999999999999999
            return faction_role

        args = argument.split(' ')
        ret = ''.join((args[0][0].upper() + args[0][1:].lower() + ' ' + args[1][0].upper() + args[1][1:].lower()) if len(args) > 1 else args[0][0].upper() + args[0][1:].lower())
        try:
            r = await commands.RoleConverter().convert(ctx, ret)
        except commands.BadArgument:
            try:
                return int(argument, base=10)
            except ValueError:
                raise commands.BadArgument(f"{argument} is not a valid role.") from None
        else:
            return r.id

class General(commands.Cog):

    def __init__(self, bot):
        self.bot = bot
        self.config = dataIO.get_Info("config.json")
        self.process = psutil.Process(os.getpid())

    @commands.hybrid_command(
        name='factions',
        help='shows current factions',
        description='The faction command!',
        aliases=[]
    )
    @permissions.is_in_channel(684786580937900043)
    @commands.cooldown(1, 2, commands.BucketType.user)
    async def _factions(self, ctx):
        if await permissions.check_guild_only(ctx):
            return

        faction_roles = [ctx.guild.get_role(role) for role in self.config.faction_roles]
        
        loop = [(
            f"***{str(role.name).upper()}***" if role.id != self.config.faction_roles[
                -1] else f"*{str(role.name)}* [if you don\'t want to join a faction]")
            for role in faction_roles]
        await utils.prettyResults(
            ctx, "name", f"There are **{len(loop)}** factions", loop
        )

    @commands.hybrid_command(
        name='join',
        help='Join a faction or NightCats!',
        description='The join command!',
        aliases=['faction', 'autorole']
    )
    @permissions.is_in_channel(684786580937900043)
    @commands.cooldown(1, 20, commands.BucketType.user)
    async def _join(self, ctx, *, faction: RoleID):
        if await permissions.check_guild_only(ctx):
            return

        if faction == 749263980840747061:
            role_to_add = ctx.guild.get_role(faction)
            if faction in tuple(r.id for r in ctx.author.roles):
                return await ctx.send(f'You are already in **__{role_to_add}__**')
            await ctx.send(f'{ctx.author.mention} You will join: **__{role_to_add}__** in a few seconds!')
            await ctx.author.add_roles(role_to_add)

        elif faction in self.config.faction_roles:
            role_to_add = ctx.guild.get_role(faction)
            faction_roles = [ctx.guild.get_role(role) for role in self.config.faction_roles]
            faction_roles.remove(role_to_add)
            if faction in tuple(r.id for r in ctx.author.roles):
                return await ctx.send(f'You are already in **__{role_to_add}__**')
            await ctx.send(f'{ctx.author.mention} You will join: **__{role_to_add}__** in a few seconds!')
            await ctx.author.add_roles(role_to_add)
            await ctx.author.remove_roles(*faction_roles)
        else:
            await ctx.send('Invalid faction')

    @commands.hybrid_command(
        name='leave',
        help='Leaves a faction!',
        description='The leave command!',
        aliases=[]
    )
    @permissions.is_in_channel(684786580937900043)
    @commands.cooldown(1, 2, commands.BucketType.user)
    async def _leave(self, ctx, *, faction: RoleID):
        if await permissions.check_guild_only(ctx):
            return

        if faction == 749263980840747061 or faction in self.config.faction_roles:
            role_to_add = ctx.guild.get_role(faction)
            if faction not in tuple(r.id for r in ctx.author.roles):
                return await ctx.send(f'You are not in **__{role_to_add}__**')
            if faction in self.config.faction_roles:
                return await ctx.send(f'You can\'t leave **__{role_to_add}__**')
            await ctx.send(f'{ctx.author.mention}You will leave: **__{role_to_add}__** in a few seconds!')
            await ctx.author.remove_roles(role_to_add)
        else:
            await ctx.send('Invalid faction')

    async def faction_autocomplete(self, interaction: discord.Interaction, current: str):
        choices = [app_commands.Choice(name='Random', value='random'), app_commands.Choice(name='NightCats', value='nightcats')]
        for number, role_id in enumerate(self.config.faction_roles, start=1):
            role = interaction.guild.get_role(role_id) if interaction.guild else None
            if role is not None:
                choices.append(app_commands.Choice(name=role.name, value=str(number)))
        return [c for c in choices if current.lower() in c.name.lower()][:25]

    @_join.autocomplete('faction')
    async def _join_autocomplete(self, interaction, current):
        return await self.faction_autocomplete(interaction, current)

    @_leave.autocomplete('faction')
    async def _leave_autocomplete(self, interaction, current):
        return await self.faction_autocomplete(interaction, current)

    @commands.hybrid_command(
        name='ping',
        help='Pong!',
        description='The ping command!',
        aliases=[]
    )
    @permissions.is_in_channel(684786580937900043)
    @commands.cooldown(1, 2, commands.BucketType.user)
    async def _ping(self, ctx):
        before = time.monotonic()
        before_ws = int(round(self.bot.latency * 1000, 1))
        message = await ctx.send("🏓 Pong")
        ping = (time.monotonic() - before) * 1000
        await message.edit(content=f"🏓 WS: {before_ws}ms  |  REST: {int(ping)}ms")

    @commands.hybrid_command(
        name='info',
        help='Displays informations about the member',
        description='The info command!',
        aliases=['about', 'stats']
    )
    @permissions.is_in_channel(684786580937900043)
    @commands.cooldown(1, 2, commands.BucketType.user)
    async def _info(self, ctx, *, member: discord.Member = None):
        if await permissions.check_guild_only(ctx):
            return
        await ctx.defer()

        if member is None:
            embed = discord.Embed(colour=discord.Colour.green())

            embed.set_thumbnail(url=ctx.guild.icon.url)
            embed.add_field(name="Owner:", value=ctx.guild.owner.name)
            embed.add_field(name="Created at", value=ctx.guild.created_at.date())
            embed.add_field(name="Total messages sent:",
                            value=self.bot.ww.dbh.get_all_sent_messages()[0]["totalAmount"])
            embed.add_field(name="Total Members:", value=str(len(ctx.guild.members)), inline=True)
            embed.add_field(name="Total Admins:", value=str(len([member for member in ctx.guild.members if any(
                role.id in self.config.admin_roles for role in member.roles)])), inline=True)
            embed.add_field(name="Total Mods:", value=str(len([member for member in ctx.guild.members if any(
                role.id in self.config.moderator_roles for role in member.roles)])), inline=True)

        elif member.id == self.bot.user.id:
            ramUsage = self.process.memory_full_info().rss / 1024 ** 2

            embed = discord.Embed(colour=discord.Colour.green())

            embed.set_thumbnail(url=ctx.bot.user.avatar.url)
            embed.add_field(name="Last boot", value=utils.timeago(datetime.now() - self.bot.uptime), inline=True)
            embed.add_field(name="Commands loaded", value=str(len([x.name for x in self.bot.commands])), inline=True)
            embed.add_field(name="RAM", value=f"{ramUsage:.2f} MB", inline=True)
            embed.add_field(name='Version', value=self.config.version, inline=True)
            embed.add_field(name="Developers", value=str(len([member for member in ctx.guild.members if any(
                role.id in self.config.dev_roles for role in member.roles)])), inline=True)
            embed.add_field(name="I love", value='Kyo', inline=True)
        else:
            if self.bot.ww.dbh.get_document_by_id("users", member.id) is None:
                self.bot.ww.dbh.add_user(member)
                
            embed = discord.Embed(colour=discord.Colour.red())
            user = self.bot.ww.dbh.get_document_by_id("users", member.id)
            embed.set_thumbnail(url=member.avatar.url)
            embed.add_field(name="id", value=member.id, inline=True)
            embed.add_field(name="username", value=member.name, inline=True)
            embed.add_field(name="joined at", value=user["joined_at"].date(), inline=True)
            embed.add_field(name="messages sent", value=user["messages_sent"] if member.id != 310852581385699340 else '∞', inline=True)
            embed.add_field(name="commands used", value=(user["commands_used"] + 1 if ctx.author.id == member.id else user["commands_used"]) if member.id != 310852581385699340 else '∞', inline=True)
            embed.add_field(name="warned", value=f'{user["strikes"]} times', inline=True)

        await ctx.send(
            content=f"About **{(member.nick if member.nick is not None else member.name) if member is not None else 'This Guild'}**",
            embed=embed)


async def setup(client):
    await client.add_cog(General(client))
