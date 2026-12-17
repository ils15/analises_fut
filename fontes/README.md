# Catálogo de fontes — futebol / análise de jogadores

Atualizado em: **17/12/2026**  
Projeto: `analises_fut` — comparações sob demanda entre jogadores (Brasileirão Série A 2026 e outras competições disponíveis no FotMob).

Este diretório documenta quais fontes foram avaliadas, o que funcionou, o que está bloqueado e como repetir a coleta para outros jogadores. A base bruta e as versões estruturadas ficam em `dados/`.

---

## 1. FotMob (funciona via navegador real)

**Status:** operacional.

- **Site:** https://www.fotmob.com/
- **Dados:** provedor `opta` (`dataProvider: "opta"` no JSON da página).
- **Página do jogador (exemplos):**
  - Henry Mosquera (id `1407217`): https://www.fotmob.com/en-GB/players/1407217/henry-mosquera
  - Andrés Gómez (id `1353421`): https://www.fotmob.com/en-GB/players/1353421/andres-gomez
- **URL genérica:** `https://www.fotmob.com/en-GB/players/{id}/{slug}` (o site redireciona para o locale/slug; também funciona abrindo pela busca).
- **Busca de ID (API de sugestão):**
  ```text
  https://apigw.fotmob.com/searchapi/suggest?term=NOME&lang=en
  ```
  Retorna `squadMemberSuggest[].options[].payload.id` e `teamName`. Exemplo: `term=Henry%20Mosquera` → id `1407217`; `term=Andres%20Gomez` → primeiro candidato id `1353421` (Vasco da Gama), além de homônimos.
- **Como obter os dados:** abrir a página em **navegador real** (Playwright/Chromium) e ler o script `script#__NEXT_DATA__` → `JSON.parse(textContent).props.pageProps.data`. O `pageProps.data` é o objeto completo do jogador.
- **Fetch direto via HTTP:** retorna **403**. A coleta precisa de navegador real ou de um cliente que reproduza os desafios do site; não usar `curl`/`requests` simples na página do jogador.
- **Robustez:** a página pode redirecionar para outro locale (`pt-BR`, por exemplo), mas o `#__NEXT_DATA__` continua com `props.pageProps.data`. O script de coleta procura `#__NEXT_DATA__` e, como fallback, qualquer `script` que contenha `"pageProps"`.
- **Campos principais disponíveis no objeto do jogador:**
  - `id`, `name`, `birthDate`, `contractEnd`, `primaryTeam`, `positionDescription`, `playerInformation`, `status`, `isCaptain`, `gender`;
  - `mainLeague` (`leagueId`, `leagueName`, `season`, `stats` básicos);
  - `statSeasons` (temporadas e torneios com `hasDeepStats`);
  - `firstSeasonStats`:
    - `shotmap`: chutes com `x`, `y`, `expectedGoals`, `expectedGoalsOnTarget`, `situation`, `eventType`, `shotType`, `period`, `isOnTarget`, `isBlocked`, `matchId`, `matchDate`, adversários/placar;
    - `heatmap.coordinates`: pontos `{x, y}`;
    - `statsSection`: grupos de estatísticas (Shooting, Passing, Possession, Defending, Discipline) com total, `per90`, `percentileRank` e `percentileRankPer90`;
    - `topStatCard`: cartões de destaque (gols, assistências, nota, partidas, titular, minutos);
  - `recentMatches`: partidas recentes (data, adversário, competição, mando, minutos, posição, nota, gols, assistências, cartões etc.);
  - `initialMatchesPage`: primeiras partidas + URL da paginação (`previous`);
  - `matchFilters`: times, ligas e torneios disponíveis;
  - `careerHistory`: clubes e temporadas (inclui base/seleções quando houver);
  - `traits`: comparação percentil com outros pontas/meias atacantes;
  - `marketValues.values`: histórico de valor de mercado;
  - `transfers`: transferências;
  - `dataProvider`, `trophies`, `relatedLinksData`, `meta` (JSON-LD), `matchesUrl`.

