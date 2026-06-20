import feedparser
import requests
from bs4 import BeautifulSoup
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
import os
import json
from dotenv import load_dotenv

load_dotenv()

# ─── CONFIGURAÇÕES ───────────────────────────────────────
PALAVRAS_CHAVE = [
    "python", "full stack", "fullstack", "desenvolvedor",
    "developer", "automação", "django", "flask", "junior",
    "javascript", "php", "sql", "ti", "tecnologia"
]
EMAIL_REMETENTE = os.getenv("EMAIL_REMETENTE")
EMAIL_SENHA = os.getenv("EMAIL_SENHA")
EMAIL_DESTINO = os.getenv("EMAIL_DESTINO")
HISTORICO_FILE = "vagas_vistas.json"

CORES_FONTE = {
    "Empregos TI": "#0077b5",
    "Indeed Brasil": "#003A9B",
    "GeekHunter": "#6c2eb9",
    "Remotar": "#00875a",
    "Trabalha Brasil": "#e07b00",
}

# ─── HISTÓRICO ───────────────────────────────────────────
def carregar_historico():
    if os.path.exists(HISTORICO_FILE):
        with open(HISTORICO_FILE, "r") as f:
            return set(json.load(f))
    return set()

def salvar_historico(vistos):
    with open(HISTORICO_FILE, "w") as f:
        json.dump(list(vistos), f)

# ─── FONTE RSS GENÉRICA ──────────────────────────────────
def buscar_vagas_rss(nome, url):
    vagas = []
    try:
        feed = feedparser.parse(url)
        for entry in feed.entries[:30]:
            titulo = entry.get("title", "").lower()
            if any(p in titulo for p in PALAVRAS_CHAVE):
                vagas.append({
                    "titulo": entry.get("title", "Sem título"),
                    "empresa": entry.get("author", "Não informado"),
                    "link": entry.get("link", "#"),
                    "fonte": nome
                })
    except Exception as e:
        print(f"  ⚠️ Erro {nome}: {e}")
    return vagas

# ─── FONTE: INDEED (SCRAPING) ────────────────────────────
def buscar_vagas_indeed():
    vagas = []
    termos = ["desenvolvedor+python", "full+stack+junior", "desenvolvedor+javascript"]
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36"
    }

    for termo in termos:
        url = f"https://br.indeed.com/empregos?q={termo}&l=Brasil&sort=date"
        try:
            response = requests.get(url, headers=headers, timeout=10)
            soup = BeautifulSoup(response.text, "html.parser")
            cards = soup.select("[class*='job_seen_beacon']")

            for card in cards[:10]:
                titulo_el = card.select_one("[class*='jobTitle']")
                empresa_el = card.select_one("[class*='companyName']")
                link_el = card.select_one("a[id^='job_']")

                if not titulo_el:
                    continue

                titulo = titulo_el.text.strip()
                empresa = empresa_el.text.strip() if empresa_el else "Não informado"
                link = "https://br.indeed.com" + link_el["href"] if link_el else "#"

                if any(p in titulo.lower() for p in PALAVRAS_CHAVE):
                    vagas.append({
                        "titulo": titulo,
                        "empresa": empresa,
                        "link": link,
                        "fonte": "Indeed Brasil"
                    })
        except Exception as e:
            print(f"  ⚠️ Erro Indeed ({termo}): {e}")

    return vagas

# ─── FONTE: GEEKHUNTER (SCRAPING) ────────────────────────
def buscar_vagas_geekhunter():
    vagas = []
    url = "https://www.geekhunter.com.br/vagas?technology=python&technology=javascript"
    headers = {"User-Agent": "Mozilla/5.0"}

    try:
        response = requests.get(url, headers=headers, timeout=10)
        soup = BeautifulSoup(response.text, "html.parser")
        cards = soup.select(".vacancy-card, [class*='vacancy'], [class*='job-card']")

        for card in cards[:15]:
            titulo_el = card.select_one("h2, h3, [class*='title']")
            empresa_el = card.select_one("[class*='company'], [class*='empresa']")
            link_el = card.select_one("a")

            if not titulo_el:
                continue

            titulo = titulo_el.text.strip()
            empresa = empresa_el.text.strip() if empresa_el else "Não informado"
            link = link_el["href"] if link_el else "#"
            if link.startswith("/"):
                link = "https://www.geekhunter.com.br" + link

            vagas.append({
                "titulo": titulo,
                "empresa": empresa,
                "link": link,
                "fonte": "GeekHunter"
            })
    except Exception as e:
        print(f"  ⚠️ Erro GeekHunter: {e}")

    return vagas

