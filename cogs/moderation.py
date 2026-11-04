import discord
import asyncio
import traceback
from discord import app_commands
from discord.ext import commands
from datetime import timedelta
from utils import permissions, utils, dataIO

# parts of code took from https://github.com/Rapptz/RoboDanny
# possible to handle some errors here?
# todo case insensitive converter
# todo hierarchy on role command
# todo moderation commands: {add here}


PROTECTED_ROLES = (742318951182368829, 684039437482590229, 742319636439105537, 684797230758363137, 703187683429842985)
MAX_TIMEOUT_HOURS = 28 * 24  # Discord's timeout limit


class Moderation(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.config = dataIO.get_Info("config.json")

    async def check_status(self, ctx, member, reason:str = None):
        user = self.bot.ww.dbh.get_alarmed_user_by_id(member.id)

        if user is None or member is None:
            raise Exception(f'error while trying to warn the user\nTry again using ID')
        
        try:
            if user["strikes"] == 1:
                try:
                    await self.bot.log_channel.send(f'```❗{member.name} HAS BEEN WARNED ONCE```')
                except AttributeError:
                    print(f"Warning: log_channel is None or not accessible, status {self.bot.log_channel}")
                await self._untimeout(ctx, member, None)
                await ctx.send(utils.actionmessage("warned"))
                try:
                    if reason is None or len(reason) < 1:
                        await member.send('This is the first time that you get warned, next time you\'ll be muted')
                    else:
                        await member.send("WARN:\n" + reason)
                except (discord.HTTPException, discord.Forbidden):
                    await ctx.send("Could not send DM to user, but warning was applied")

            if user["strikes"] == 2:
                try:
                    await self.bot.log_channel.send(f'```❗{member.name} HAS BEEN WARNED TWICE```')
                except AttributeError:
                    print(f"Warning: log_channel is None or not accessible, status {self.bot.log_channel}")
                await ctx.send(utils.actionmessage("warned"))
                await self._timeout(ctx, member, 5, reason or "warned 2 times")
                try:
                    if reason is None or len(reason) < 1:
                        await member.send('This is the second time that you get warned, you\'ll be muted for 5 hours.\n'
                                        'next time you may be **banned!!** for ever. ')
                    else:
                        await member.send("WARN:\n" + reason)
                except (discord.HTTPException, discord.Forbidden):
                    await ctx.send("Could not send DM to user, but warning and mute were applied")

            if user["strikes"] == 3:
                try:
                    await self.bot.log_channel.send(f'```❗{member.name} HAS BEEN WARNED 3 TIMES```')
                except AttributeError:
                    print(f"Warning: log_channel is None or not accessible, status {self.bot.log_channel}")
                await self._ban(ctx, member, reason or "warned 3 times")
                await ctx.send(utils.actionmessage("warned"))
                try:
                    if reason is None or len(reason) < 1:
                        await member.send('This is the third time that you get warned, you are banned from the server\n'
                                        'the mods will talk about that.')
                    else:
                        await member.send("WARN:\n" + reason)
                except (discord.HTTPException, discord.Forbidden):
                    await ctx.send("Could not send DM to user, but warning and ban were applied")

        except discord.Forbidden:
            raise Exception(f'I don\'t have permission to ban {member.nick if member.nick is not None else member.name}')
        except Exception as e:
            print(''.join(traceback.format_tb(e.__traceback__)))
            print(f"Error: {str(e)}")
            raise Exception(f'There was an error while trying to warn the user\nThe user may have been warned anyway. Please check the logs.')
            

    # --- actions shared by the commands and the warn escalation ---

    async def _timeout(self, ctx, member: discord.Member, hours: int, reason: str = None):
        await member.timeout(timedelta(hours=hours), reason=utils.responsible(ctx.author, reason))

    async def _untimeout(self, ctx, member: discord.Member, reason: str = None):
        await member.timeout(None, reason=utils.responsible(ctx.author, reason))

    async def _ban(self, ctx, user, reason: str = None):
        await ctx.guild.ban(user, reason=utils.responsible(ctx.author, reason))

    @commands.hybrid_command(
        name='warn',
        help='Warns a member',
        description='The warn command!',
        aliases=[]
    )
    @commands.guild_only()
    @app_commands.default_permissions(manage_messages=True)
    @permissions.is_lil_mod()
    async def _warn(self, ctx, member: discord.Member, *, reason: str = None):
        if await permissions.check_priv(ctx, member):
            return
        await ctx.defer()
        try:
            strikes = self.bot.ww.dbh.get_alarmed_user_by_id(member.id)
            if strikes is not None and strikes["strikes"] > 2:
                return await ctx.send(f"The memeber is warned {strikes['strikes'] if strikes is not None else 3} times, you can\'t {ctx.command.name} him")
            else:
                if strikes is not None and strikes["strikes"] == 2 and any(role.id in self.config.lilmoderator_roles for role in ctx.author.roles):
                    return await ctx.send("As a Sub Mod you can\'t warn the user 3 times!")
                self.bot.ww.dbh.alarm_user_by_id(member.id)
                await self.check_status(ctx, member, reason=reason)
        except Exception as e:
            await ctx.send(str(e))
        #else:
            #await ctx.send(utils.actionmessage("warned"))

    @commands.hybrid_command(
        name='unwarn',
        help='Unwarns a member',
        description='The unwarn command!',
        aliases=[]
    )
    @commands.guild_only()
    @app_commands.default_permissions(manage_messages=True)
    @permissions.is_lil_mod()
    async def _unwarn(self, ctx, *, member: discord.Member):
        if await permissions.check_priv(ctx, member):
            return
        try:
            strikes = self.bot.ww.dbh.get_alarmed_user_by_id(member.id)
            if strikes is None:
                return await ctx.send(f"The memeber is warned 0 times, you can\'t {ctx.command.name} him")
            else:
                self.bot.ww.dbh.unalarm_user_by_id(member.id)
                await ctx.send(utils.actionmessage("unwarned"))
        except Exception as e:
            print(e)
            await ctx.send(f'I don\'t have permission to {ctx.command} {member.nick if member.nick is not None else member.display_name}')

    @commands.hybrid_command(
        name='warnedmembers',
        help='Returns the warned members',
        description='The warnedmembers command!',
        aliases=['wmembers', 'wusers', 'warnedusers']
    )
    @commands.guild_only()
    @app_commands.default_permissions(manage_messages=True)
    @permissions.is_lil_mod()
    async def _warned_users(self, ctx):
        warned_users = self.bot.ww.dbh.get_alarmed_users()
        loop = [f'{user["name"]} ({user["_id"]}) <=> {user["strikes"]}' for user in warned_users]
        await utils.prettyResults(
            ctx, "name", f"Found **{len(loop)}** members", loop
        )

    @commands.hybrid_command(
        name='iswarned',
        help='Checks if the member is warned',
        description='The iswarned command!',
        aliases=[]
    )
    @commands.guild_only()
    @app_commands.default_permissions(manage_messages=True)
    @permissions.is_lil_mod()
    async def _is_alarmed(self, ctx, *, member: discord.Member):
        user = self.bot.ww.dbh.get_alarmed_user_by_id(member.id)
        if user is None:
            return await ctx.send('The member has never been warned')

        await ctx.send(f'Yes, {member.nick if member.nick is not None else member.name} has been warned **{user["strikes"]}** times')

    @commands.hybrid_command(
        name='kick',
        help='Kicks a member.',
        description='The kick command!',
        aliases=[]
    )
    @commands.guild_only()
    @app_commands.default_permissions(ban_members=True)
    @permissions.is_mod()
    async def kick(self, ctx, member: discord.Member, *, reason: str = None):
        if await permissions.check_priv(ctx, member):
            return
        try:
            await member.kick(reason=utils.responsible(ctx.author, reason))
            await ctx.send(utils.actionmessage("kicked"))
        except Exception as e:
            print(e)
            await ctx.send(f'I don\'t have permission to {ctx.command} {member.nick if member.nick is not None else member.display_name}')

    @commands.hybrid_command(
        name='nickname',
        help=' Nicknames a member from the current server.',
        description='The nickname command!',
        aliases=["nick"]
    )
    @commands.guild_only()
    @app_commands.default_permissions(manage_messages=True)
    @permissions.is_lil_mod()
    async def nickname(self, ctx, member: discord.Member, *, name: str = None):
        if await permissions.check_priv(ctx, member):
            return

        try:
            await member.edit(nick=name, reason=utils.responsible(ctx.author, "Changed by command"))
            message = f"Changed **{member.name}'s** nickname to **{name}**"
            if name is None:
                message = f"Reset **{member.name}'s** nickname"
            await ctx.send(message)
        except Exception as e:
            print(e)
            await ctx.send(
                f'I don\'t have permission to {ctx.command} {member.nick if member.nick is not None else member.display_name}')
    
    @commands.hybrid_command(
        name='ban',
        help=' Bans a member. !all his messages wil be cancelled',
        description='Bans a user (works with an ID too, even if they left)',
        aliases=[]
    )
    @commands.guild_only()
    @app_commands.default_permissions(ban_members=True)
    @permissions.is_mod()
    async def ban(self, ctx, user: discord.User, *, reason: str = None):
        member = ctx.guild.get_member(user.id)
        if member is not None and await permissions.check_priv(ctx, member):
            return

        try:
            await self._ban(ctx, user, reason)
            await ctx.send(utils.actionmessage("banned"))
        except Exception as e:
            print(e)
            await ctx.send(f'I don\'t have permission to {ctx.command} {user}')

    @commands.hybrid_command(
        name='unban',
        help=' Unbans a member. !you **MUST** use the member\'s ID',
        description='Unbans a user (paste their ID)',
        aliases=[]
    )
    @commands.guild_only()
    @app_commands.default_permissions(ban_members=True)
    @permissions.is_mod()
    async def unban(self, ctx, user: discord.User, *, reason: str = None):
        try:
            await ctx.guild.unban(user, reason=utils.responsible(ctx.author, reason))
            await ctx.send(utils.actionmessage("unbanned"))
        except Exception as e:
            print(e)
            await ctx.send(f'I don\'t have permission to {ctx.command} {user}')

    '''@unban.error
        async def unban_error(self, ctx, error):
            if isinstance(error, errors.BadArgument) or isinstance(error, errors.MissingRequiredArgument):
                await ctx.send(
                    f'use id'
                )
    '''
         
    @commands.hybrid_command(
        name='softban',
        help=' Softbans a member. !you **MUST** use the member\'s ID',
        description='Bans and unbans a user to delete their recent messages',
        aliases=['sfban']
    )
    @commands.guild_only()
    @app_commands.default_permissions(ban_members=True)
    @permissions.is_mod()
    async def softban(self, ctx, user: discord.User, *, reason: str = None):
        member = ctx.guild.get_member(user.id)
        if member is not None and await permissions.check_priv(ctx, member):
            return

        try:
            await ctx.guild.ban(user, reason=utils.responsible(ctx.author, reason))
            await ctx.guild.unban(user, reason=utils.responsible(ctx.author, reason))
            await ctx.send(utils.actionmessage("softbanned"))
        except Exception as e:
            print(e)
            await ctx.send(f'I don\'t have permission to {ctx.command} {user}')

    @commands.hybrid_command(
        name='mute',
        help='<member> <hours> [reason] - times out a member, max 672 hours (28 days)',
        description='Times out a member for some hours (max 672 = 28 days)',
        aliases=[]
    )
    @commands.guild_only()
    @app_commands.default_permissions(manage_messages=True)
    @permissions.is_lil_mod()
    async def mute(self, ctx, member: discord.Member, hours: commands.Range[int, 1, MAX_TIMEOUT_HOURS], *, reason: str = None):
        if await permissions.check_priv(ctx, member):
            return

        try:
            await self._timeout(ctx, member, hours, reason)
            await ctx.send(utils.actionmessage("muted", time=str(hours)))
        except Exception as e:
            print(e)
            await ctx.send(f'I don\'t have permission to {ctx.command} {member.nick if member.nick is not None else member.display_name}')

    @commands.hybrid_command(
        name='unmute',
        help='unmutes a user, if he was muted, now he can write',
        description='The unmute command!',
        aliases=[]
    )
    @commands.guild_only()
    @app_commands.default_permissions(manage_messages=True)
    @permissions.is_lil_mod()
    async def unmute(self, ctx, member: discord.Member, *, reason: str = None):
        if await permissions.check_priv(ctx, member):
            return

        try:
            await self._untimeout(ctx, member, reason)
            await ctx.send(utils.actionmessage("unmuted"))
        except Exception as e:
            print(e)
            await ctx.send(
                f'I don\'t have permission to {ctx.command} {member.nick if member.nick is not None else member.display_name}'
            )

    @commands.hybrid_group(
        name='find',
        help='Finds a user within your search conditions',
        description='The find role command!',
        aliases=[],
    )
    @app_commands.default_permissions(manage_messages=True)
    @permissions.is_lil_mod()
    async def find(self, ctx):
        if ctx.invoked_subcommand is None:
            await ctx.channel.send(f'you haven\'t specified the argument! type {ctx.prefix}help {ctx.command.name}')

    @find.command(
        name='username',
        help='<username> - username of the member !case sensitive',
        description='finds a member with the specified username',
        aliases=['name', 'user'],
    )
    @commands.guild_only()
    @permissions.is_lil_mod()
    async def find_name(self, ctx, *, search: str):
        loop = [f"{i} ({i.id})" for i in ctx.guild.members if search.lower() in i.name.lower() and not i.bot]
        await utils.prettyResults(
            ctx, "name", f"Found **{len(loop)}** on your search for **{search}**", loop
        )

    @find.command(
        name='nickname',
        help='<nickname> - nickname of the member !case sensitive',
        description='finds a member with the specified nickname',
        aliases=['nick'],
    )
    @commands.guild_only()
    @permissions.is_lil_mod()
    async def find_nickname(self, ctx, *, search: str):
        loop = [f"{i.nick} | {i} ({i.id})" for i in ctx.guild.members if i.nick if
                (search.lower() in i.nick.lower()) and not i.bot]
        await utils.prettyResults(
            ctx, "name", f"Found **{len(loop)}** on your search for **{search}**", loop
        )

    @find.command(
        name='id',
        help='<id> - id of the member',
        description='finds a member with the specified id',
        aliases=[]
    )
    @commands.guild_only()
    @permissions.is_lil_mod()
    async def find_id(self, ctx, *, search: str):
        if not search.isdigit():
            return await ctx.send("You must provide digits only")
        loop = [f"{i} | {i} ({i.id})" for i in ctx.guild.members if (str(search) in str(i.id)) and not i.bot]
        await utils.prettyResults(
            ctx, "name", f"Found **{len(loop)}** on your search for **{search}**", loop
        )

    @commands.hybrid_command(
        name='reset',
        help='forgets the last seen video and checks again',
        description='Re-checks the channel for new videos',
        aliases=['res'],
    )
    @commands.guild_only()
    @app_commands.default_permissions(ban_members=True)
    @permissions.is_mod()
    async def reset(self, ctx):
        self.bot.ww.reset(name='youtube', type='soft')
        await utils.done(ctx)

    @commands.hybrid_command(
        name='fullreset',
        help='removes and re-adds all videos in the database (nothing is posted)',
        description='Rebuilds the stored video list from the channel',
        aliases=['fres', 'fullres'],
    )
    @commands.guild_only()
    @app_commands.default_permissions(ban_members=True)
    @permissions.is_mod()
    async def full_reset(self, ctx):
        self.bot.ww.reset(name='youtube', type='full')
        await utils.done(ctx)

    @commands.hybrid_group(
        name='clear',
        help='Removes messages within your conditions',
        description='The clear command!',
        aliases=['cl', 'delet'],
    )
    @commands.guild_only()
    @app_commands.default_permissions(manage_messages=True)
    @permissions.is_lil_mod()
    async def clear(self, ctx):
        if ctx.invoked_subcommand is None:
            if ctx.subcommand_passed is None:
                await ctx.channel.send(f'you haven\'t specified the argument! type {ctx.prefix}help {ctx.command.name}')
            else:
                try:
                    await self.do_removal(ctx, int(ctx.subcommand_passed), lambda e: True)
                except:
                    await ctx.send('Invalid amount')

    async def do_removal(self, ctx, limit, predicate, *, before=None, after=None, message=True):
        if limit > 2000:
            return await ctx.send(f'Too many messages to search given ({limit}/2000)', ephemeral=True)

        await ctx.defer(ephemeral=True)

        if before is None:
            before = discord.Object(id=ctx.message.id)
        else:
            before = discord.Object(id=before)

        if after is not None:
            after = discord.Object(id=after)

        try:
            deleted = await ctx.channel.purge(limit=limit, before=before, after=after, check=predicate)
        except discord.Forbidden:
            return await ctx.send('I do not have permissions to delete messages.', ephemeral=True)
        except discord.HTTPException as e:
            return print(e)  # await ctx.send(f'Error: {e} (try a smaller search?)')

        deleted = len(deleted)
        if ctx.interaction is not None:
            return await ctx.send(f'Deleted **{deleted}** messages', ephemeral=True)
        if message is True:
            try:
                m = await ctx.send("https://media.tenor.co/videos/6f2052aeba7c1736ab73d681ebd73ab7/mp4")
                await asyncio.sleep(4)
                await m.delete()
            except:
                pass

    @clear.command(
        name='all',
        help='<amount> - default value is 100',
        description='Removes all messages.',
        aliases=[]
    )
    @commands.guild_only()
    @permissions.is_lil_mod()
    async def _remove_all(self, ctx, search: commands.Range[int, 1, 2000] = 100):
        await self.do_removal(ctx, search, lambda e: True)

    @clear.command(
        name='mentions',
        help='<amount> - default value is 100',
        description='Removes all messages with mentions.',
        aliases=[]
    )
    @commands.guild_only()
    @permissions.is_lil_mod()
    async def _remove_mentions(self, ctx, search: commands.Range[int, 1, 2000] = 100):
        await self.do_removal(ctx, search, lambda e: len(e.mentions) or len(e.role_mentions))

    @clear.command(
        name='member',
        help='<amount> - default value is 100',
        description='Removes all messages snet by the member.',
        aliases=[]
    )
    @commands.guild_only()
    @permissions.is_lil_mod()
    async def _remove_member(self, ctx, member: discord.Member, search: commands.Range[int, 1, 2000] = 100):
        await self.do_removal(ctx, search, lambda e: e.author == member)

    @clear.command(
        name='bots',
        help='<amount> - default value is 100',
        description='Removes all messages sent by a bot',
        aliases=[]
    )
    @commands.guild_only()
    @permissions.is_lil_mod()
    async def _remove_bots(self, ctx, search: commands.Range[int, 1, 2000] = 100):

        def predicate(m):
            return m.webhook_id is None and m.author.bot

        await self.do_removal(ctx, search, predicate)

    @clear.command(
        name='users',
        help='<amount> - default value is 100',
        description='Removes all messages sent by users, so it s won\'t delete bot\'s messages',
        aliases=[]
    )
    @commands.guild_only()
    @permissions.is_lil_mod()
    async def _remove_users(self, ctx, search: commands.Range[int, 1, 2000] = 100):

        def predicate(m):
            return m.author.bot is False

        await self.do_removal(ctx, search, predicate)

    @clear.command(
        name='reactions',
        help=f'<amount> - default value is 100',
        description='Removes all reactions from messages',
        aliases=[]
    )
    @commands.guild_only()
    @permissions.is_lil_mod()
    async def _remove_reactions(self, ctx, search: commands.Range[int, 1, 2000] = 100):

        await ctx.defer(ephemeral=True)

        total_reactions = 0
        async for message in ctx.history(limit=search, before=discord.Object(id=ctx.message.id)):
            if len(message.reactions):
                total_reactions += sum(r.count for r in message.reactions)
                await message.clear_reactions()
        if ctx.interaction is not None:
            return await ctx.send(f'Successfully removed {total_reactions} reactions.', ephemeral=True)
        try:
            m = await ctx.send(f'Successfully removed {total_reactions} reactions.')
            await asyncio.sleep(4)
            await m.delete()
        except:
            pass
    
    
    # QOTD is paused (its channels were deleted), re-enable together with the question picker
    # @commands.hybrid_command(
    #     name='pickaquestion',
    #     help='Picks a question, resets the timer',
    #     description='The pickaquestion command',
    #     aliases=['paq'],
    # )
    # @app_commands.default_permissions(ban_members=True)
    # @permissions.is_mod()
    # async def _pickaquestion(self, ctx):
    #     await self.bot.iw.send_question()


    @commands.hybrid_command(
        name='role',
        help='roles a member',
        description='Gives a role to a member',
        aliases=[]
    )
    @app_commands.default_permissions(manage_messages=True)
    @permissions.is_lil_mod()
    async def _role(self, ctx, member: discord.Member, *, role: discord.Role):

        if role.id in PROTECTED_ROLES:
            return await ctx.send('What are you trying to do monkaS')

        try:
            await member.add_roles(role)
        except discord.HTTPException as e:
            print(e)
            return await ctx.send(f"I can't change **{role.name}** for that member")
        await utils.done(ctx)

    @commands.hybrid_command(
        name='unrole',
        help='unroles a member',
        description='Removes a role from a member',
        aliases=[]
    )
    @app_commands.default_permissions(ban_members=True)
    @permissions.is_mod()
    async def _unrole(self, ctx, member: discord.Member, *, role: discord.Role):

        if role.id in PROTECTED_ROLES:
            return await ctx.send('What are you trying to do monkaS')

        try:
            await member.remove_roles(role)
        except discord.HTTPException as e:
            print(e)
            return await ctx.send(f"I can't change **{role.name}** for that member")
        await utils.done(ctx)
            
    
    @commands.hybrid_command(
        name='nicknamesof',
        help='list the previous nicknames of an user',
        description='Lists the previous nicknames of a user',
        aliases=["prevnicks", "nicksof"]
    )
    @app_commands.default_permissions(manage_messages=True)
    @permissions.is_lil_mod()
    async def _nicknamesof(self, ctx, member: discord.User):
        try:
            nicknames = self.bot.ww.dbh.get_user_nicknames_by_id(member.id)
            
            if not nicknames: 
                raise Exception()
            
            await utils.prettyResults(
                ctx, "nicknames", f"Found **{len(nicknames)}** results", nicknames
            )
        except Exception as e:
            print(e)
            await ctx.send("No records found")


async def setup(bot):
    await bot.add_cog(Moderation(bot))
