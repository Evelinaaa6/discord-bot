import asyncio
import discord
import json
import os
import random
import aiohttp
import io
import time
from discord.ext import commands
from discord.ui import View, Button, Select, View
from datetime import timedelta, datetime, timezone

# Fichier pour stocker les warns
WARN_FILE = "warns.json"

# Charger le fichier JSON
if os.path.exists(WARN_FILE):
    try:
        with open(WARN_FILE, "r") as f:
            warn_data = json.load(f)  # renommé
    except json.JSONDecodeError:
        warn_data = {}
else:
    warn_data = {}

def save_warns():
    with open(WARN_FILE, "w") as f:
        json.dump(warn_data, f, indent=4)

# ----------------------------
# Configuration des partenariats
# ----------------------------

CONFIG_FILE = "partnership_config.json"

# Charger la config
if os.path.exists(CONFIG_FILE):
    with open(CONFIG_FILE, "r") as f:
        partnership_config = json.load(f)
else:
    partnership_config = {}

# --- Intents ---
intents = discord.Intents.default()
intents.message_content = True
intents.members = True
intents.guilds = True
intents.messages = True

# --- Création du bot ---
bot = commands.Bot(command_prefix="+", intents=intents, help_command=None)

# --- Événement prêt ---
@bot.event
async def on_ready():
    print(f"✅ Bot connecté en tant que {bot.user}")
    
    # Mettre le bot en "Regarde quelque chose"
    activity = discord.Activity(
        type=discord.ActivityType.watching,  # 'watching' = regarde
        name="Evelina"       # texte affiché
    )
    await bot.change_presence(status=discord.Status.online, activity=activity)

# ----------------------------
# COMMANDES DE MODÉRATION
# ----------------------------
@bot.command()
@commands.has_permissions(kick_members=True)
async def kick(ctx, membre: discord.Member, *, raison="Aucune raison donnée"):
    try:
        await membre.kick(reason=raison)

        # Embed public
        await ctx.send(embed=discord.Embed(
            description=f"🔨 {membre.mention} a été expulsé. Raison : {raison}",
            color=discord.Color.orange()
        ))

        # Embed de log
        log_channel = discord.utils.get(ctx.guild.text_channels, name="logs")
        if log_channel:
            embed = discord.Embed(title="🔨 Kick effectué", color=discord.Color.orange())
            embed.add_field(name="👤 Membre", value=f"{membre} ({membre.mention})", inline=False)
            embed.add_field(name="🧑 Modérateur", value=f"{ctx.author} ({ctx.author.mention})", inline=False)
            embed.add_field(name="💬 Raison", value=raison, inline=False)
            await log_channel.send(embed=embed)

    except Exception as e:
        await ctx.send(f"❌ Impossible de kick {membre.mention}. Erreur : {e}")

# ----------------------------
#   Commande ban
# ----------------------------

@bot.command()
@commands.has_permissions(ban_members=True)
async def ban(ctx, membre: discord.Member, *, raison="Aucune raison donnée"):
    try:
        await membre.ban(reason=raison)

        # Embed public
        await ctx.send(embed=discord.Embed(
            description=f"🚫 {membre.mention} a été banni. Raison : {raison}",
            color=discord.Color.red()
        ))

        # Embed de log
        log_channel = discord.utils.get(ctx.guild.text_channels, name="logs")
        if log_channel:
            embed = discord.Embed(title="🚫 Bannissement", color=discord.Color.red())
            embed.add_field(name="👤 Membre", value=f"{membre} ({membre.mention})", inline=False)
            embed.add_field(name="🧑 Modérateur", value=f"{ctx.author} ({ctx.author.mention})", inline=False)
            embed.add_field(name="💬 Raison", value=raison, inline=False)
            await log_channel.send(embed=embed)

    except Exception as e:
        await ctx.send(f"❌ Impossible de ban {membre.mention}. Erreur : {e}")

# ----------------------------
# Commande clear
# ----------------------------

@bot.command()
@commands.has_permissions(manage_messages=True)
async def clear(ctx, nombre: int):
    try:
        await ctx.channel.purge(limit=nombre + 1)
        await ctx.send(f"🧹 {nombre} messages supprimés.", delete_after=5)
    except Exception as e:
        await ctx.send(f"❌ Impossible de supprimer les messages. Erreur : {e}")

# ----------------------------
# Commande say
# ----------------------------

@bot.command(name="say", help="Faire parler le Bot", category="Public")
async def say(ctx, *, texte: str):
    try:
        await ctx.message.delete()  # Supprime le message de l'utilisateur (optionnel)
        await ctx.send(texte)
    except discord.Forbidden:
        await ctx.send("❌ Je n'ai pas la permission d'envoyer ou de supprimer des messages ici.")
    except Exception as e:
        await ctx.send(f"❌ Une erreur est survenue : {e}")

# ----------------------------
# Tutoriel
# ----------------------------
TUTORIAL_FILE = "tutorial_seen.json"

# Charger les données du tutoriel
if os.path.exists(TUTORIAL_FILE):
    with open(TUTORIAL_FILE, "r") as f:
        tutorial_seen = json.load(f)
else:
    tutorial_seen = {}

