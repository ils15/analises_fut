# Como coletar dados de qualquer jogador no FotMob

Guia reproduzível para coletar o JSON completo de um jogador (ou atualizar os dois já existentes) usando navegador real. Última validação: **17/12/2026**.

## Visão geral do fluxo

1. Descobrir o ID do jogador pela API de sugestão do FotMob.
2. Abrir a página do jogador em navegador real (Playwright/Chromium).
3. Extrair `#__NEXT_DATA__` → `props.pageProps.data`.
4. Salvar em `dados/fotmob_<slug>_raw.json`.
5. Opcional: processar para a versão estruturada e para a base de comparação.

Não fazer requisição HTTP direta na página do jogador: o site responde **403**. O JSON só é obtido com a página renderizada em navegador.

---

## Passo 1 — Descobrir o ID do jogador

API de busca (funciona sem autenticação; retorna JSON):

```bash
python3 - <<'PY'
import json, urllib.parse, urllib.request
term = "Henry Mosquera"
url = "https://apigw.fotmob.com/searchapi/suggest?" + urllib.parse.urlencode({"term": term, "lang": "en"})
req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
with urllib.request.urlopen(req, timeout=20) as r:
    data = json.load(r)
for group in data.get("squadMemberSuggest", []):
    for opt in group.get("options", []):
        p = opt.get("payload", {})
        print(p.get("id"), "|", opt.get("text"), "|", p.get("teamName"))
PY
```

Resultado esperado para os jogadores deste projeto:

- `Henry Mosquera` → id `1407217` (RB Bragantino)
- `Andres Gomez` (primeiro candidato) → id `1353421` (Vasco da Gama)

A API pode retornar homônimos. Conferir `teamName`, `score` e, se necessário, usar `--id` explícito nos scripts. Escrever o nome sem acento também funciona; o texto retornado costuma vir com acento.

---

## Passo 2 — Abrir a página com Playwright

URL do jogador:

```text
https://www.fotmob.com/en-GB/players/{id}/{slug}
```

Exemplos:

- https://www.fotmob.com/en-GB/players/1407217/henry-mosquera
- https://www.fotmob.com/en-GB/players/1353421/andres-gomez

O site pode redirecionar para outro locale (`pt-BR`); isso não é problema. O importante é que a página carregue o `script#__NEXT_DATA__` no HTML renderizado.

### Opção A — script pronto (recomendado)

Dependências: Python 3.12 com `playwright` (já disponível neste ambiente). Se não houver:

```bash
pip install --no-input playwright
python3 -m playwright install chromium
```

Uso na raiz do projeto:

```bash
# por nome (busca o ID automaticamente)
python3 scripts/coletar_fotmob.py "Henry Mosquera"

# por ID (recomendado quando já se sabe o ID)
python3 scripts/coletar_fotmob.py --id 1407217

# definindo saída e nome para montar a URL
python3 scripts/coletar_fotmob.py --id 1353421 --name "Andrés Gómez" \
  --out dados/fotmob_gomez_raw.json

# abrir Chromium visível (útil para inspecionar/cookies)
python3 scripts/coletar_fotmob.py --headed --id 1407217
```

Saída padrão: `dados/fotmob_<slug>_raw.json` (ou caminho de `--out`). O script:

1. resolve o ID via API de busca (quando o argumento não é numérico);
2. abre a URL em Chromium (headless por padrão);
3. aguarda o `#__NEXT_DATA__` por até `--timeout` segundos (padrão 45 s);
4. grava `props.pageProps.data` formatado com `indent=2`.

### Opção B — manual via Playwright/DevTools

Abrir a URL no navegador e executar no contexto da página (console ou `page.evaluate`):

```js
() => {
  const script = document.querySelector('#__NEXT_DATA__')
    || [...document.querySelectorAll('script')]
         .find(s => (s.textContent || '').includes('"pageProps"'));
  const nd = JSON.parse(script.textContent);
  return nd.props.pageProps.data;
}
```

Se usar Playwright MCP/browser, avaliar a expressão acima e salvar o JSON retornado em `dados/`. Alternativa via Python (mesma lógica do script):

