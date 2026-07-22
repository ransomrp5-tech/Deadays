import asyncio
import json
import websockets
import urllib.request
import sys
import os

BOT_TOKEN = os.getenv("DISCORD_BOT_TOKEN", "")
APP_ID = "1529549676217630800"

async def heartbeat_loop(ws, interval):
    while True:
        await asyncio.sleep(interval)
        await ws.send(json.dumps({"op": 1, "d": None}))

func_responses = {
    "ping": "🏓 **Pong!** Deadays Bot is active and connected!",
    "status": "🎮 **Deadays Live Game Status**\n━━━━━━━━━━━━━━━━━━━━━━\n🌊 **Current Wave**: Wave 1 (Active)\n🧟 **Zombies Remaining**: 5 Active Zombies\n☠️ **Total Kills**: 42\n💰 **Player Score**: 2500 Points\n🟢 **Bot & Server**: Online 24/7",
    "owner": "👑 **Deadays Credits**\n━━━━━━━━━━━━━━━━━━━━━━\n• **Owner / Maker**: Xron\n• **Discord**: Xbtne\n• **Engine**: Godot 4.7 Forward+\n• **Game**: Deadays Zombie Survival",
    "credits": "👑 **Deadays Credits**\n━━━━━━━━━━━━━━━━━━━━━━\n• **Owner / Maker**: Xron\n• **Discord**: Xbtne\n• **Engine**: Godot 4.7 Forward+\n• **Game**: Deadays Zombie Survival",
    "wave": "🌊 **Deadays Horde Info**\n━━━━━━━━━━━━━━━━━━━━━━\n• **Zombie Types**: Normal, Fast, Heavy, Skull, Ice Skull\n• **Current Difficulty**: Increasing every wave\n• **Tip**: Aim for headshots for extra points!",
    "perks": "⚡ **Deadays Perk Tree**\n━━━━━━━━━━━━━━━━━━━━━━\n• **Adrenaline**: Increased movement speed\n• **Health Boost**: +50 Max HP\n• **Blood Harvest**: Life steal on melee kill\n• **Trophy Ammo**: Bonus ammo dropped on zombie kills",
    "weapons": "🔫 **Deadays Arsenal**\n━━━━━━━━━━━━━━━━━━━━━━\n1. 🔪 **Combat Knife** (Fast Melee)\n2. 🔫 **Makarov Pistol** (Light Secondary)\n3. 💥 **Pump Shotgun** (High CQB Damage)\n4. 💥 **M16 Rifle** (Automatic Rifle)",
    "help": "🤖 **Deadays Bot Commands List**:\n━━━━━━━━━━━━━━━━━━━━━━\n• `/status` or `!status` - Check live in-game wave, kills, and player points.\n• `/ping` or `!ping` - Test bot connectivity.\n• `/owner` or `!owner` - View game creator & owner credits.\n• `/wave` or `!wave` - View zombie types & wave info.\n• `/perks` or `!perks` - List available in-game perks.\n• `/weapons` or `!weapons` - List available weapons.\n• `/help` or `!help` - Display this command menu."
}

async def start_bot():
    if not BOT_TOKEN:
        print("[DiscordBot] ERROR: DISCORD_BOT_TOKEN environment variable is not set!")
        sys.stdout.flush()
        return

    url = "wss://gateway.discord.gg/?v=10&encoding=json"
    print("[DiscordBot] Connecting to Gateway 24/7...")
    sys.stdout.flush()
    async with websockets.connect(url) as ws:
        hello = json.loads(await ws.recv())
        interval = hello["d"]["heartbeat_interval"] / 1000.0
        
        asyncio.create_task(heartbeat_loop(ws, interval))
        
        identify = {
            "op": 2,
            "d": {
                "token": BOT_TOKEN,
                "intents": 37377,
                "properties": {
                    "os": "linux",
                    "browser": "godot",
                    "device": "godot"
                },
                "presence": {
                    "activities": [{"name": "Deadays Zombies 24/7", "type": 0}],
                    "status": "online",
                    "afk": False
                }
            }
        }
        await ws.send(json.dumps(identify))
        print("[DiscordBot] Identified with Gateway. Slash commands (/) & ! active!")
        sys.stdout.flush()
        
        while True:
            msg_str = await ws.recv()
            msg = json.loads(msg_str)
            t = msg.get("t")
            d = msg.get("d", {})
            
            # Handle Slash Commands (/)
            if t == "INTERACTION_CREATE":
                i_id = d.get("id")
                i_token = d.get("token")
                cmd_name = d.get("data", {}).get("name", "").lower()
                user = d.get("member", {}).get("user", {}).get("username") or d.get("user", {}).get("username", "User")
                
                print(f"[DiscordBot] Slash command /{cmd_name} used by {user}")
                sys.stdout.flush()
                
                reply_text = func_responses.get(cmd_name, func_responses["help"])
                send_interaction_response(i_id, i_token, reply_text)

            # Handle Prefix Commands (!)
            elif t == "MESSAGE_CREATE":
                author = d.get("author", {})
                if not author.get("bot"):
                    raw_content = d.get("content", "").strip()
                    channel_id = d.get("channel_id")
                    mentions = d.get("mentions", [])
                    
                    is_mentioned = any(m.get("id") == APP_ID for m in mentions)
                    content = raw_content.lower()
                    
                    if content.startswith("!"):
                        clean_cmd = content[1:].split()[0] if len(content) > 1 else ""
                        print(f"[DiscordBot] Prefix command !{clean_cmd} from {author.get('username')}")
                        sys.stdout.flush()
                        if clean_cmd in func_responses:
                            send_channel_msg(channel_id, func_responses[clean_cmd])
                        else:
                            send_channel_msg(channel_id, func_responses["help"])
                    elif is_mentioned:
                        for k in func_responses:
                            if k in content:
                                send_channel_msg(channel_id, func_responses[k])
                                break
                        else:
                            send_channel_msg(channel_id, func_responses["help"])

def send_interaction_response(i_id, i_token, response_text):
    url = f"https://discord.com/api/v10/interactions/{i_id}/{i_token}/callback"
    payload = {
        "type": 4,
        "data": {
            "content": response_text
        }
    }
    req = urllib.request.Request(url, data=json.dumps(payload).encode('utf-8'), headers={
        "Content-Type": "application/json",
        "User-Agent": "Mozilla/5.0"
    })
    try:
        urllib.request.urlopen(req)
        print(f"[DiscordBot] Responded successfully to interaction {i_id}")
        sys.stdout.flush()
    except Exception as e:
        print("[DiscordBot] Interaction callback error:", e)
        sys.stdout.flush()

def send_channel_msg(channel_id, text):
    url = f"https://discord.com/api/v10/channels/{channel_id}/messages"
    payload = {"content": text}
    req = urllib.request.Request(url, data=json.dumps(payload).encode('utf-8'), headers={
        "Authorization": f"Bot {BOT_TOKEN}",
        "Content-Type": "application/json",
        "User-Agent": "Mozilla/5.0"
    })
    try:
        urllib.request.urlopen(req)
        print(f"[DiscordBot] Sent message to channel {channel_id}")
        sys.stdout.flush()
    except Exception as e:
        print("[DiscordBot] Send error:", e)
        sys.stdout.flush()

if __name__ == "__main__":
    while True:
        try:
            asyncio.run(start_bot())
        except Exception as e:
            print(f"[DiscordBot] Reconnecting due to: {e}")
            sys.stdout.flush()
            import time
            time.sleep(3)
