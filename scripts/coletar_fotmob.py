#!/usr/bin/env python3
"""Coleta o JSON completo de um jogador no FotMob usando navegador real (Playwright).

Exemplos (na raiz do projeto):
    python3 scripts/coletar_fotmob.py --id 1407217
    python3 scripts/coletar_fotmob.py "Henry Mosquera"
    python3 scripts/coletar_fotmob.py --id 1353421 --out dados/fotmob_gomez_raw.json
    python3 scripts/coletar_fotmob.py --headed "Andres Gomez"   # abre janela visível

Requisitos:
    Python com playwright já instalado (`python3 -c "import playwright"`), ou:
        pip install --no-input playwright
        python3 -m playwright install chromium

O script não instala dependências automaticamente nem faz scraping em massa.
O acesso direto via HTTP ao site costuma retornar 403; por isso a página é
aberta em Chromium e o JSON é lido do elemento `script#__NEXT_DATA__`.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
import unicodedata
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEARCH_URL = "https://apigw.fotmob.com/searchapi/suggest"
PLAYER_URL = "https://www.fotmob.com/en-GB/players/{id}/{slug}"


def slugify(text: str) -> str:
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    text = text.lower().replace("'", "")
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-") or "player"


def search_player(name: str, lang: str = "en") -> list[dict]:
    url = SEARCH_URL + "?" + urllib.parse.urlencode({"term": name, "lang": lang})
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.load(resp)
    candidates: list[dict] = []
    for group in data.get("squadMemberSuggest", []) or []:
        for opt in group.get("options", []) or []:
            payload = opt.get("payload") or {}
            if payload.get("id"):
                candidates.append(
                    {
                        "id": str(payload["id"]),
                        "name": (opt.get("text") or "").split("|")[0],
                        "teamName": payload.get("teamName"),
                        "teamId": payload.get("teamId"),
                        "score": opt.get("score"),
                    }
                )
    # Remove duplicatas mantendo a ordem.
    seen = set()
    unique = []
    for c in candidates:
        if c["id"] in seen:
            continue
        seen.add(c["id"])
        unique.append(c)
    return unique


def extract_next_data(page, timeout_s: float) -> dict:
    deadline = time.time() + timeout_s
    last_err = None
    while time.time() < deadline:
        try:
            raw = page.evaluate(
                """() => {
                    const script = document.querySelector('#__NEXT_DATA__')
                        || [...document.querySelectorAll('script')].find(s => (s.textContent || '').includes('"pageProps"'));
                    if (!script) return null;
                    const nd = JSON.parse(script.textContent);
                    const data = nd.props && nd.props.pageProps && nd.props.pageProps.data;
                    return data ? JSON.stringify(data) : null;
                }"""
            )
            if raw:
                return json.loads(raw)
        except Exception as exc:  # página ainda carregando / JSON incompleto
            last_err = exc
        time.sleep(0.5)
    raise RuntimeError(f"Não foi possível extrair #__NEXT_DATA__ em {timeout_s:.0f}s. Último erro: {last_err}")


def collect(player_id: str, name: str | None, out_path: Path, headed: bool, timeout_s: float) -> None:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        sys.exit(
            "Playwright não está instalado no Python atual.\n"
            "Instale com:\n"
            "  pip install --no-input playwright\n"
            "  python3 -m playwright install chromium"
        )

    slug = slugify(name) if name else "player"
    url = PLAYER_URL.format(id=player_id, slug=slug)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=not headed)
        context = browser.new_context(
            locale="en-GB",
            user_agent=(
                "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
            ),
        )
        page = context.new_page()
        page.goto(url, wait_until="domcontentloaded", timeout=max(30000, int(timeout_s * 1000)))
        data = extract_next_data(page, timeout_s)
        final_url = page.url
        browser.close()

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"URL: {final_url}")
    print(f"Jogador: {data.get('name')} (id {data.get('id')})")
    print(f"Arquivo: {out_path} ({out_path.stat().st_size} bytes)")
    print(f"Chaves: {', '.join(data.keys())}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Coleta JSON bruto de jogador do FotMob via Playwright.")
    parser.add_argument("query", nargs="?", help="Nome do jogador ou ID numérico")
    parser.add_argument("--id", dest="player_id", help="ID FotMob do jogador")
    parser.add_argument("--name", help="Nome usado para montar a URL (opcional com --id)")
    parser.add_argument("--out", help="Caminho do JSON de saída")
    parser.add_argument("--lang", default="en", help="Idioma da busca (default: en)")
    parser.add_argument("--headed", action="store_true", help="Abrir Chromium visível em vez de headless")
    parser.add_argument("--timeout", type=float, default=45.0, help="Timeout em segundos (default: 45)")
    args = parser.parse_args()

    if not args.player_id and not args.query:
        parser.error("Informe um nome, um ID posicional ou --id.")

    candidates = []
    if args.player_id:
        player_id = str(args.player_id)
        name = args.name
    elif args.query and re.fullmatch(r"\d+", args.query.strip()):
        player_id = args.query.strip()
        name = args.name
    else:
        query = args.query or ""
        candidates = search_player(query, args.lang)
        if not candidates:
            sys.exit(f"Nenhum jogador encontrado para: {query!r}")
        if len(candidates) > 1:
            print("Candidatos encontrados (usando o de maior score; refaça com --id se necessário):")
            for c in candidates:
                print(f"  id={c['id']} nome={c['name']} time={c['teamName']} score={c['score']}")
        chosen = candidates[0]
        player_id = chosen["id"]
        name = chosen["name"]

    if name is None:
        # Sem nome, usa slug genérico; a URL do FotMob redireciona para o slug correto.
        name = None
    slug = slugify(name) if name else f"player-{player_id}"
    out = Path(args.out) if args.out else ROOT / "dados" / f"fotmob_{slug}_raw.json"
    if not out.is_absolute():
        out = (Path.cwd() / out).resolve()
    collect(player_id, name, out, args.headed, args.timeout)


if __name__ == "__main__":
    main()