# ─── EMAIL HTML PROFISSIONAL ─────────────────────────────
def montar_email(vagas):
    por_fonte = {}
    for v in vagas:
        por_fonte.setdefault(v["fonte"], []).append(v)

    resumo = "".join([
        f'<span style="background:{CORES_FONTE.get(f,"#555")};color:white;padding:4px 10px;border-radius:20px;margin:4px;display:inline-block;font-size:13px;">📌 {f}: {len(vs)} vagas</span>'
        for f, vs in por_fonte.items()
    ])

    cards = ""
    for v in vagas:
        cor = CORES_FONTE.get(v["fonte"], "#555")
        cards += f"""
        <div style="margin-bottom:16px;padding:16px;border-radius:8px;border-left:5px solid {cor};background:#f9f9f9;box-shadow:0 1px 4px rgba(0,0,0,0.08);">
            <div style="font-size:11px;color:{cor};font-weight:bold;margin-bottom:4px;">{v['fonte'].upper()}</div>
            <div style="font-size:17px;font-weight:bold;color:#1a1a1a;margin-bottom:6px;">💼 {v['titulo']}</div>
            <div style="font-size:13px;color:#555;margin-bottom:12px;">🏢 {v['empresa']}</div>
            <a href="{v['link']}" style="background:{cor};color:white;padding:8px 18px;text-decoration:none;border-radius:5px;font-size:13px;font-weight:bold;">Ver vaga →</a>
        </div>
        """

    html = f"""
    <div style="font-family:Arial,sans-serif;max-width:640px;margin:auto;padding:20px;">
        <div style="background:linear-gradient(135deg,#0077b5,#00a0dc);padding:28px;border-radius:10px;text-align:center;margin-bottom:24px;">
            <div style="font-size:32px;">🤖</div>
            <h1 style="color:white;margin:8px 0;font-size:22px;">Bot de Vagas — Geovane Dev</h1>
            <p style="color:rgba(255,255,255,0.85);margin:0;font-size:14px;">{datetime.now().strftime('%d/%m/%Y às %H:%M')} • {len(vagas)} vagas encontradas</p>
        </div>

        <div style="margin-bottom:20px;text-align:center;">{resumo}</div>

        <h2 style="color:#333;font-size:16px;border-bottom:2px solid #eee;padding-bottom:8px;">📋 Vagas de hoje</h2>
        {cards}

        <div style="margin-top:24px;padding:16px;background:#f0f7ff;border-radius:8px;text-align:center;font-size:13px;color:#555;">
            🚀 Bot desenvolvido por <b>Geovane Gonçalves</b> • Python + Automação<br>
            <a href="https://github.com/geovanedevxd" style="color:#0077b5;">github.com/geovanedevxd</a>
        </div>
    </div>
    """
    return html

# ─── ENVIO DE EMAIL ──────────────────────────────────────
def enviar_email(vagas):
    if not vagas:
        print("Nenhuma vaga nova encontrada hoje.")
        return

    html = montar_email(vagas)
    msg = MIMEMultipart("alternative")
    msg["Subject"] = f"🤖 {len(vagas)} vagas de TI para você — {datetime.now().strftime('%d/%m/%Y')}"
    msg["From"] = EMAIL_REMETENTE
    msg["To"] = EMAIL_DESTINO
    msg.attach(MIMEText(html, "html"))

    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(EMAIL_REMETENTE, EMAIL_SENHA)
            server.sendmail(EMAIL_REMETENTE, EMAIL_DESTINO, msg.as_string())
        print(f"✅ Email enviado com {len(vagas)} vagas!")
    except Exception as e:
        print(f"❌ Erro ao enviar email: {e}")

# ─── SALVAR HISTÓRICO LOCAL ──────────────────────────────
def salvar_txt(vagas):
    with open("historico_vagas.txt", "a", encoding="utf-8") as f:
        f.write(f"\n{'='*50}\n")
        f.write(f"Busca: {datetime.now().strftime('%d/%m/%Y %H:%M')}\n")
        f.write(f"{'='*50}\n")
        for v in vagas:
            f.write(f"[{v['fonte']}] {v['titulo']} — {v['empresa']}\n{v['link']}\n\n")

# ─── MAIN ────────────────────────────────────────────────
if __name__ == "__main__":
    print("🔍 Buscando vagas...")
    historico = carregar_historico()
    vagas = []

    fontes_rss = [
        ("Remotar", "https://remotar.com.br/feed/"),
        ("Programathor", "https://programathor.com.br/feed/vagas"),
        ("Hipsters Jobs", "https://hipsters.jobs/feed/"),
    ]

    for nome, url in fontes_rss:
        resultado = buscar_vagas_rss(nome, url)
        print(f"  → {nome}: {len(resultado)} vagas")
        vagas += resultado

    resultado_indeed = buscar_vagas_indeed()
    print(f"  → Indeed Brasil: {len(resultado_indeed)} vagas")
    vagas += resultado_indeed

    resultado_geek = buscar_vagas_geekhunter()
    print(f"  → GeekHunter: {len(resultado_geek)} vagas")
    vagas += resultado_geek

    # Remove duplicatas e já vistas
    vagas_novas = []
    vistos_hoje = set()
    for v in vagas:
        chave = v["titulo"] + v["empresa"]
        if chave not in historico and chave not in vistos_hoje:
            vistos_hoje.add(chave)
            vagas_novas.append(v)

    historico.update(vistos_hoje)
    salvar_historico(historico)

    print(f"📋 {len(vagas_novas)} vagas novas encontradas.")

    if vagas_novas:
        salvar_txt(vagas_novas)

    enviar_email(vagas_novas)