# ----------------------------
# Vue du tutoriel
# ----------------------------
class TutorialView(discord.ui.View):
    def __init__(self, author):
        super().__init__(timeout=60)
        self.author = author

    @discord.ui.button(label="Commencer", style=discord.ButtonStyle.green)
    async def start(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user != self.author:
            await interaction.response.send_message("❌ Ce n'est pas toi qui as initié le tutoriel !", ephemeral=True)
            return

        # Marquer l'utilisateur comme ayant vu le tutoriel
        tutorial_seen[str(self.author.id)] = True
        with open(TUTORIAL_FILE, "w") as f:
            json.dump(tutorial_seen, f, indent=4)

        # Fermer le tutoriel
        await interaction.message.delete()
        # Afficher le menu principal
        await help_menu(interaction)

# ----------------------------
# Commande +help
# ----------------------------
@bot.command(name="help")
async def help_command(ctx):
    user_id = str(ctx.author.id)
    if user_id not in tutorial_seen:
        embed = discord.Embed(
            title="📘 Bienvenue dans le tutoriel du bot !",
            description=(
                "Salut ! Je vais te montrer comment utiliser le menu d'aide interactif.\n\n"
                "➡️ Chaque catégorie de commandes a un bouton.\n"
                "➡️ Tu peux revenir à l'accueil à tout moment.\n"
                "➡️ Tu peux voir toutes les commandes en texte avec le bouton prévu.\n\n"
                "Appuie sur **Commencer** pour accéder au menu principal."
            ),
            color=discord.Color.blue()
        )
        view = TutorialView(ctx.author)
        await ctx.send(embed=embed, view=view)
    else:
        await help_menu(ctx)

# ----------------------------
# Menu interactif help
# ----------------------------
async def help_menu(ctx_or_interaction):
    is_interaction = isinstance(ctx_or_interaction, discord.Interaction)
    if is_interaction:
        interaction = ctx_or_interaction
        author = interaction.user
        guild = interaction.guild
    else:
        ctx = ctx_or_interaction
        author = ctx.author
        guild = ctx.guild

    bot_icon = bot.user.avatar.url if bot.user.avatar else None

    # Embed principal (Accueil)
    home_embed = discord.Embed(
        title="📜 Informations du Bot",
        description=(
            "Bienvenue dans le menu d'aide d'Évelinα !\n\n"
            "**👩 Créatrice :** Évelinα\n"
            "**🛠 Version :** V1\n"
            "**💻 Langage :** Python\n"
            "**🌐 Serveur Discord :** [Rejoindre le serveur](https://discord.gg/7MeFGU29Fp)"
        ),
        color=discord.Color.dark_purple()
    )
    home_embed.add_field(
        name="ℹ️ Commandes",
        value="Sélectionne une catégorie ci-dessous pour voir les commandes correspondantes ou toutes les commandes.",
        inline=False
    )
    home_embed.set_thumbnail(url=bot_icon)
    home_embed.set_footer(text=f"Demandé par {author} • Développé par Évelina",
                          icon_url=author.avatar.url if author.avatar else None)

    # ----------------------------
    # Vue avec select + boutons
    # ----------------------------
    view = View()

    class HelpSelect(Select):
        def __init__(self):
            options = [
                discord.SelectOption(label="Modération", description="Commandes pour modérer le serveur", emoji="🛡️"),
                discord.SelectOption(label="Utilitaires", description="Commandes pratiques et utiles", emoji="⚙️"),
                discord.SelectOption(label="Fun / Interaction", description="Commandes amusantes et interactives", emoji="🎉"),
                discord.SelectOption(label="Toutes les commandes", description="Voir toutes les commandes en texte", emoji="📜")
            ]
            super().__init__(placeholder="📋 Choisis une catégorie...", min_values=1, max_values=1, options=options)

        async def callback(self, interaction: discord.Interaction):
            if interaction.user != author:
                await interaction.response.send_message("❌ Ce n'est pas toi qui as lancé la commande !", ephemeral=True)
                return

            choice = self.values[0]

            if choice == "Modération":
                embed = discord.Embed(
                    title="🛡️ Commandes de Modération",
                    description=(
                        "🔨 `+kick @membre [raison]`\n"
                        "🚫 `+ban @membre [raison]`\n"
                        "🔇 `+mute @membre [raison]`\n"
                        "⏱️ `+tempmute @membre <durée> [raison]`\n"
                        "🔊 `+unmute @membre`\n"
                        "🧹 `+clear <nombre>`\n"
                        "⚠️ `+warn @membre [raison]`\n"
                        "📝 `+checkwarns @membre`\n"
                        "🗑️ `+clearwarns @membre`\n"
                        "📢 `+announce #salon <message>`\n"
                        "🔄 `+renew` recrée le meme channel\n"
                        "📌 `+setpartnership` set un ping dans un salon partnariat\n"
                        "❌ `+unsetpartnership` retire le partenariat"
                    ),
                    color=discord.Color.orange()
                )
            elif choice == "Utilitaires":
                embed = discord.Embed(
                    title="⚙️ Commandes Utilitaires",
                    description=(
                        "💬 `+say <texte>`\n"
                        "🎭 `+status <type> <texte>`\n"
                        "👤 `+userinfo @membre`\n"
                        "🏡 `+serverinfo`\n"
                        "🏓 `+ping`\n"
                        "✨ `+credits`"
                    ),
                    color=discord.Color.blue()
                )
            elif choice == "Fun / Interaction":
                embed = discord.Embed(
                    title="🎉 Commandes Fun / Interaction",
                    description=(
                        "🤗 `+hug @membre`\n"
                        "💋 `+kiss @membre`\n"
                        "💥 `+slap @membre`\n"
                        "🐾 `+pat @membre`\n"
                        "🎵 `+dance [@membre]`\n"
                        "🤗 `+cuddle [@membre]`"
                    ),
                    color=discord.Color.purple()
                )
            elif choice == "Toutes les commandes":
                embed = discord.Embed(
                    title="📜 Toutes les commandes",
                    description=(
                        "**🛡️ Modération**\n"
                        "🔨 +kick @membre [raison]\n"
                        "🚫 +ban @membre [raison]\n"
                        "🔇 +mute @membre [raison]\n"
                        "⏱️ +tempmute @membre <durée> [raison]\n"
                        "🔊 +unmute @membre\n"
                        "🧹 +clear <nombre>\n"
                        "⚠️ +warn @membre [raison]\n"
                        "📝 +checkwarns @membre\n"
                        "🗑️ +clearwarns @membre\n"
                        "📢 +announce #salon <message>\n"
                        "🔄 +renew\n"
                        "📌 +setpartnership\n"
                        "❌ +unsetpartnership\n\n"
                        "**⚙️ Utilitaires**\n"
                        "💬 +say <texte>\n"
                        "🎭 +status <type> <texte>\n"
                        "👤 +userinfo @membre\n"
                        "🏡 +serverinfo\n"
                        "🏓 +ping\n"
                        "✨ +credits\n\n"
                        "**🎉 Fun / Interaction**\n"
                        "🤗 +hug @membre\n"
                        "💋 +kiss @membre\n"
                        "💥 +slap @membre\n"
                        "🐾 +pat @membre\n"
                        "🎵 +dance [@membre]\n"
                        "🤗 +cuddle [@membre]"
                    ),
                    color=discord.Color.gold()
                )

            embed.set_thumbnail(url=bot_icon)
            embed.set_footer(text=f"Demandé par {author} • Développé par Évelina",
                             icon_url=author.avatar.url if author.avatar else None)
            await interaction.response.edit_message(embed=embed, view=view)

    view.add_item(HelpSelect())

    # Bouton Accueil
    class HomeButton(Button):
        def __init__(self):
            super().__init__(label="🏠 Accueil", style=discord.ButtonStyle.blurple)

        async def callback(self, interaction: discord.Interaction):
            if interaction.user != author:
                await interaction.response.send_message("❌ Ce n'est pas toi qui as lancé la commande !", ephemeral=True)
                return
            await interaction.response.edit_message(embed=home_embed, view=view)

    # Bouton Fermer
    class CloseButton(Button):
        def __init__(self):
            super().__init__(label="❌ Fermer", style=discord.ButtonStyle.red)

        async def callback(self, interaction: discord.Interaction):
            if interaction.user != author:
                await interaction.response.send_message("❌ Ce n'est pas toi qui as lancé la commande !", ephemeral=True)
                return
            await interaction.message.delete()

    view.add_item(HomeButton())
    view.add_item(CloseButton())

    # Envoyer l'embed
    if is_interaction:
        if not interaction.response.is_done():
            await interaction.response.send_message(embed=home_embed, view=view)
        else:
            await interaction.followup.send(embed=home_embed, view=view)
    else:
        await ctx.send(embed=home_embed, view=view)

# ----------------------------
# Commandes de Warns
# ----------------------------

@bot.command(name="warn", help="Warn un membre.", category="Modération")
@commands.has_permissions(moderate_members=True)
async def warn(ctx, member: discord.Member, *, reason: str = "Aucune raison donnée"):
    user_id = str(member.id)

    # Vérifie si le fichier JSON existe et charge les warns
    try:
        with open("warns.json", "r") as f:
            warns_data = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        warns_data = {}

    if user_id not in warns_data:
        warns_data[user_id] = []

    # Ajout du nouvel avertissement
    warns_data[user_id].append({
        "reason": reason,
        "moderator": ctx.author.name,
        "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    })

    # Sauvegarde des warns
    with open("warns.json", "w") as f:
        json.dump(warns_data, f, indent=4)

    # --- 1️⃣ Embed public ---
    embed_public = discord.Embed(
        title="⚠️ Avertissement",
        description=(
            f"**{member.mention}** a reçu un avertissement !\n"
            f"💬 Raison : {reason}\n"
            f"👮 Modérateur : {ctx.author.mention}"
        ),
        color=discord.Color.orange()
    )
    await ctx.send(embed=embed_public)

    # --- 2️⃣ DM au membre ---
    try:
        embed_dm = discord.Embed(
            title="🚨 Vous avez reçu un avertissement",
            description=(
                f"Serveur : **{ctx.guild.name}**\n"
                f"💬 Raison : {reason}\n"
                f"👮 Modérateur : {ctx.author.name}\n"
                f"📅 Date : {datetime.now().strftime('%d/%m/%Y %H:%M')}"
            ),
            color=discord.Color.red()
        )
        await member.send(embed=embed_dm)
    except discord.Forbidden:
        await ctx.send(f"⚠️ Impossible d’envoyer un message privé à {member.mention} (DM fermés).")

    # --- 3️⃣ Log ---
    embed_log = discord.Embed(
        title="🧾 Avertissement enregistré",
        color=discord.Color.orange(),
        timestamp=discord.utils.utcnow()
    )
    embed_log.add_field(name="👤 Membre", value=f"{member} ({member.mention})", inline=False)
    embed_log.add_field(name="🧑 Modérateur", value=f"{ctx.author} ({ctx.author.mention})", inline=False)
    embed_log.add_field(name="💬 Raison", value=reason, inline=False)
    embed_log.add_field(name="📅 Date", value=datetime.now().strftime("%d/%m/%Y %H:%M"), inline=False)
    await log_action(ctx.guild, embed_log)

# ----------------------------
# Commande checkwarns
# ----------------------------
from discord.ext.commands import MemberConverter, BadArgument

@bot.command(name="checkwarns", help="Verifie les warns d'une personne.", category="Modération")
@commands.has_permissions(kick_members=True)
async def checkwarns(ctx, *, cible: str = None):
    """
    +checkwarns @membre  OR +checkwarns membreID  OR +checkwarns name#1234
    Si rien n'est fourni, affichera les warns de l'auteur.
    """
    # 1) Si rien fourni -> auteur
    if not cible:
        member = ctx.author
    else:
        member = None
        # 2) Essayer converter (gère mentions, IDs, name#discrim)
        try:
            member = await MemberConverter().convert(ctx, cible)
        except BadArgument:
            member = None

        # 3) Si pas trouvé, tenter get_member en extrayant les chiffres (id depuis mention)
        if member is None:
            # Ex: <@!123456789>
            import re
            m = re.search(r'(\d{17,19})', cible)
            if m:
                member_id = int(m.group(1))
                member = ctx.guild.get_member(member_id)

        # 4) Si toujours pas trouvé, tenter par nom (insensible à la casse)
        if member is None:
            lowered = cible.lower()
            for m in ctx.guild.members:
                if (m.name and m.name.lower() == lowered) or (m.display_name and m.display_name.lower() == lowered):
                    member = m
                    break

    if member is None:
        await ctx.send("❌ Membre introuvable. Utilise une mention, un ID, ou `name#discrim`. Exemple : `+checkwarns @User`")
        print(f"[DEBUG] checkwarns: failed to resolve '{cible}' in guild {ctx.guild} (members cached: {len(ctx.guild.members)})")
        return

    # Maintenant on récupère les warns depuis warn_data (ton dict déjà existant)
    user_id = str(member.id)
    if user_id not in warn_data or len(warn_data[user_id]) == 0:
        await ctx.send(embed=discord.Embed(
            description=f"{member.mention} n’a **aucun avertissement**.",
            color=discord.Color.green()
        ))
        return

    # Préparer l'embed d'affichage
    embed = discord.Embed(
        title=f"⚠️ Avertissements de {member}",
        color=discord.Color.orange(),
        timestamp=discord.utils.utcnow()
    )

    for i, w in enumerate(warn_data[user_id], start=1):
        raison = w.get("raison") or w.get("reason") or "Aucune raison fournie"
        moderateur = w.get("moderateur") or w.get("moderator") or "Inconnu"
        date = w.get("timestamp") or w.get("date") or "Date inconnue"
        embed.add_field(
            name=f"Warn {i}",
            value=f"**Raison :** {raison}\n**Modérateur :** {moderateur}\n**Date :** {date}",
            inline=False
        )

    await ctx.send(embed=embed)
    
# ----------------------------
# Commande clearwarns  
# ----------------------------  
@bot.command(name="clearwarns", help="Supprime les warns d'une personne.", category="Modération")
@commands.has_permissions(moderate_members=True)
async def clearwarns(ctx, member: discord.Member):
    user_id = str(member.id)

    # Charger le fichier warns.json
    try:
        with open("warns.json", "r") as f:
            warns_data = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        warns_data = {}

    # Vérifier si le membre a des warns
    if user_id not in warns_data or len(warns_data[user_id]) == 0:
        await ctx.send(embed=discord.Embed(
            description=f"✅ {member.mention} n’a aucun avertissement à effacer.",
            color=discord.Color.green()
        ))
        return

    # Supprimer les warns
    count = len(warns_data[user_id])
    warns_data[user_id] = []

    # Sauvegarde
    with open("warns.json", "w") as f:
        json.dump(warns_data, f, indent=4)

    # --- Embed public ---
    embed_public = discord.Embed(
        title="🧹 Avertissements effacés",
        description=f"Tous les avertissements de {member.mention} ont été supprimés.",
        color=discord.Color.green()
    )
    embed_public.add_field(name="👮 Modérateur", value=ctx.author.mention, inline=False)
    embed_public.add_field(name="🗑️ Nombre de warns supprimés", value=str(count), inline=False)
    await ctx.send(embed=embed_public)

    # --- Embed log ---
    embed_log = discord.Embed(
        title="🧾 Suppression de warns",
        color=discord.Color.green(),
        timestamp=discord.utils.utcnow()
    )
    embed_log.add_field(name="👤 Membre", value=f"{member} ({member.mention})", inline=False)
    embed_log.add_field(name="🧑 Modérateur", value=f"{ctx.author} ({ctx.author.mention})", inline=False)
    embed_log.add_field(name="🗑️ Warns supprimés", value=str(count), inline=False)
    await log_action(ctx.guild, embed_log)
# ----------------------------
# Événement on_message pour les logs personnalisés

@bot.event
async def on_message(message):
    # Ignorer les messages des bots
    if message.author.bot:
        return

    # Ici tu peux ajouter des logs personnalisés
    # Exemple : logger un mot spécifique, ou filtrer certains messages
    # ...

    # IMPORTANT : permet à toutes les commandes de s'exécuter correctement
    await bot.process_commands(message)

# ----------------------------
# Changer le status du bot
# ----------------------------

@bot.command()
@commands.has_permissions(administrator=True)  # seulement les admins peuvent changer le status
async def status(ctx, type: str, *, texte: str):
    """
    Change le status du bot.
    Usage : +status <type> <texte>
    Types possibles : joue, regarde, écoute, stream
    """
    type = type.lower()
    activity_type = {
        "joue": discord.ActivityType.playing,
        "regarde": discord.ActivityType.watching,
        "écoute": discord.ActivityType.listening,
        "stream": discord.ActivityType.streaming
    }.get(type)

    if not activity_type:
        await ctx.send("❌ Type invalide ! Utilise : joue, regarde, écoute ou stream.")
        return

    activity = discord.Activity(type=activity_type, name=texte)
    await bot.change_presence(status=discord.Status.online, activity=activity)
    await ctx.send(f"✅ Status changé : {type} {texte}")

# ----------------------------
# Helper function for logging
# ----------------------------
async def log_action(guild, embed):
    log_channel = discord.utils.get(guild.text_channels, name="logs")
    if log_channel:
        await log_channel.send(embed=embed)

def basic_embed(title, description, color):
    return discord.Embed(title=title, description=description, color=color)

# ----------------------------
# Helper function for duration parsing
# ----------------------------
def build_mute_embed(member, moderator, action_type, reason=None, until_dt=None):
    """Creates a consistent embed for mute-related actions"""
    embed = discord.Embed(
        title=f"🔇 {action_type.title()} effectué",
        description=f"{member.mention} a été **{action_type}**",
        color=discord.Color.orange()
    )
    embed.add_field(name="👤 Membre", value=f"{member} ({member.mention})", inline=False)
    embed.add_field(name="🧑 Modérateur", value=f"{moderator} ({moderator.mention})", inline=False)
    embed.add_field(name="💬 Raison", value=reason or "Aucune raison donnée", inline=False)
    if until_dt:
        embed.add_field(name="⏰ Jusqu'à", value=f"<t:{int(until_dt.timestamp())}:R>", inline=False)
    return embed

def parse_duration(duration: str) -> timedelta:
    total_seconds = 0
    current_number = ""
    
    for char in duration:
        if char.isdigit():
            current_number += char
        elif char.lower() in ['m', 'h', 'j', 'd']:
            if not current_number:
                return None
            amount = int(current_number)
            if char.lower() == 'm':
                total_seconds += amount * 60
            elif char.lower() == 'h':
                total_seconds += amount * 3600
            elif char.lower() in ['j', 'd']:
                total_seconds += amount * 86400
            current_number = ""
    
    return timedelta(seconds=total_seconds) if total_seconds > 0 else None

# ----------------------------
# commandes de tempmute et unmute
# ----------------------------

@bot.command(name="unmute", help="Demute un membre.", category="Modération")
@commands.has_permissions(moderate_members=True)
async def unmute_cmd(ctx: commands.Context, member: discord.Member):
    try:
        await member.timeout(None, reason=f"Unmute par {ctx.author}")  # argument positionnel None
        await ctx.send(f"🔉 {member.name}#{member.discriminator} est **unmute**.")
        await log_action(ctx.guild, basic_embed("Unmute", f"{member.mention} unmute par {ctx.author.mention}", discord.Colour.green()))
    except discord.Forbidden:
        await ctx.send("❌ Permissions insuffisantes pour unmute (timeout).")

@bot.command(name="tempmute", help="mute la durée que tu veut.", category="Modération")
@commands.has_permissions(moderate_members=True)
async def tempmute_cmd(ctx: commands.Context, member: discord.Member, duration: str, *, reason: str = None):
    delta = parse_duration(duration)
    if not delta:
        return await ctx.send("❌ Durée invalide. Exemples : `30m`, `2h`, `3j`, ou combinaison `1h30m`.")

    until = datetime.now(timezone.utc) + delta
    try:
        # Timeout du membre
        await member.timeout(until, reason=reason or f"Tempmute {duration} par {ctx.author}")

        # 🔔 Envoi d’un message public dans le salon
        embed_public = discord.Embed(
            title="⏱️ Membre temporairement mute",
            description=f"{member.mention} a été **tempmute** pour `{duration}`.\n"
                        f"🧑 Modérateur : {ctx.author.mention}\n"
                        f"💬 Raison : {reason or 'Aucune raison donnée'}\n"
                        f"⏰ Fin : <t:{int(until.timestamp())}:R>",
            color=discord.Color.orange()
        )
        await ctx.send(embed=embed_public)

        # --- 2️⃣ Message privé (DM) ---
        try:
            embed_dm = discord.Embed(
                title="🔇 Vous avez été temporairement mute",
                description=(
                    f"Serveur : **{ctx.guild.name}**\n"
                    f"⏱️ Durée : `{duration}`\n"
                    f"💬 Raison : {reason or 'Aucune raison donnée'}\n"
                    f"👮 Modérateur : {ctx.author.name}\n"
                    f"⏰ Fin du mute : <t:{int(until.timestamp())}:R>"
                ),
                color=discord.Color.red()
            )
            await member.send(embed=embed_dm)
        except discord.Forbidden:
            await ctx.send(f"⚠️ Impossible d’envoyer un DM à {member.mention} (DM fermés).")

        # 📜 Envoi dans les logs
        embed_log = discord.Embed(
            title="🕒 Tempmute effectué",
            color=discord.Color.orange(),
            timestamp=discord.utils.utcnow()
        )
        embed_log.add_field(name="👤 Membre", value=f"{member} ({member.mention})", inline=False)
        embed_log.add_field(name="🧑 Modérateur", value=f"{ctx.author} ({ctx.author.mention})", inline=False)
        embed_log.add_field(name="💬 Raison", value=reason or "Aucune raison donnée", inline=False)
        embed_log.add_field(name="⏰ Durée", value=f"{duration} (jusqu’à <t:{int(until.timestamp())}:R>)", inline=False)
        await log_action(ctx.guild, embed_log)

    except discord.Forbidden:
        await ctx.send("❌ Permissions insuffisantes pour effectuer le tempmute.")
    except Exception as e:
        await ctx.send(f"❌ Erreur : {e}")

# ----------------------------
# Commande mute (27 jours) automatique
# ----------------------------

@bot.command(name="mute", help="Mute un membre 27j automatiquement.", category="Modération")
@commands.has_permissions(moderate_members=True)
async def mute_cmd(ctx: commands.Context, member: discord.Member, *, reason: str = None):
    """
    Mute un membre pendant 7 jours maximum (timeout) et envoie un DM.
    """
    try:
        # Durée du mute (27 jours)
        until = (datetime.now(timezone.utc) + timedelta(days=27)).replace(microsecond=0)
        await member.timeout(until, reason=reason or f"Mute par {ctx.author}")

        # --- Embed public + DM ---
        embed = discord.Embed(
            title="🔇 Membre Muté",
            description=f"{member.mention} a été **muté pendant 27 jours.**",
            color=discord.Color.orange(),
            timestamp=discord.utils.utcnow()
        )
        embed.add_field(name="🧑 Modérateur", value=f"{ctx.author.mention}", inline=True)
        embed.add_field(name="💬 Raison", value=reason or "Aucune raison donnée", inline=True)
        embed.add_field(name="⏰ Fin du mute", value=f"<t:{int(until.timestamp())}:R>", inline=False)
        embed.set_footer(text=f"ID : {member.id}")

        # Envoi public
        await ctx.send(embed=embed)

        # Envoi DM
        try:
            await member.send(embed=discord.Embed(
                title="🔇 Vous avez été muté",
                description=f"Vous êtes **muté sur {ctx.guild.name}** pour 27 jours.\n💬 Raison : {reason or 'Aucune raison donnée'}\n⏰ Fin du mute : <t:{int(until.timestamp())}:R>",
                color=discord.Color.red()
            ))
        except discord.Forbidden:
            await ctx.send(f"⚠️ Impossible d'envoyer un DM à {member.mention} (DM fermés).")

        # Log
        log_channel = discord.utils.get(ctx.guild.text_channels, name="logs")
        if log_channel:
            try:
                await log_channel.send(embed=embed)
            except discord.Forbidden:
                await ctx.send("❌ Je n'ai pas la permission d'envoyer des messages dans le salon logs.")
            except Exception as e:
                await ctx.send(f"❌ Une erreur est survenue lors de l'envoi du log : {e}")
    except Exception as e:
        await ctx.send(f"❌ Une erreur est survenue lors du mute : {e}")

# ----------------------------
# Commande userinfo
# ----------------------------

@bot.command(name="userinfo", help="Affiche les informations d'un membre.", category="Utilitaires")
async def userinfo(ctx, member: discord.Member = None):
    member = member or ctx.author  # Si aucun membre mentionné, prend l'auteur du message

    embed = discord.Embed(
        title=f"👤 Informations sur {member}",
        color=discord.Color.blue(),
        timestamp=discord.utils.utcnow()
    )

    # Informations principales
    embed.add_field(name="Nom complet", value=f"{member} ({member.id})", inline=False)
    embed.add_field(name="Surnom", value=member.display_name, inline=True)
    embed.add_field(name="Bot ?", value="✅ Oui" if member.bot else "❌ Non", inline=True)
    embed.add_field(name="Compte créé le", value=member.created_at.strftime("%d/%m/%Y %H:%M:%S"), inline=False)
    embed.add_field(name="Rejoint le serveur", value=member.joined_at.strftime("%d/%m/%Y %H:%M:%S") if member.joined_at else "Inconnu", inline=False)

    # Rôles
    roles = [role.mention for role in member.roles if role.name != "@everyone"]
    embed.add_field(name=f"Rôles ({len(roles)})", value=", ".join(roles) if roles else "Aucun", inline=False)

    # Avatar
    embed.set_thumbnail(url=member.avatar.url if member.avatar else member.default_avatar.url)

    # Footer
    embed.set_footer(text=f"Demandé par {ctx.author}", icon_url=ctx.author.avatar.url if ctx.author.avatar else None)

    await ctx.send(embed=embed)

# ----------------------------
# Commande serverinfo
# ----------------------------

@bot.command(name="serverinfo", help="Affiche les informations du serveur.", category="Utilitaires")
async def serverinfo(ctx):
    guild = ctx.guild

    embed = discord.Embed(
        title=f"🏡 Informations sur {guild.name}",
        color=discord.Color.purple(),
        timestamp=discord.utils.utcnow()
    )

    # Informations générales
    embed.add_field(name="Nom du serveur", value=guild.name, inline=False)
    embed.add_field(name="ID du serveur", value=guild.id, inline=False)
    embed.add_field(name="Propriétaire", value=f"{guild.owner} ({guild.owner.id})", inline=False)
    embed.add_field(name="Niveau de boost", value=f"{guild.premium_tier} ({guild.premium_subscription_count} boosts)", inline=True)
    embed.add_field(name="Date de création", value=guild.created_at.strftime("%d/%m/%Y %H:%M:%S"), inline=False)

    # Statistiques
    embed.add_field(name="Membres", value=f"{guild.member_count}", inline=True)
    embed.add_field(name="Salons texte", value=len(guild.text_channels), inline=True)
    embed.add_field(name="Salons vocaux", value=len(guild.voice_channels), inline=True)
    embed.add_field(name="Rôles", value=len(guild.roles), inline=True)
    embed.add_field(name="Émojis", value=len(guild.emojis), inline=True)
    embed.add_field(name="Salons catégorie", value=len(guild.categories), inline=True)

    # Icône du serveur
    embed.set_thumbnail(url=guild.icon.url if guild.icon else None)

    # Footer
    embed.set_footer(text=f"Demandé par {ctx.author}", icon_url=ctx.author.avatar.url if ctx.author.avatar else None)

    await ctx.send(embed=embed)

# ----------------------------
# Commande announce
# ----------------------------

@bot.command(name="announce", help="Faire une annonce avec ping @everyone.", category="Utilitaires")
@commands.has_permissions(administrator=True)  # Seuls les admins peuvent utiliser
async def announce(ctx, channel: discord.TextChannel, *, message):
    """
    Usage : +announce #salon Message ici
    Exemple : +announce #general Bonjour tout le monde !
    """

    embed = discord.Embed(
        title="📢 Annonce",
        description=message,
        color=discord.Color.gold(),
        timestamp=discord.utils.utcnow()
    )

    try:
        # Envoyer l'annonce avec ping @everyone
        await channel.send("@everyone", embed=embed)
        # Supprimer le message de commande pour plus de propreté
        await ctx.message.delete()
        # Confirmation temporaire
        await ctx.send(f"✅ Annonce envoyée dans {channel.mention} avec ping everyone.", delete_after=5)
    except discord.Forbidden:
        await ctx.send("❌ Je n'ai pas la permission d'envoyer des messages ou de ping @everyone dans ce salon.")
    except Exception as e:
        await ctx.send(f"❌ Une erreur est survenue : {e}")

# ----------------------------
# Commande ping
# ----------------------------

@bot.command(name="ping", help="Vérifie la latence du bot.", category="Utilitaires")
async def ping(ctx):
    # Latence en millisecondes
    latency_ms = round(bot.latency * 1000)

    # Choix de l'emoji selon la latence
    if latency_ms < 100:
        status_emoji = ""  # rapide
        status_text = "🟢 Très rapide !"
    elif latency_ms < 200:
        status_emoji = ""  # moyenne
        status_text = "🟡 Moyenne..."
    else:
        status_emoji = ""  # lente
        status_text = "🔴 Un peu lente !"

    embed = discord.Embed(
        title=f"🏓 Pong ! {status_emoji}",
        description=f"La latence du bot est de **{latency_ms} ms**.\n{status_text}",
        color=discord.Color.green() if latency_ms < 200 else discord.Color.orange() if latency_ms < 400 else discord.Color.red()
    )
    await ctx.send(embed=embed)

# ----------------------------
# Commande credits
# ----------------------------

@bot.command()
async def credits(ctx):
    embed = discord.Embed(
        title="✨ Crédits du Bot ✨",
        description="Voici toutes les informations sur ce merveilleux bot !",
        color=discord.Color.dark_purple()  # Couleur plus élégante
    )
    
    # Champs avec emojis
    embed.add_field(name="👩 Créatrice", value="Évelinα", inline=True)
    embed.add_field(name="🛠 Version", value="V1", inline=True)
    embed.add_field(name="💻 Langage", value="Python", inline=True)
    embed.add_field(name="🌐 Lien utile", value="[Rejoindre le serveur Discord](https://discord.gg/7MeFGU29Fp)", inline=False)
    
    # Footer avec emoji et timestamp
    embed.set_footer(text="💖 Merci d'utiliser ce bot !")
    embed.timestamp = discord.utils.utcnow()
    
    # Ajout d'une miniature (thumbnail) et image principale
    #a rajouter quand je veut --->>  embed.set_thumbnail(url="...")  # Logo ou avatar du bot
    #a rajouter quand je veut --->>  embed.set_image(url="...")  # Image de fond stylée

    # Ajouter un champ supplémentaire décoratif
    embed.add_field(name="🎉 Amusez-vous bien !", value="N'hésitez pas à inviter vos amis et profiter du bot !", inline=False)

    await ctx.send(embed=embed)

# ----------------------------
# Commande hug
# ----------------------------

@bot.command(name="hug")
async def hug(ctx, member: discord.Member = None):
    if member is None:
        await ctx.send("🤗 Tu dois mentionner quelqu’un à câliner ! Exemple : `+hug @Evelina`")
        return

    if member == ctx.author:
        await ctx.send("🥺 Tu ne peux pas te faire un câlin à toi-même... mais je t’en fais un virtuel 💖")
        return

    # Récupère un gif aléatoire depuis l’API Nekos.best
    async with aiohttp.ClientSession() as session:
        async with session.get("https://nekos.best/api/v2/hug") as resp:
            data = await resp.json()
            gif_url = data["results"][0]["url"]

    embed = discord.Embed(
        title="💞 Câlin en cours !",
        description=f"🤗 {ctx.author.mention} fait un énorme câlin à {member.mention} 💕",
        color=discord.Color.pink()
    )
    embed.set_image(url=gif_url)
    embed.set_footer(text="Un câlin plein d’amour 💖")

    await ctx.send(embed=embed)

# ----------------------------
# Commande kiss
# ----------------------------

@bot.command(name="kiss")
async def kiss(ctx, member: discord.Member = None):
    if member is None:
        await ctx.send("💋 Tu dois mentionner quelqu’un à embrasser ! Exemple : `+kiss @Evelina`")
        return

    if member == ctx.author:
        await ctx.send("😳 Tu veux t’embrasser toi-même ? Je ne juge pas 😆💞")
        return

    async with aiohttp.ClientSession() as session:
        async with session.get("https://nekos.best/api/v2/kiss") as resp:
            data = await resp.json()
            gif_url = data["results"][0]["url"]

    embed = discord.Embed(
        title="💞 Bisouuu 💋",
        description=f"{ctx.author.mention} embrasse {member.mention} 😳❤️",
        color=discord.Color.magenta()
    )
    embed.set_image(url=gif_url)
    embed.set_footer(text="Un moment plein d’amour 💞")

    await ctx.send(embed=embed)

# ----------------------------
# Commande slap
# ----------------------------

@bot.command(name="slap")
async def slap(ctx, member: discord.Member = None):
    if member is None:
        await ctx.send("😠 Tu dois mentionner quelqu’un à gifler ! Exemple : `+slap @Evelina`")
        return

    if member == ctx.author:
        await ctx.send("🥴 Tu veux te gifler toi-même ? T’es sûr de ça ? 😂")
        return

    async with aiohttp.ClientSession() as session:
        async with session.get("https://nekos.best/api/v2/slap") as resp:
            data = await resp.json()
            gif_url = data["results"][0]["url"]

    embed = discord.Embed(
        title="💥 SLAP !!",
        description=f"{ctx.author.mention} vient de gifler {member.mention} ! 😱",
        color=discord.Color.orange()
    )
    embed.set_image(url=gif_url)
    embed.set_footer(text="Aïe... ça pique ! 🖐️")

    await ctx.send(embed=embed)

# ----------------------------
# Commande pat
# ----------------------------

@bot.command(name="pat")
async def pat(ctx, member: discord.Member = None):
    if member is None:
        await ctx.send("🐾 Tu dois mentionner quelqu’un à caresser ! Exemple : `+pat @Evelina`")
        return

    if member == ctx.author:
        await ctx.send("😺 Tu veux te caresser toi-même ? Trop mignon 🥰")
        return

    async with aiohttp.ClientSession() as session:
        async with session.get("https://nekos.best/api/v2/pat") as resp:
            data = await resp.json()
            gif_url = data["results"][0]["url"]

    embed = discord.Embed(
        title="🐾 Câlin et caresse 💕",
        description=f"{ctx.author.mention} caresse gentiment {member.mention} 😻",
        color=discord.Color.pink()
    )
    embed.set_image(url=gif_url)
    embed.set_footer(text="Un moment tout doux 💞")

    await ctx.send(embed=embed)

# ----------------------------
# Commande dance
# ----------------------------

@bot.command(name="dance")
async def dance(ctx, member: discord.Member = None):
    """
    Commande pour danser avec quelqu’un (ou tout seul si personne n’est mentionnée 💃)
    """
    async with aiohttp.ClientSession() as session:
        async with session.get("https://nekos.best/api/v2/dance") as resp:
            data = await resp.json()
            gif_url = data["results"][0]["url"]

    if member is None:
        description = f"💃 {ctx.author.mention} se met à danser tout seul comme un(e) pro ! 🎶"
    elif member == ctx.author:
        description = f"😂 {ctx.author.mention} fait une danse solo devant le miroir !"
    else:
        description = f"🕺 {ctx.author.mention} danse avec {member.mention} sur le dancefloor ! 💫"

    embed = discord.Embed(
        title="🎵 Let's Dance ! 💃",
        description=description,
        color=discord.Color.random()
    )
    embed.set_image(url=gif_url)
    embed.set_footer(text="Musique, Maestro 🎶")

    await ctx.send(embed=embed)

# ----------------------------
# Commande cuddle
# ----------------------------

@bot.command(name="cuddle")
async def cuddle(ctx, member: discord.Member = None):
    """
    Fais un câlin à quelqu’un (ou tout seul si personne n’est mentionnée 🤗)
    """
    async with aiohttp.ClientSession() as session:
        async with session.get("https://nekos.best/api/v2/cuddle") as resp:
            data = await resp.json()
            gif_url = data["results"][0]["url"]

    if member is None:
        description = f"🤗 {ctx.author.mention} se fait un gros câlin tout seul... trop mignon 🥺"
    elif member == ctx.author:
        description = f"😂 {ctx.author.mention} se fait un câlin à lui-même, self-love avant tout 💖"
    else:
        description = f"💞 {ctx.author.mention} fait un câlin tout doux à {member.mention} ! 🥰"

    embed = discord.Embed(
        title="🤗 Câlin doux !",
        description=description,
        color=discord.Color.pink()
    )
    embed.set_image(url=gif_url)
    embed.set_footer(text="Un câlin, ça fait toujours du bien 💕")

    await ctx.send(embed=embed)

# ----------------------------
# Commande renew
# ----------------------------

class ConfirmView(View):
    def __init__(self, author):
        super().__init__(timeout=30)
        self.author = author
        self.value = None

    @discord.ui.button(label="✅ Confirmer", style=discord.ButtonStyle.green)
    async def confirm(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user != self.author:
            await interaction.response.send_message("❌ Ce n'est pas toi qui as initié la commande !", ephemeral=True)
            return
        self.value = True
        self.stop()
        await interaction.response.send_message("✅ Confirmation reçue. Le channel sera réinitialisé dans 5 secondes...", ephemeral=True)

    @discord.ui.button(label="❌ Annuler", style=discord.ButtonStyle.red)
    async def cancel(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user != self.author:
            await interaction.response.send_message("❌ Ce n'est pas toi qui as initié la commande !", ephemeral=True)
            return
        self.value = False
        self.stop()
        await interaction.response.send_message("❌ Réinitialisation annulée.", ephemeral=True)

@bot.command()
@commands.has_permissions(administrator=True)
async def renew(ctx):
    author = ctx.author
    channel = ctx.channel

    # Créer la vue de confirmation
    view = ConfirmView(author)
    await ctx.send(f"⚠️ Veux-tu vraiment réinitialiser le channel **{channel.name}** ?", view=view)
    await view.wait()

    if view.value is None or view.value is False:
        return  # Annulé ou timeout

    # Récupérer les informations du channel
    name = channel.name
    topic = channel.topic
    nsfw = channel.nsfw
    position = channel.position
    category = channel.category
    overwrites = channel.overwrites

    # Sauvegarde des messages
    backup = []
    async for msg in channel.history(limit=None):
        backup.append({
            "author": str(msg.author),
            "author_id": msg.author.id,
            "content": msg.content,
            "attachments": [att.url for att in msg.attachments],
            "created_at": str(msg.created_at)
        })

    backup_file = f"backup_{channel.id}.json"
    with open(backup_file, "w", encoding="utf-8") as f:
        json.dump(backup, f, ensure_ascii=False, indent=4)

    # Envoyer le backup en DM à l'auteur
    try:
        await ctx.author.send(f"Voici la sauvegarde du salon {channel.name} :", file=discord.File(backup_file))
    except:
        await ctx.send("⚠️ Impossible d'envoyer la sauvegarde en DM à l'auteur.")

    # Compte à rebours de 5 secondes visible
    countdown_msg = await channel.send("⚠️ Le channel sera réinitialisé dans 5 secondes...")
    for i in range(5, 0, -1):
        await countdown_msg.edit(content=f"⚠️ Le channel sera réinitialisé dans {i} secondes...")
        await asyncio.sleep(1)

    # Supprimer le channel
    await channel.delete(reason=f"Channel renew par {author}")

    # Recréer le channel au même endroit
    if category is not None:
        new_channel = await category.create_text_channel(
            name=name,
            overwrites=overwrites,
            topic=topic,
            nsfw=nsfw,
            reason=f"Channel renew par {author}"
        )
    else:
        new_channel = await ctx.guild.create_text_channel(
            name=name,
            overwrites=overwrites,
            topic=topic,
            nsfw=nsfw,
            reason=f"Channel renew par {author}"
        )

    # Placer le channel à la même position
    await new_channel.edit(position=position)

    await new_channel.send(f"✅ {author.mention} a réinitialisé ce channel.")

# ----------------------------
# Commande setpartnership
# ----------------------------

@bot.command(name="setpartnership")
@commands.has_permissions(administrator=True)
async def set_partnership(ctx, channel: discord.TextChannel, role: discord.Role, cooldown: int = 300):
    """
    Configure le salon de partenariat et le rôle à ping automatiquement.
    cooldown en secondes (par défaut 300s = 5 minutes)
    """
    partnership_config[str(ctx.guild.id)] = {
        "channel_id": channel.id,
        "role_id": role.id,
        "cooldown": cooldown,
        "last_ping": 0  # timestamp du dernier ping
    }

    with open(CONFIG_FILE, "w") as f:
        json.dump(partnership_config, f, indent=4)

    await ctx.send(f"✅ Salon {channel.mention} configuré pour ping {role.mention} automatiquement ! Cooldown : {cooldown}s")

@bot.event
async def on_message(message):
    if message.author.bot:
        return
    
    guild_id = str(message.guild.id)
    if guild_id in partnership_config:
        config = partnership_config[guild_id]
        if message.channel.id == config["channel_id"] and message.content.strip():
            current_time = time.time()
            if current_time - config["last_ping"] >= config["cooldown"]:
                role = message.guild.get_role(config["role_id"])
                if role:
                    await message.channel.send(f"{role.mention}")
                    await message.add_reaction("✅")  # emoji pour confirmer le ping
                    config["last_ping"] = current_time

                    # sauvegarder la dernière fois du ping
                    with open(CONFIG_FILE, "w") as f:
                        json.dump(partnership_config, f, indent=4)
    
    await bot.process_commands(message)

    # Commande pour désactiver le salon de partenariat
@bot.command()
async def unsetpartnership(ctx):
    guild_id = str(ctx.guild.id)

    if guild_id in partnership_config:
        del partnership_config[guild_id]
        with open(CONFIG_FILE, "w") as f:
            json.dump(partnership_config, f, indent=4)
        await ctx.send("✅ Le salon de partenariat a été désactivé pour ce serveur.")
    else:
        await ctx.send("❌ Aucun salon de partenariat n'était configuré pour ce serveur.")

# ----------------------------
# Commande test
# ----------------------------

# ----------------------------
# Lancer le bot
# ----------------------------

import os
from dotenv import load_dotenv

load_dotenv()
bot.run(os.getenv("TOKEN"))
# Charger le token depuis le fichier .env