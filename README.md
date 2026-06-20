# 🤖 Bot de Vagas de TI

Bot desenvolvido em Python que busca vagas de tecnologia automaticamente em múltiplas fontes e envia um email diário formatado com as oportunidades encontradas.

## ✨ Funcionalidades

- 🔍 Busca vagas em múltiplas fontes (Indeed, Remotar, Programathor e mais)
- 📧 Envia email diário com layout profissional em HTML
- 🧠 Memória de vagas já vistas — sem repetição
- 📝 Histórico local salvo em `.txt`
- ☁️ Roda automaticamente na nuvem via GitHub Actions (todo dia útil às 8h)

## 🛠️ Tecnologias

- Python 3.11
- feedparser
- BeautifulSoup4
- smtplib
- GitHub Actions (automação na nuvem)

## ⚙️ Como usar

1. Clone o repositório
2. Instale as dependências: `pip install -r requirements.txt`
3. Crie um arquivo `.env` com suas credenciais: