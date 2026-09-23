# Rosmontis (NianBot) Privacy Policy

_Last updated: September 23, 2026_

Rosmontis is a private Discord bot made for the official
[KyoStinV Discord server](https://discord.gg/kyostinv). It is not a public
bot and is only meant to run in that server. This policy explains what data
the bot collects, why, and what you can do about it.

## What the bot stores

The bot keeps a profile for each server member in a database hosted on
MongoDB Atlas. A profile contains:

| Data | Why |
|------|-----|
| Discord user ID | To identify your profile |
| Username | Shown in `>info` and the message leaderboard |
| Date you joined the server | Shown in `>info` |
| Previous server nicknames | Lets moderators recognise members who change nickname, for example to avoid a warning |
| Number of messages sent | Message leaderboard (`>msgleaderboard`) and `>info` |
| Number of commands used | Message leaderboard and `>info` |
| Number of warnings | Moderation (`>warn`, `>unwarn`, `>iswarned`) |

A profile is created when you join the server, or the first time someone
looks you up with `>info`.

For giveaways, the bot also stores the giveaway name and text, the message and
channel it was posted in, and the winner's username.

## What the bot does not store

- **Message content.** The bot reads messages to run `>` commands, answer
  greetings, pick Question of the Day submissions and run moderation cleanup
  commands (such as `>clear contains`). Message text is processed in memory
  and is not saved to the database. Only the per-user counts above are
  stored.
- **Presence or activity data.** The bot does not read your online status or
  what you are playing.
- **Direct messages.** The bot ignores messages sent to it in DMs.

## Logs

- When a command is used, the channel name, the author and the command text are
  written to the bot's console log on its hosting provider. The hosting
  provider keeps these logs for a limited time.
- Moderation commands used by staff, bans and timeouts are posted to a
  private staff-only channel inside the Discord server.

## Question of the Day

Questions submitted with `>qotd` stay in the questions channel until the bot
picks one. The chosen question is reposted in the answers channel and the
original message is deleted.

## Sharing

Your data is only visible to the bot's developer and, through bot commands,
to the server's staff and members (for example, `>info` and the leaderboard).
It is not sold or shared with third parties, and it is not used to train
machine learning or AI models.

## Retention and deletion

Profiles are kept as long as the bot runs in the server, including after
a member leaves, so moderation history is not lost. You can ask for your
profile to be deleted at any time. Contact the bot developer through the
[KyoStinV Discord server](https://discord.gg/kyostinv) and your stored data
will be removed.

## Changes

If this policy changes, this file will be updated along with the date at the
top.