**Arquivos gerados a partir do FotMob (17/12/2026):**
- `dados/fotmob_mosquera_raw.json` — JSON bruto completo (Henry Mosquera).
- `dados/fotmob_gomez_raw.json` — JSON bruto completo (Andrés Gómez).
- `dados/fotmob_mosquera.json` — versão estruturada limpa (bio, mainLeague, shotmap/heatmap, recentMatches etc.).
- `dados/fotmob_gomez.json` — idem para Gómez.
- `dados/comparacao_completa.json` — base unificada de comparação (totais, per90, derivados, percentis, contagens, verificações e divergências).

**Scripts:**
- `scripts/coletar_fotmob.py` — coleta por nome ou ID via Playwright; ver `fontes/fotmob_como_coletar.md`.
- `scripts/processar_fotmob.py` — regenera as versões estruturadas e a comparação a partir dos JSONs brutos.

---

## 2. DataFut / @DataFutebol via SuperVasco (funciona, mas é publicado em artigo/imagem)

**Status:** utilizado como fonte secundária de rankings, taxa de drible e mapa de dribles; não é uma API pública.

**Artigos usados neste projeto (SuperVasco):**
1. **16/12/2026 — “Comparação entre Henry Mosquera e Andrés Gómez”**  
   https://www.supervasco.com/noticias/comparacao-entre-henry-mosquera-e-andres-gomez-461946.html  
   Conteúdo: comparação DataFut/WhoScored-Opta de conduções progressivas, dribles, criação de chances e finalizações; mapa de dribles (azul = certos, vermelho = errados); taxa de acerto no drible 59,5% (Mosquera) x 35,7% (Gómez); rankings por 90 min (conduções progressivas 2º x 6º; terço final 3º x 10º; área 1º x 2º; dribles tentados 1º x 2º; dribles certos 1º x 5º; finalizações 26º x 4º; chances criadas 11º x 45º).
2. **30/09/2026 — “Andrés Gómez é o 4º em dribles certos no Brasileiro 2026”**  
   https://www.supervasco.com/noticias/andres-gomez-e-o-4o-em-dribles-certos-no-brasileiro-2026-456810.html  
   Conteúdo: Gómez com 47 dribles certos (4º no Brasileirão); cita publicação do DataFut no X/Twitter: https://x.com/DataFutebol/status/2105336872301982185

**Mapa de dribles:** a imagem original foi publicada no artigo de 16/12/2026. A extração local dos pontos está em `dribbles.json` (138 pontos de Mosquera e 160 de Gómez; coordenadas aproximadas obtidas por visão computacional, não são dados vetoriais primários do DataFut). O mapa contém marcadores, sem trajetórias.

**Divergências entre provedores (DataFut/WhoScored-Opta x FotMob):**

| Métrica | DataFut / WhoScored-Opta | FotMob (base usada em `comparacao_completa.json`) |
|---|---|---|
| Dribles certos (Mosquera x Gómez) | 82 x 47 | 95 x 66 |
| Acerto no drible | 59,5% x 35,7% | 66,4% x 40,5% |
| Assistências | 5 x 5 | 5 x 4 |
| Minutos de Mosquera | 1.595 | 1.586 |
| Minutos de Gómez | 1.586 | 2.593 |

A direção das conclusões principais se mantém entre as fontes, mas a magnitude muda. O projeto usa **FotMob** para totais, minutos, per90 e percentis; **DataFut** entra como ranking/checagem qualitativa e mapa de dribles. Sempre registrar a fonte e a data ao comparar números de provedores diferentes.

---

## 3. FBref (bloqueado na coleta)

**Status:** bloqueado por desafio **Cloudflare** durante tentativa de acesso via navegador/HTTP no ambiente de coleta (17/12/2026). Não foi usado como base. Para uma coleta futura, seria necessário acesso interativo autorizado ou outra fonte; não contornar o bloqueio automaticamente.

