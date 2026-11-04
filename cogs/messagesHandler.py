import re
import discord
import random
import asyncio
from discord.ext import commands
from utils import dataIO, permissions, utils

#confirmation_message = 'schwellagur'

# todo!important better way to increase separately commands counter and messages counter
# dynamic confirmation. message?


class messagesHandler(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.config = dataIO.get_Info("config.json")
        self.auto_answers = dataIO.get_Info("auto_answers.json")
        self.answers_counter = 0

    @commands.Cog.listener()
    async def on_command(self, ctx):
        if not self.bot.is_ready() or ctx.author.bot:
            return

        self.bot.ww.dbh.increase_used_commands_by_id(ctx.author.id)
        if ctx.interaction is None:
            # the command message was also counted by on_message; slash commands send no message
            self.bot.ww.dbh.decrease_user_messages_by_id(ctx.author.id)

        command_text = utils.command_text(ctx)
        print(f"{ctx.channel.name if not isinstance(ctx.channel, discord.channel.DMChannel) else 'Private message'} -- {ctx.author} -- {command_text}")

        if any(role in list(r.id for r in ctx.author.roles) for role in self.config.high_level_roles) and ctx.command.cog_name in ('Administration', 'Moderation'):
            if ctx.command.name in ('warn', 'ban'):
                await self.bot.warn_channel.send(f'{ctx.channel.name} -- {ctx.author} -- {command_text}')
            else:
                await self.bot.log_channel.send(f'{ctx.channel.name} -- {ctx.author} -- {command_text}')

    @commands.Cog.listener()
    async def on_message(self, msg):
        if not self.bot.is_ready() or msg.author.bot or isinstance(msg.channel, discord.channel.DMChannel):
            return

        """
        if msg.channel.id == 713743319448027317:
            m = None
            if not any(r.id == 713745424690970686 for r in msg.author.roles):
                m = await msg.channel.send(f'{msg.author.mention} you have been already confirmed')
            else:
                if msg.content.lower() == confirmation_message:
                    m = await msg.channel.send(f'{msg.author.mention} You\'ll be confirmed in a few seconds, remember to **respect the rules** and have fun!')
                    await asyncio.sleep(2)
                    await msg.author.remove_roles(msg.guild.get_role(713745424690970686))
                else:
                    m = await msg.channel.send(f'{msg.author.mention} invalid, please read the rules')
            await asyncio.sleep(2)
            try:
                await msg.delete()
                await m.delete()
            except Exception as e:
                print(e)
            return
        """
        # QOTD is paused (its channels were deleted)
        # if msg.channel.id == 735536183043424287:
        #     self.answers_counter += 1
        #     if self.answers_counter == 30:
        #         await self.bot.iw.resend_question()
        #         self.answers_counter = 0

        if msg.channel.id != 711218302214733834:
            self.bot.ww.dbh.increase_user_messages_by_id(msg.author.id)

        # Auto-answers only react when Mio is tagged (or replied to with a ping): Discord always
        # lets bots read those messages, so this keeps working without the Message Content intent.
        text = self.mention_text(msg)
        if text is None:
            return

        for question in self.auto_answers[0].question:
            if text in question.text:
                await msg.channel.send(random.choice(question.answer if msg.author.id != 310852581385699340 else question.owanswer).format(author=msg.author.nick if msg.author.nick is not None else msg.author.name, emoji='<:FrostLeafLove:685151438040727710>'))


    def mention_text(self, msg):
        """The message without the bot's mention, lowercased, or None if the bot wasn't tagged."""
        me = self.bot.user
        self_role = msg.guild.self_role if msg.guild else None
        if me not in msg.mentions and (self_role is None or self_role not in msg.role_mentions):
            return None

        ids = '|'.join(str(i) for i in (me.id, self_role.id if self_role else None) if i)
        text = re.sub(rf'<@[!&]?(?:{ids})>', ' ', msg.content).lower()
        return ' '.join(text.split()).strip(' ,.!?~')


async def setup(bot):
    await bot.add_cog(messagesHandler(bot))