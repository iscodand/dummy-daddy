import os
from dotenv import load_dotenv
from pathlib import Path
import discord
from discord.ext import commands
from openai import RateLimitError

from services.llm import ask_llm
from utils.rate_limit import SimpleRateLimiter

load_dotenv()

TOKEN = os.getenv("DISCORD_TOKEN")
PREFIX = os.getenv("BOT_PREFIX", "!")
MODEL = os.getenv("MODEL", "gpt-4o-mini")

allowed_channels_env = (os.getenv("ALLOWED_CHANNELS") or "").strip()
ALLOWED_CHANNELS = set()
if allowed_channels_env:
    ALLOWED_CHANNELS = {int(x.strip()) for x in allowed_channels_env.split(",") if x.strip().isdigit()}

intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix=PREFIX, intents=intents)
rl = SimpleRateLimiter(cooldown_seconds=3.0)

# mini-memória por canal (bem simples)
channel_memory: dict[int, list[dict]] = {}

def can_run_in_channel(channel_id: int) -> bool:
    if not ALLOWED_CHANNELS:
        return True
    return channel_id in ALLOWED_CHANNELS

@bot.event
async def on_ready():
    print(f"✅ Pai dos Burros online como {bot.user}")

@bot.command(name="pb")
async def dummy_daddy(ctx: commands.Context, *, pergunta: str):
    if not can_run_in_channel(ctx.channel.id):
        return

    key = f"{ctx.author.id}:{ctx.channel.id}"
    if not rl.allow(key):
        await ctx.reply("calma aí chefe 😅 (espera uns segundos)")
        return

    await ctx.typing()

    mem = channel_memory.get(ctx.channel.id, [])
    # adiciona “fala do usuário” no contexto
    mem.append({"role": "user", "content": f"{ctx.author.display_name}: {pergunta}"})

    try:
        resposta = ask_llm(pergunta, context=mem, model=MODEL)
    except Exception as e:
        await ctx.reply(f"deu ruim aqui 😭 erro: `{type(e).__name__}`")
        return

    # adiciona resposta no contexto
    mem.append({"role": "assistant", "content": resposta})
    channel_memory[ctx.channel.id] = mem[-12:]  # limita histórico

    # Responder (quebrando se ficar grande)
    if len(resposta) > 1800:
        resposta = resposta[:1800] + "\n\n(continua… pede que eu completo)"

    await ctx.reply(resposta)

@bot.command(name="pblimpar")
async def limpar_memoria(ctx: commands.Context):
    channel_memory.pop(ctx.channel.id, None)
    await ctx.reply("memória limpinha 🧼")

@bot.event
async def on_message(message: discord.Message):
    # Ignora mensagens do próprio bot
    if message.author.bot:
        return

    # Processa comandos normais (!pb etc.)
    await bot.process_commands(message)

    # Verifica se o bot foi mencionado
    if bot.user and bot.user.mentioned_in(message):
        # Remove a menção do texto
        content = message.content.replace(f"<@{bot.user.id}>", "") \
                                 .replace(f"<@!{bot.user.id}>", "") \
                                 .strip()

        if not content:
            await message.reply("fala comigo 😅 manda a pergunta")
            return

        await message.channel.typing()

        try:
            resposta = ask_llm(
                content,
                context=None,  # depois a gente coloca memória
                model=MODEL
            )
        except RateLimitError:
            await message.reply("dei all-in na sabedoria e a cota acabou 🤡 tenta depois")
            return
        except Exception as e:
            await message.reply(f"deu ruim aqui 😭 tenta de novo \n \n {e}")
            return

        # Evita estourar limite do Discord
        if len(resposta) > 1800:
            resposta = resposta[:1800] + "\n\n(se quiser, eu continuo)"

        await message.reply(resposta)

bot.run(TOKEN)
