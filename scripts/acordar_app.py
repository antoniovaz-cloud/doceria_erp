#!/usr/bin/env python3
"""Mantém o aplicativo do Streamlit Community Cloud acordado.

O Streamlit Community Cloud coloca para dormir (hiberna) os aplicativos que ficam cerca de 12 horas sem
nenhum acesso. Este script, executado pelo GitHub Actions (.github/workflows/acordar-app.yml), abre o
aplicativo em um navegador automatizado, como um visitante, e, se ele estiver dormindo, clica no botão
de reativação. Isso mantém o app disponível durante as avaliações.

Variável de ambiente: APP_URL (endereço público do app, ex.: https://meu-app.streamlit.app).
"""
import os, re, sys
from playwright.sync_api import TimeoutError as EsperaEsgotada, sync_playwright

def main():
    url = os.environ.get("APP_URL", "").strip()
    if not url:
        print("APP_URL não definida; nada a fazer. Cadastre a variável no repositório (veja o README, seção 15).")
        return 0
    with sync_playwright() as p:
        navegador = p.chromium.launch()
        pagina = navegador.new_page()
        pagina.goto(url, wait_until="domcontentloaded", timeout=90000)
        botao = pagina.get_by_role("button", name=re.compile(r"back up", re.I))   # "Yes, get this app back up!"
        try:
            botao.wait_for(timeout=15000)
            botao.click()
            print("O app estava dormindo: botão de reativação clicado.")
            pagina.wait_for_timeout(45000)                                          # tempo para o app reiniciar
        except EsperaEsgotada:
            print("O app já estava acordado.")
        pagina.wait_for_selector('[data-testid="stApp"]', timeout=120000)
        print(f"OK: app acessível em {url} (título: {pagina.title()!r}).")
        navegador.close()
    return 0

if __name__ == "__main__":
    sys.exit(main())