```python
from playwright.sync_api import sync_playwright
import json, time

url = "https://www.fotmob.com/en-GB/players/1407217/henry-mosquera"
with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(locale="en-GB")
    page.goto(url, wait_until="domcontentloaded")
    raw = page.evaluate("""() => {
        const el = document.querySelector('#__NEXT_DATA__');
        const nd = JSON.parse(el.textContent);
        return JSON.stringify(nd.props.pageProps.data);
    }""")
    data = json.loads(raw)
    open("dados/fotmob_henry-mosquera_raw.json", "w", encoding="utf-8").write(
        json.dumps(data, ensure_ascii=False, indent=2) + "\\n"
    )
    browser.close()
```

---

## Passo 3 — Onde está cada informação no JSON

O objeto salvo é `props.pageProps.data`. Campos observados em 17/12/2026:

| Informação | Caminho no JSON | Observações |
|---|---|---|
| ID, nome | `id`, `name` | `id` é numérico |
| Nascimento / idade | `birthDate.utcTime`; `playerInformation` (título `Age`) | Idade também calculável pela data de coleta |
| Altura / peso / camisa | `playerInformation` (títulos `Height`, `Shirt`); peso não existe | Altura em cm (`numberValue`) |
| Nacionalidade | `playerInformation` (`Country`, `countryCode`, `nationalTeamId`) | |
| Pé preferido | `playerInformation` (`Preferred foot`) | Ex.: `right` |
| Posição / posições | `positionDescription.primaryPosition`, `.positions[]`, `.nonPrimaryPositions[]` | Cada posição tem `position` (código) e `occurences` |
| Clube atual | `primaryTeam.teamId`, `.teamName`, `.onLoan` | |
| Contrato até | `contractEnd.utcTime`; `playerInformation` (`Contract end`) | |
| Valor de mercado atual/histórico | `playerInformation` (`Market value`); `marketValues.values[]` | Série histórica com data, valor, faixa e time |
| Liga principal | `mainLeague.leagueId`, `.leagueName`, `.season`, `.stats` | `stats` é uma lista de 8 itens básicos |
| Stats detalhados (per90/percentil) | `firstSeasonStats.statsSection.items[].items[]` | 5 grupos; cada item tem `title`, `localizedTitleId`, `statValue`, `per90`, `percentileRank`, `percentileRankPer90`, `statFormat` |
| Cartões de destaque | `firstSeasonStats.topStatCard.items[]` | Gols, assistências, rating, partidas, titular, minutos |
| Chutes (shotmap) | `firstSeasonStats.shotmap[]` | `x`, `y`, `expectedGoals`, `expectedGoalsOnTarget`, `situation`, `eventType`, `shotType`, `isOnTarget`, `isBlocked`, `box`, `matchId`, `matchDate`, times, placar |
| Calor (heatmap) | `firstSeasonStats.heatmap.coordinates[]` | Lista de `{x, y}` |
| Partidas recentes | `recentMatches[]` | Data, adversário, liga, mando, minutos, `lineupPositionId`, rating, gols, assistências, cartões |
| Primeira página de partidas | `initialMatchesPage.matches[]`, `.previous` | `previous` é URL de paginação |
| Filtros | `matchFilters.teams[]`, `.leagues[]` | Times/ligas disponíveis |
| Temporadas e torneios | `statSeasons[]` | `seasonName`, `tournaments[]` com `hasDeepStats` |
| Histórico de carreira | `careerHistory.careerItems.senior` e outras categorias | `.teamEntries[]` e `.seasonEntries[]` com stats por temporada/competição |
| Traços / comparação | `traits` | Percentis contra outros pontas/meias atacantes |
| Transferências | `transfers[]` | Clubes, data, taxa (`fee`), empréstimo |
| Cores/escudos e metadados | `shotmapTeamColors`, `meta`, `relatedLinksData`, `trophies`, `dataProvider` | `dataProvider` normalmente `opta` |

### Observações importantes sobre os campos