---

## 4. Sofascore (bloqueado na coleta)

**Status:** bloqueado por **captcha** durante a coleta (17/12/2026). Não foi usado como base. Também não tentar burlar captcha; usar outra fonte ou acesso autorizado.

---

## 5. Notas de qualidade e divergências internas do FotMob

- **Rating:** `mainLeague.stats` traz 7.13 para ambos; `topStatCard` traz 7.12; `careerHistory` pode trazer 7.10/7.05 conforme temporada/competição. Escolher e documentar uma única referência (a base unificada usa `mainLeague.stats` = 7.13).
- **Shotmap x statsSection:** a soma de `expectedGoals` do shotmap pode diferir levemente do `xG` de `statsSection` (Mosquera 3.792 x 3.80; Gómez 5.832 x 5.74). O mesmo vale para `xGOT` (Mosquera 3.832 x 3.85; Gómez 7.006 x 7.30).
- **Shots on target:** no shotmap, `isOnTarget=true` inclui finalizações bloqueadas (`isBlocked=true`): 33/57 contra 15/29 do stat oficial. O total oficial de `Shots on target` coincide com a contagem de `expectedGoalsOnTarget > 0` no shotmap (15/29).
- **Peso:** não há campo de peso no JSON do FotMob para esses jogadores; `weightKg` fica `null`.
- **Posição em `recentMatches`:** o JSON traz `lineupPositionId` numérico; alguns códigos não têm rótulo explícito no objeto. O campo `positionLabel` é preenchido quando o código aparece em `positionDescription` e fica `null` nos demais, preservando o ID.
- **Escopo de `mainLeague`:** `mainLeague.stats` tem apenas 8 itens básicos; as 42 métricas detalhadas com per90/percentis ficam em `firstSeasonStats.statsSection`. `comparacao_completa.json` reúne as duas fontes internas do payload.

---

## 6. Uso ético, termos e atribuição

- **Atribuição:** cite sempre a fonte e a data. Exemplos: “FotMob/Opta (Série A 2026, coletado em 17/12/2026)”; “DataFut / @DataFutebol via WhoScored-Opta, publicado pelo SuperVasco em 16/12/2026”.
- **Uso pessoal/análise:** os dados são usados para análise comparativa e estudo; não redistribuir bases completas de terceiros como se fossem próprias nem remover créditos/marcas.
- **Sem scraping abusivo:** uma requisição por jogador, com pausas razoáveis, sem paralelismo agressivo, sem contornar bloqueios (Cloudflare, captcha, 403) e sem burlar termos de uso ou robots. Não fazer coleta em massa automatizada.
- **Termos do site:** respeitar os termos de uso e políticas do FotMob, SuperVasco, DataFut, WhoScored e demais provedores. Em caso de dúvida sobre republicação, usar apenas fatos/estatísticas pontuais com atribuição e link para a fonte original.
- **Dados sensíveis/credenciais:** nenhum script desta base usa credenciais ou cookies de conta. Não armazenar tokens, senhas ou dados pessoais além do necessário para a análise esportiva.
- **Volatilidade:** estatísticas mudam durante a temporada e provedores atualizam valores. Guardar data de coleta e arquivo bruto; ao comparar, verificar se todos os jogadores foram coletados na mesma data/competição.

---

## 7. Resumo rápido de decisão

| Fonte | Situação | Uso recomendado |
|---|---|---|
| FotMob | Funciona via navegador real (`#__NEXT_DATA__`) | Base principal: bio, contrato, valor de mercado, stats + per90 + percentis, shotmap, heatmap, partidas, carreira, transferências |
| DataFut / SuperVasco | Funciona via artigo público (imagem/texto) | Rankings, taxa de drible, mapa de dribles, checagem de divergência |
| FBref | Bloqueado (Cloudflare) | Não usado nesta coleta |
| Sofascore | Bloqueado (captcha) | Não usado nesta coleta |
