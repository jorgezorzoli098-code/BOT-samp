import discord
from discord.ext import tasks, commands
import socket
import struct

bot = commands.Bot(command_prefix="!", intents=discord.Intents.default())

# Configuración del canal y token
CANAL_ID = 1507907113937014804
TOKEN = "MTQ2NDI0NDgwNTY5NjYxODU4Ng.GECzlP.5f0-3hHubQ8rvN9in7fq7ErWXjGO_KWMajD0i8"

# Lista de servidores a monitorear
SERVIDORES = [
    {"ip": "rp.sampdroid.app", "puerto": 7777, "notificado": False},
    {"ip": "sv.sampdroid.app", "puerto": 7777, "notificado": False},
    {"ip": "cv.sampdroid.app", "puerto": 7777, "notificado": False}
]

def consultar_samp(ip, port):
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.settimeout(3.0)
        
        ip_parts = [int(x) for x in ip.split('.')] if ip.replace('.', '').isdigit() else [int(x) for x in socket.gethostbyname(ip).split('.')]
        packet = bytearray(b'SAMP')
        packet.extend(ip_parts)
        packet.append(port & 0xFF)
        packet.append((port >> 8) & 0xFF)
        packet.append(ord('i'))
        
        sock.sendto(packet, (ip, port))
        data, _ = sock.recvfrom(4096)
        sock.close()
        
        if len(data) < 11:
            return None
            
        data = data[11:]
        players = struct.unpack('<H', data[1:3])[0]
        max_players = struct.unpack('<H', data[3:5])[0]
        
        hostname_len = struct.unpack('<I', data[5:9])[0]
        hostname = data[9:9+hostname_len].decode('cp1252', errors='ignore')
        
        return {"hostname": hostname, "players": players, "max_players": max_players}
    except Exception:
        return None

@bot.event
async def on_ready():
    print(f"Bot conectado exitosamente como: {bot.user}")
    print(f"Monitoreando {len(SERVIDORES)} servidores (Filtro: Solo 'boost de paga')...")
    verificar_boosts.start()

@tasks.loop(seconds=30)
async def verificar_boosts():
    canal = bot.get_channel(CANAL_ID)
    if not canal:
        return

    for sv in SERVIDORES:
        ip = sv["ip"]
        puerto = sv["puerto"]
        
        info = consultar_samp(ip, puerto)
        if not info:
            print(f"[-] Sin respuesta de {ip}:{puerto}")
            continue

        nombre_sv = info["hostname"]
        jugadores = info["players"]
        max_jugadores = info["max_players"]
        
        # FILTRO ESPECÍFICO: Busca la frase exacta 'boost de paga'
        hay_boost_paga = "boost de paga" in nombre_sv.lower()
        
        print(f"[+] {ip} -> {nombre_sv} ({jugadores}/{max_jugadores}) | Boost Paga: {hay_boost_paga}")

        if hay_boost_paga and not sv["notificado"]:
            sv["notificado"] = True
            
            embed = discord.Embed(
                title="🚀 ¡BOOST DE PAGA ACTIVADO!",
                description=f"Se detectó el boost de paga en **{ip}**.",
                color=discord.Color.gold()
            )
            embed.add_field(name="Nombre del SV", value=nombre_sv, inline=False)
            embed.add_field(name="Jugadores", value=f"{jugadores}/{max_jugadores}", inline=True)
            embed.add_field(name="IP Directa", value=f"{ip}:{puerto}", inline=True)
            
            await canal.send(content="@everyone ¡Aprovechen a farmear!", embed=embed)
            print(f"🚀 Alerta de Boost de Paga enviada para {ip}")
            
        elif not hay_boost_paga and sv["notificado"]:
            sv["notificado"] = False
            print(f"[-] El boost de paga en {ip} ha finalizado.")

bot.run(TOKEN)