- **`mainLeague` x `firstSeasonStats`:** o primeiro costuma trazer só o resumo básico (`Goals`, `Assists`, `Started`, `Matches`, `Minutes played`, `Rating`, `Yellow cards`, `Red cards`). As métricas completas de desempenho ficam em `firstSeasonStats.statsSection`. A base estruturada deste projeto reúne ambos.
- **Goleiros:** podem usar `keeperShotmap` em vez de `shotmap` (ou ambos nulos). O processamento precisa de fallback.
- **Competição/seleção:** `mainLeague` reflete a liga principal selecionada pelo FotMob; um jogador pode ter `mainLeague` nula ou de outra competição. `statSeasons`, `matchFilters` e `careerHistory` mostram os demais torneios e seleções.
- **`recentMatches`:** quantidade variável (neste projeto: 45 para Mosquera e 69 para Gómez), não é um número fixo. A posição vem como `lineupPositionId` numérico; o rótulo pode não existir para todos os códigos.
- **`statSeasons`:** lista de temporadas/torneios; não traz os valores de estatísticas por si só (os agregados estão em `careerHistory.careerItems.*.seasonEntries` e `firstSeasonStats`).
- **`shotmap`:** contém todos os chutes da temporada/liga principal (47 e 98 neste caso). `eventType` indica `Goal`, `Miss`, `AttemptSaved`, `Post` etc. A soma de `expectedGoals` pode diferir levemente do `xG` arredondado de `statsSection`.
- **`isOnTarget`:** marca também chutes bloqueados; o total oficial de `Shots on target` corresponde a contar `expectedGoalsOnTarget > 0`. Documentar essa diferença se for agregar o shotmap.
- **Peso:** não há campo de peso no payload para os jogadores testados.
- **Rating:** pode haver pequena diferença entre `mainLeague.stats`, `topStatCard` e `careerHistory` (ex.: 7.13 x 7.12 x 7.10). Escolher uma referência e registrar.

---

## Passo 4 — Processar para a base estruturada e comparação

Depois de ter os dois JSONs brutos:

```bash
python3 scripts/processar_fotmob.py
```

O script lê:

- `dados/fotmob_mosquera_raw.json`
- `dados/fotmob_gomez_raw.json`

e gera:

- `dados/fotmob_mosquera.json`
- `dados/fotmob_gomez.json`
- `dados/comparacao_completa.json`

Para adicionar outro jogador à comparação, ajustar o dicionário `PLAYERS` em `scripts/processar_fotmob.py` (id, nome, caminho bruto, saída e URL) e, se quiser, incluir os novos campos no bloco de verificação.

---

## Passo 5 — Verificação mínima recomendada

```bash
python3 - <<'PY'
import json
for f in [
    "dados/fotmob_mosquera_raw.json",
    "dados/fotmob_gomez_raw.json",
    "dados/fotmob_mosquera.json",
    "dados/fotmob_gomez.json",
    "dados/comparacao_completa.json",
]:
    d = json.load(open(f, encoding="utf-8"))
    print(f, "OK", len(d) if isinstance(d, (dict, list)) else type(d))
PY
```

Conferir também:

- `firstSeasonStats.statsSection.items` tem 5 grupos (Shooting, Passing, Possession, Defending, Discipline) e 42 métricas;
- `len(firstSeasonStats.shotmap)` = total de finalizações (47 e 98);
- `len(firstSeasonStats.heatmap.coordinates)` = 1035 e 1714;
- `len(recentMatches)` = 45 e 69;
- `mainLeague.stats` contém gols, assistências, minutos e rating que batem com a base conhecida.

---

## Alertas de robustez

- **Bloqueio HTTP:** não usar `curl`/`urllib` direto na página do jogador (403). A API de sugestão (`apigw.fotmob.com/searchapi/suggest`) é exceção e funciona para busca de ID.
- **Mudança de locale/URL:** o redirecionamento para `pt-BR` é normal; o seletor `#__NEXT_DATA__` continua igual.
- **Estrutura do payload:** campos podem ser `null`, listas podem variar de tamanho e o FotMob pode mudar nomes/estrutura ao longo do tempo. Sempre validar a existência de `props.pageProps.data` e usar fallback para o script que contém `"pageProps"`.
- **IDs e homônimos:** a busca por nome pode retornar mais de um jogador; confirmar `teamName` e preferir `--id`.
- **Slug:** o slug não precisa ser perfeito; a URL do FotMob redireciona para o slug canônico. O ID é a parte estável.
- **Volume:** o JSON bruto pode passar de 200–400 KB por jogador; salvar completo e não truncar.
- **Rate limit/uso ético:** coletar um jogador por vez, sem loops agressivos ou paralelismo; respeitar termos do site e não contornar bloqueios.
- **Dependências:** o script usa apenas `playwright` já instalado no Python local. Não instalar pacotes globalmente nem commitar credenciais/cookies.
- **Compatibilidade do script:** se o Chromium não abrir, rodar `python3 -m playwright install chromium` (instalação local do navegador) e verificar bibliotecas do sistema; em ambiente sem interface, usar headless (padrão).
