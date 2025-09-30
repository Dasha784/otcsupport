# Support Bot (Aiogram 3)

A simple bilingual (RU/EN) Telegram support bot built with Aiogram 3.

## Features
- Language selection on /start: Russian or English
- Collects complaints/suggestions/messages from users
- Automatically forwards messages to a private admin chat or a channel
- Sends a friendly acknowledgment back to the user
- Handles all message types (text, photo, video, voice, document, etc.) via copy

## Prerequisites
- Python 3.10+
- A Telegram Bot Token from @BotFather
- An admin chat or channel ID where messages will be forwarded
  - For a channel: add your bot as Admin in the channel, then use the channel ID (format: `-100xxxxxxxxxx`)

## Setup
1. Clone or create the project folder.
2. Create and activate a virtual environment (recommended).
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Create a `.env` file based on `.env.example` and set:
   - `BOT_TOKEN` — your bot token
   - `ADMIN_CHAT_ID` — target chat/channel ID

## Run
```bash
python main.py
```

## Notes
- The bot copies the user's message to `ADMIN_CHAT_ID`. Copy preserves content type and captions.
- If forwarding to a channel, ensure the bot is an Admin in that channel.
- You can extend texts or add more languages in `main.py`.
