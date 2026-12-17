#!/usr/bin/env python3
"""Gera bases estruturadas e a comparação unificada a partir dos JSONs brutos do FotMob.

Uso (na raiz do projeto):
    python3 scripts/processar_fotmob.py

Entradas:
    dados/fotmob_mosquera_raw.json
    dados/fotmob_gomez_raw.json
Saídas:
    dados/fotmob_mosquera.json
    dados/fotmob_gomez.json
    dados/comparacao_completa.json
"""
from __future__ import annotations

import json
import re
from collections import Counter
from datetime import date
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parent.parent
DADOS = ROOT / "dados"
DATA_COLETA = "2026-12-17"

PLAYERS = {
    "mosquera": {
        "id": 1407217,
        "nome": "Henry Mosquera",
        "raw": DADOS / "fotmob_mosquera_raw.json",
        "out": DADOS / "fotmob_mosquera.json",
        "url": "https://www.fotmob.com/en-GB/players/1407217/henry-mosquera",
    },
    "gomez": {
        "id": 1353421,
        "nome": "Andrés Gómez",
        "raw": DADOS / "fotmob_gomez_raw.json",
        "out": DADOS / "fotmob_gomez.json",
        "url": "https://www.fotmob.com/en-GB/players/1353421/andres-gomez",
    },
}

# Posições conhecidas a partir de positionDescription quando presentes.
# Códigos sem rótulo no JSON ficam com label null e o id numérico preservado.
POSITION_LABELS = {
    78: "Left Midfielder",
    82: "Right Winger",
    84: "Attacking Midfielder",
    87: "Left Winger",
    104: "Striker",
}


def parse_value(raw):
    if isinstance(raw, (int, float)) and not isinstance(raw, bool):
        return raw
    if raw is None:
        return None
    s = str(raw).strip()
    try:
        if re.fullmatch(r"-?\d+", s):
            return int(s)
        return float(s)
    except ValueError:
        return raw


def fmt_date(utc: str | None) -> str | None:
    if not utc:
        return None
    return utc[:10]


def age_at(birth: str | None, ref: str = DATA_COLETA) -> int | None:
    if not birth:
        return None
    b = date.fromisoformat(birth)
    r = date.fromisoformat(ref)
    return r.year - b.year - ((r.month, r.day) < (b.month, b.day))


def round_or_none(v, nd=6):
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return round(float(v), nd)
    return v


def player_info_to_dict(player_info: list) -> dict:
    out = {}
    for item in player_info or []:
        title = item.get("title")
        value = item.get("value") or {}
        out[title] = {
            "raw": value,
            "number": value.get("numberValue"),
            "key": value.get("key"),
            "fallback": value.get("fallback"),
            "dateValue": value.get("dateValue"),
            "countryCode": item.get("countryCode"),
            "nationalTeamId": item.get("nationalTeamId"),
        }
    return out


def normalize_stat_item(item: dict) -> dict:
    raw = item.get("statValue")
    out = {
        "title": item.get("title"),
        "key": item.get("localizedTitleId"),
        "value": parse_value(raw),
        "valueRaw": raw,
        "statFormat": item.get("statFormat"),
        "per90": round_or_none(item.get("per90")),
        "percentileRank": round_or_none(item.get("percentileRank"), 4),
        "percentileRankPer90": round_or_none(item.get("percentileRankPer90"), 4),
    }
    return out


def normalize_sections(stats_section: dict) -> list[dict]:
    groups = []
    for g in stats_section.get("items", []):
        items = [normalize_stat_item(it) for it in g.get("items", [])]
        groups.append(
            {
                "key": g.get("localizedTitleId") or g.get("id"),
                "title": g.get("title"),
                "localizedTitleId": g.get("localizedTitleId"),
                "type": g.get("type"),
                "items": items,
            }
        )
    return groups


def normalize_top_card(top: dict) -> dict:
    return {
        "id": top.get("id"),
        "display": top.get("display"),
        "type": top.get("type"),
        "items": [normalize_stat_item(it) for it in top.get("items", [])],
    }


def flatten_sections(groups: list[dict]) -> tuple[dict, dict]:
    totals, per90, percentiles, percentiles90 = {}, {}, {}, {}
    for g in groups:
        for it in g["items"]:
            key = it["key"]
            if key is None:
                continue
            totals[key] = it["value"]
            if it.get("per90") is not None:
                per90[key] = it["per90"]
            if it.get("percentileRank") is not None:
                percentiles[key] = it["percentileRank"]
            if it.get("percentileRankPer90") is not None:
                percentiles90[key] = it["percentileRankPer90"]
    return totals, per90, percentiles, percentiles90


def normalize_matches(matches: list[dict]) -> list[dict]:
    out = []
    for m in matches or []:
        pos_id = m.get("lineupPositionId")
        rating = None
        rating_raw = None
        if isinstance(m.get("ratingProps"), dict):
            rating_raw = m["ratingProps"].get("rating")
            rating = parse_value(rating_raw)
        out.append(
            {
                "matchId": m.get("id"),
                "date": (m.get("matchDate") or {}).get("utcTime"),
                "team": m.get("teamName"),
                "opponent": m.get("opponentTeamName"),
                "opponentTeamId": m.get("opponentTeamId"),
                "league": m.get("leagueName"),
                "leagueId": m.get("leagueId"),
                "stage": m.get("stage"),
                "isHome": m.get("isHomeTeam"),
                "homeScore": m.get("homeScore"),
                "awayScore": m.get("awayScore"),
                "minutes": m.get("minutesPlayed"),
                "positionId": pos_id,
                "positionLabel": POSITION_LABELS.get(pos_id) if pos_id is not None else None,
                "rating": rating,
                "ratingRaw": rating_raw,
                "goals": m.get("goals"),
                "assists": m.get("assists"),
                "yellowCards": m.get("yellowCards"),
                "redCards": m.get("redCards"),
                "playerOfTheMatch": m.get("playerOfTheMatch"),
                "onBench": m.get("onBench"),
                "playedInMatch": m.get("playedInMatch"),
                "subbedIn": m.get("subbedIn"),
                "matchPageUrl": m.get("matchPageUrl"),
            }
        )
    return out


def summarize_shotmap(shots: list[dict]) -> dict:
    def vals(k):
        return [s.get(k) for s in shots if isinstance(s.get(k), (int, float))]

    xg = vals("expectedGoals")
    xgot = vals("expectedGoalsOnTarget")
    goals = sum(1 for s in shots if s.get("eventType") == "Goal")
    on_target_xgot = sum(1 for v in xgot if v > 0)
    on_target_flag = sum(1 for s in shots if s.get("isOnTarget"))
    blocked = sum(1 for s in shots if s.get("isBlocked"))
    return {
        "totalShots": len(shots),
        "goals": goals,
        "uniqueMatches": len({s.get("matchId") for s in shots if s.get("matchId") is not None}),
        "xGSum": round(sum(xg), 6) if xg else None,
        "xGOTSum": round(sum(xgot), 6) if xgot else None,
        "xGPerShot": round(sum(xg) / len(xg), 6) if xg else None,
        "xGOTPerShot": round(sum(xgot) / len(xgot), 6) if xgot else None,
        "conversionPct": round(100 * goals / len(shots), 4) if shots else None,
        "onTargetByXGOT": on_target_xgot,
        "onTargetPctByXGOT": round(100 * on_target_xgot / len(shots), 4) if shots else None,
        "onTargetFlagCount": on_target_flag,
        "blockedFlagCount": blocked,
        "eventType": dict(Counter(s.get("eventType") for s in shots)),
        "situation": dict(Counter(s.get("situation") for s in shots)),
        "shotType": dict(Counter(s.get("shotType") for s in shots)),
        "box": dict(Counter(s.get("box") for s in shots)),
        "period": dict(Counter(s.get("period") for s in shots)),
        "dateMin": min((s.get("matchDate") for s in shots if s.get("matchDate")), default=None),
        "dateMax": max((s.get("matchDate") for s in shots if s.get("matchDate")), default=None),
        "xRange": [round(min(vals("x")), 4), round(max(vals("x")), 4)] if vals("x") else None,
        "yRange": [round(min(vals("y")), 4), round(max(vals("y")), 4)] if vals("y") else None,
    }


def summarize_heatmap(coords: list[dict]) -> dict:
    xs = [c["x"] for c in coords if isinstance(c.get("x"), (int, float))]
    ys = [c["y"] for c in coords if isinstance(c.get("y"), (int, float))]
    return {
        "points": len(coords),
        "xRange": [round(min(xs), 4), round(max(xs), 4)] if xs else None,
        "yRange": [round(min(ys), 4), round(max(ys), 4)] if ys else None,
        "xMean": round(mean(xs), 4) if xs else None,
        "yMean": round(mean(ys), 4) if ys else None,
    }


def build_structured(key: str, cfg: dict) -> dict:
    raw = json.loads(cfg["raw"].read_text(encoding="utf-8"))
    info = player_info_to_dict(raw.get("playerInformation") or [])

    birth = fmt_date((raw.get("birthDate") or {}).get("utcTime"))
    contract = fmt_date((raw.get("contractEnd") or {}).get("utcTime")) or (
        info.get("Contract end", {}).get("dateValue")
    )
    height = (info.get("Height") or {}).get("number")
    shirt = (info.get("Shirt") or {}).get("number")
    age = (info.get("Age") or {}).get("number") or age_at(birth)
    foot = (info.get("Preferred foot") or {}).get("key")
    country = (info.get("Country") or {}).get("fallback")
    country_code = (info.get("Country") or {}).get("countryCode")
    national_team_id = (info.get("Country") or {}).get("nationalTeamId")
    mv_info = info.get("Market value") or {}
    mv_raw = mv_info.get("raw") or {}

    mv_values = []
    for v in (raw.get("marketValues") or {}).get("values", []):
        mv_values.append(
            {
                "date": fmt_date(v.get("date")),
                "value": v.get("value"),
                "currency": v.get("currency"),
                "lowerBound": v.get("lowerBound"),
                "upperBound": v.get("upperBound"),
                "source": v.get("source"),
                "teamId": v.get("teamId"),
                "teamName": v.get("teamName"),
                "isPeriodStart": v.get("isPeriodStart", False),
            }
        )
    mv_current = mv_values[-1] if mv_values else None
    mv_summary = {
        "current": mv_current["value"] if mv_current else mv_raw.get("numberValue"),
        "currency": mv_current["currency"] if mv_current else "EUR",
        "currentFormatted": mv_raw.get("fallback"),
        "currentDate": mv_current["date"] if mv_current else None,
        "first": mv_values[0] if mv_values else None,
        "min": min((v["value"] for v in mv_values if v["value"] is not None), default=None),
        "max": max((v["value"] for v in mv_values if v["value"] is not None), default=None),
        "history": mv_values,
    }

    pos_raw = raw.get("positionDescription") or {}
    positions = []
    for p in pos_raw.get("positions", []):
        positions.append(
            {
                "label": (p.get("strPos") or {}).get("label"),
                "key": (p.get("strPos") or {}).get("key"),
                "shortLabel": (p.get("strPosShort") or {}).get("label"),
                "occurrences": p.get("occurences"),
                "positionId": p.get("position"),
                "isMainPosition": p.get("isMainPosition"),
                "pitchPositionData": p.get("pitchPositionData"),
            }
        )
    primary_position = pos_raw.get("primaryPosition") or {}
    non_primary = [
        {"label": p.get("label"), "key": p.get("key")}
        for p in (pos_raw.get("nonPrimaryPositions") or [])
    ]
    team = raw.get("primaryTeam") or {}

    ml = raw.get("mainLeague") or {}
    fs = raw.get("firstSeasonStats") or {}
    groups = normalize_sections(fs.get("statsSection") or {})
    top_card = normalize_top_card(fs.get("topStatCard") or {})
    totals, per90, percentiles, percentiles90 = flatten_sections(groups)
    basic_stats = [
        {
            "title": s.get("title"),
            "key": s.get("localizedTitleId"),
            "value": s.get("value"),
        }
        for s in ml.get("stats", [])
    ]
    by_key = {}
    for s in basic_stats:
        if s["key"]:
            by_key[s["key"]] = s["value"]
    for it in top_card["items"]:
        if it["key"]:
            by_key.setdefault(it["key"], it["value"])
    for g in groups:
        for it in g["items"]:
            if it["key"]:
                by_key[it["key"]] = it["value"]

    shotmap = fs.get("shotmap") or []
    shots_full = []
    for s in shotmap:
        # Mantém todos os campos de origem e adiciona 'result' alias de eventType.
        item = dict(s)
        item["result"] = s.get("eventType")
        shots_full.append(item)
    shot_summary = summarize_shotmap(shotmap)

    heat_coords = (fs.get("heatmap") or {}).get("coordinates") or []
    heat_summary = summarize_heatmap(heat_coords)

    recent = normalize_matches(raw.get("recentMatches") or [])
    initial = raw.get("initialMatchesPage") or {}
    initial_matches = normalize_matches(initial.get("matches") or [])

    stat_seasons = []
    for ss in raw.get("statSeasons") or []:
        stat_seasons.append(
            {
                "seasonName": ss.get("seasonName"),
                "tournaments": [
                    {
                        "name": t.get("name"),
                        "tournamentId": t.get("tournamentId"),
                        "entryId": t.get("entryId"),
                        "hasDeepStats": t.get("hasDeepStats"),
                    }
                    for t in ss.get("tournaments", [])
                ],
            }
        )

    return {
        "meta": {
            "source": "FotMob",
            "sourceUrl": cfg["url"],
            "collectedAt": DATA_COLETA,
            "dataProvider": raw.get("dataProvider"),
            "rawFile": str(cfg["raw"].relative_to(ROOT)),
            "structuredFile": str(cfg["out"].relative_to(ROOT)),
            "notes": [
                "Dados extraídos de #__NEXT_DATA__ (props.pageProps.data) em navegador real.",
                "mainLeague contém os 8 stats básicos; firstSeasonStats.statsSection contém 42 métricas detalhadas com per90 e percentis.",
                "Peso (weight) não está presente no JSON do FotMob para estes jogadores.",
                "Nota de rating difere entre mainLeague.stats (7.13), topStatCard (7.12) e careerHistory (7.10/7.05).",
                "No shotmap, isOnTarget marca também finalizações bloqueadas; o total oficial de 'Shots on target' equivale a expectedGoalsOnTarget > 0.",
            ],
        },
        "bio": {
            "id": raw.get("id"),
            "name": raw.get("name"),
            "birthDate": birth,
            "age": age,
            "heightCm": height,
            "weightKg": None,
            "shirtNumber": shirt,
            "nationality": country,
            "countryCode": country_code,
            "nationalTeamId": national_team_id,
            "preferredFoot": foot,
            "positions": {
                "primary": {
                    "label": primary_position.get("label"),
                    "key": primary_position.get("key"),
                },
                "all": positions,
                "nonPrimary": non_primary,
            },
            "club": {
                "teamId": team.get("teamId"),
                "teamName": team.get("teamName"),
                "onLoan": team.get("onLoan"),
            },
            "contractEnd": contract,
            "marketValue": mv_summary,
            "gender": raw.get("gender"),
            "isCaptain": raw.get("isCaptain"),
            "isCoach": raw.get("isCoach"),
            "status": raw.get("status"),
            "injuryInformation": raw.get("injuryInformation"),
            "internationalDuty": raw.get("internationalDuty"),
            "playerInformationRaw": raw.get("playerInformation"),
        },
        "mainLeague": {
            "leagueId": ml.get("leagueId"),
            "leagueName": ml.get("leagueName"),
            "season": ml.get("season"),
            "stats": basic_stats,
            "statsByKey": by_key,
            "topStatCard": top_card,
            "statsSections": groups,
            "allStatsFlat": [
                {
                    "key": it["key"],
                    "title": it["title"],
                    "group": g["title"],
                    "groupKey": g["key"],
                    "value": it["value"],
                    "valueRaw": it["valueRaw"],
                    "per90": it["per90"],
                    "percentileRank": it["percentileRank"],
                    "percentileRankPer90": it["percentileRankPer90"],
                    "statFormat": it["statFormat"],
                }
                for g in groups
                for it in g["items"]
            ],
        },
        "statSeasons": stat_seasons,
        "traits": raw.get("traits"),
        "careerHistory": raw.get("careerHistory"),
        "transfers": raw.get("transfers"),
        "firstSeasonStats": {
            "sectionOrder": fs.get("sectionOrder"),
            "shotmap": shots_full,
            "shotmapSummary": shot_summary,
            "heatmap": {
                "coordinates": heat_coords,
                "summary": heat_summary,
            },
            "statsSection": {
                "id": (fs.get("statsSection") or {}).get("id"),
                "title": (fs.get("statsSection") or {}).get("title"),
                "localizedTitleId": (fs.get("statsSection") or {}).get("localizedTitleId"),
                "type": (fs.get("statsSection") or {}).get("type"),
                "groups": groups,
            },
            "topStatCard": top_card,
            "keeperShotmap": fs.get("keeperShotmap"),
            "shotmapTeamColors": fs.get("shotmapTeamColors"),
        },
        "recentMatches": recent,
        "initialMatchesPage": {
            "previous": initial.get("previous"),
            "matches": initial_matches,
        },
        "extras": {
            "matchFilters": raw.get("matchFilters"),
            "trophies": raw.get("trophies"),
            "relatedLinksData": raw.get("relatedLinksData"),
            "matchesUrl": raw.get("matchesUrl"),
            "dataProvider": raw.get("dataProvider"),
            "ssr": raw.get("ssr"),
            "meta": raw.get("meta"),
        },
        "_comparison_source": {
            "totals": totals,
            "per90": per90,
            "percentiles": percentiles,
            "percentiles90": percentiles90,
            "basicStats": by_key,
            "shotSummary": shot_summary,
            "heatSummary": heat_summary,
            "counts": {
                "shots": len(shotmap),
                "heatmapPoints": len(heat_coords),
                "recentMatches": len(recent),
                "initialMatchesPage": len(initial_matches),
                "statSeasons": len(stat_seasons),
                "statsGroups": len(groups),
                "statsItems": sum(len(g["items"]) for g in groups),
                "careerSeniorSeasons": len(
                    ((raw.get("careerHistory") or {}).get("careerItems") or {})
                    .get("senior", {})
                    .get("seasonEntries", [])
                ),
                "careerSeniorTeams": len(
                    ((raw.get("careerHistory") or {}).get("careerItems") or {})
                    .get("senior", {})
                    .get("teamEntries", [])
                ),
                "marketValuePoints": len(mv_values),
                "transfers": len(raw.get("transfers") or []),
            },
        },
    }


def build_comparison(structured: dict, key: str) -> dict:
    src = structured["_comparison_source"]
    totals = dict(src["totals"])
    per90 = dict(src["per90"])
    basic = src["basicStats"]
    minutes = basic.get("minutes_played") or totals.get("minutes_played")
    # Estatísticas básicas que não aparecem no statsSection/topStatCard de forma completa.
    for k in ("matches_uppercase", "player_started_matches", "minutes_played", "rating"):
        if k in basic:
            totals.setdefault(k, basic[k])
    # Completa per90 para básicas.
    if minutes:
        for k in ("matches_uppercase", "player_started_matches"):
            if k in totals:
                per90.setdefault(k, round(totals[k] * 90 / minutes, 6))
    if "minutes_played" in totals:
        per90.setdefault("minutes_played", 90.0)
    if "rating" in totals:
        per90.setdefault("rating", totals["rating"])

    def v(k):
        return totals.get(k)

    def p(k):
        return per90.get(k)

    goals = v("goals")
    assists = v("assists")
    shots = v("shots")
    xg = v("expected_goals")
    xa = v("expected_assists")
    xgot = v("expected_goals_on_target")
    sot = v("ShotsOnTarget")

    derived = {
        "g+a_total": {"value": (goals or 0) + (assists or 0), "unidade": "total"},
        "g+a_per90": {
            "value": round(((goals or 0) + (assists or 0)) * 90 / minutes, 6) if minutes else None,
            "unidade": "por 90 min",
        },
        "xg+xa_total": {"value": round((xg or 0) + (xa or 0), 6), "unidade": "xG+xA"},
        "xg+xa_per90": {
            "value": round(((xg or 0) + (xa or 0)) * 90 / minutes, 6) if minutes else None,
            "unidade": "xG+xA por 90 min",
        },
        "xg_minus_goals": {"value": round((xg or 0) - (goals or 0), 6), "unidade": "xG - gols"},
        "xa_minus_assists": {"value": round((xa or 0) - (assists or 0), 6), "unidade": "xA - assistências"},
        "xgot_minus_xg": {"value": round((xgot or 0) - (xg or 0), 6), "unidade": "xGOT - xG"},
        "conversion_pct": {
            "value": round(100 * (goals or 0) / shots, 6) if shots else None,
            "unidade": "% (gols / finalizações)",
        },
        "xg_per_shot": {"value": round((xg or 0) / shots, 6) if shots else None, "unidade": "xG por finalização"},
        "xgot_per_shot": {
            "value": round((xgot or 0) / shots, 6) if shots else None,
            "unidade": "xGOT por finalização",
        },
        "on_target_pct": {
            "value": round(100 * (sot or 0) / shots, 6) if shots else None,
            "unidade": "% (finalizações no alvo / finalizações)",
        },
        "goals_per_shot_on_target": {
            "value": round((goals or 0) / sot, 6) if sot else None,
            "unidade": "gols por finalização no alvo",
        },
        "non_penalty_xg_minus_goals": {
            "value": round((v("non_penalty_xg") or 0) - (goals or 0), 6),
            "unidade": "xG excl. pênalti - gols",
        },
        "minutes_per_goal_involvement": {
            "value": round(minutes / ((goals or 0) + (assists or 0)), 4)
            if minutes and ((goals or 0) + (assists or 0)) > 0
            else None,
            "unidade": "minutos por participação em gol",
        },
    }

    return {
        "id": structured["bio"]["id"],
        "nome": structured["bio"]["name"],
        "clube": structured["bio"]["club"]["teamName"],
        "nacionalidade": structured["bio"]["nationality"],
        "idade": structured["bio"]["age"],
        "nascimento": structured["bio"]["birthDate"],
        "alturaCm": structured["bio"]["heightCm"],
        "pePreferido": structured["bio"]["preferredFoot"],
        "posicaoPrincipal": structured["bio"]["positions"]["primary"]["label"],
        "posicoes": structured["bio"]["positions"]["all"],
        "contratoAte": structured["bio"]["contractEnd"],
        "valorMercadoAtual": structured["bio"]["marketValue"]["current"],
        "valorMercadoFormatado": structured["bio"]["marketValue"]["currentFormatted"],
        "valorMercadoData": structured["bio"]["marketValue"]["currentDate"],
        "minutos": minutes,
        "partidas": totals.get("matches_uppercase"),
        "titular": totals.get("player_started_matches"),
        "nota": totals.get("rating"),
        "totais": {k: round_or_none(val, 6) if isinstance(val, float) else val for k, val in sorted(totals.items())},
        "por90": {k: round_or_none(val, 6) if isinstance(val, float) else val for k, val in sorted(per90.items())},
        "percentis": src["percentiles"],
        "percentisPor90": src["percentiles90"],
        "derivados": derived,
        "contagens": src["counts"],
        "resumoShotmap": src["shotSummary"],
        "resumoHeatmap": src["heatSummary"],
    }


def build_metrics_meta(structured_m: dict, structured_g: dict) -> dict:
    meta = {}
    # Metadados das seções principais.
    for g in structured_m["mainLeague"]["statsSections"]:
        for it in g["items"]:
            k = it["key"]
            if k in meta:
                continue
            fmt = it.get("statFormat")
            if fmt == "percent":
                unidade = "%"
            elif k in {
                "expected_goals",
                "expected_goals_on_target",
                "non_penalty_xg",
                "expected_assists",
                "expected_goals_against_while_on_pitch",
            }:
                unidade = "xG/xA (decimal)"
            elif k == "rating":
                unidade = "nota média por partida"
            elif fmt == "fraction":
                unidade = "decimal"
            else:
                unidade = "contagem"
            meta[k] = {
                "titulo": it["title"],
                "grupo": g["title"],
                "chave": k,
                "fonte": "FotMob (Opta) — firstSeasonStats.statsSection",
                "unidade": unidade,
                "temPer90": it["per90"] is not None,
                "temPercentil": it["percentileRank"] is not None,
            }
    extras = {
        "matches_uppercase": ("Partidas", "Básico", "contagem", "FotMob — mainLeague.stats/topStatCard"),
        "player_started_matches": ("Titular", "Básico", "contagem", "FotMob — mainLeague.stats/topStatCard"),
        "minutes_played": ("Minutos jogados", "Básico", "minutos", "FotMob — mainLeague.stats/topStatCard"),
        "rating": ("Nota média", "Básico", "nota média por partida", "FotMob — mainLeague.stats/topStatCard"),
    }
    for k, (titulo, grupo, unidade, fonte) in extras.items():
        meta.setdefault(
            k,
            {
                "titulo": titulo,
                "grupo": grupo,
                "chave": k,
                "fonte": fonte,
                "unidade": unidade,
                "temPer90": True,
                "temPercentil": k not in ("matches_uppercase", "player_started_matches", "minutes_played", "rating"),
            },
        )
    derived_meta = {
        "g+a_total": ("Gols + assistências (total)", "goals + assists", "total"),
        "g+a_per90": ("Gols + assistências por 90", "(goals + assists) * 90 / minutes", "por 90 min"),
        "xg+xa_total": ("xG + xA (total)", "expected_goals + expected_assists", "xG+xA"),
        "xg+xa_per90": ("xG + xA por 90", "(expected_goals + expected_assists) * 90 / minutes", "xG+xA por 90 min"),
        "xg_minus_goals": ("xG − gols", "expected_goals - goals", "xG - gols"),
        "xa_minus_assists": ("xA − assistências", "expected_assists - assists", "xA - assistências"),
        "xgot_minus_xg": ("xGOT − xG", "expected_goals_on_target - expected_goals", "xGOT - xG"),
        "conversion_pct": ("Conversão de finalizações (%)", "100 * goals / shots", "%"),
        "xg_per_shot": ("xG por finalização", "expected_goals / shots", "xG por finalização"),
        "xgot_per_shot": ("xGOT por finalização", "expected_goals_on_target / shots", "xGOT por finalização"),
        "on_target_pct": ("Acerto no alvo (%)", "100 * ShotsOnTarget / shots", "%"),
        "goals_per_shot_on_target": ("Gols por finalização no alvo", "goals / ShotsOnTarget", "gols por finalização no alvo"),
        "non_penalty_xg_minus_goals": ("xG excl. pênalti − gols", "non_penalty_xg - goals", "xG excl. pênalti - gols"),
        "minutes_per_goal_involvement": ("Minutos por participação em gol", "minutes / (goals + assists)", "minutos"),
    }
    for k, (titulo, formula, unidade) in derived_meta.items():
        meta[k] = {
            "titulo": titulo,
            "grupo": "Derivados",
            "chave": k,
            "fonte": "Derivado — cálculo sobre FotMob (Opta)",
            "formula": formula,
            "unidade": unidade,
        }
    return meta


def collect_entries(structured: dict) -> dict:
    # Retorna um resumo verificável dos campos principais.
    raw = json.loads(Path(ROOT / structured["meta"]["rawFile"]).read_text(encoding="utf-8"))
    return {
        "rawMainLeagueStats": raw["mainLeague"]["stats"],
        "rawStatSeasons": raw["statSeasons"],
        "rawTopStatCard": raw["firstSeasonStats"]["topStatCard"],
        "rawStatsSectionGroups": [
            {"title": g.get("title"), "items": [(i.get("localizedTitleId"), i.get("statValue")) for i in g.get("items", [])]}
            for g in raw["firstSeasonStats"]["statsSection"]["items"]
        ],
        "rawRecentMatches": raw["recentMatches"],
        "rawInitialMatchesPage": raw["initialMatchesPage"],
        "rawShotmap": raw["firstSeasonStats"]["shotmap"],
        "rawHeatmap": raw["firstSeasonStats"]["heatmap"],
        "rawCareerHistory": raw["careerHistory"],
    }


def main() -> None:
    DADOS.mkdir(parents=True, exist_ok=True)
    structured_map = {}
    for key, cfg in PLAYERS.items():
        structured = build_structured(key, cfg)
        structured_map[key] = structured
        out_obj = {k: v for k, v in structured.items() if k != "_comparison_source"}
        cfg["out"].write_text(
            json.dumps(out_obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )

    m = structured_map["mosquera"]
    g = structured_map["gomez"]
    players = {
        "mosquera": build_comparison(m, "mosquera"),
        "gomez": build_comparison(g, "gomez"),
    }
    metricas = build_metrics_meta(m, g)

    # Verificação contra os números conhecidos do projeto.
    expected = [
        ("gols", "goals", 2, 5),
        ("assistências", "assists", 5, 4),
        ("xG", "expected_goals", 3.80, 5.74),
        ("xA", "expected_assists", 4.94, 6.86),
        ("dribles certos", "dribbles_succeeded", 95, 66),
        ("minutos", "minutes_played", 1586, 2593),
        ("finalizações", "shots", 47, 98),
    ]
    checks = []
    divergencias = []
    for label, key, exp_m, exp_g in expected:
        got_m = m["_comparison_source"]["totals"].get(key, m["_comparison_source"]["basicStats"].get(key))
        got_g = g["_comparison_source"]["totals"].get(key, g["_comparison_source"]["basicStats"].get(key))
        ok = got_m == exp_m and got_g == exp_g
        checks.append(
            {
                "metrica": label,
                "chave": key,
                "mosquera": got_m,
                "gomez": got_g,
                "esperadoMosquera": exp_m,
                "esperadoGomez": exp_g,
                "ok": ok,
            }
        )
        if not ok:
            divergencias.append(
                {
                    "metrica": label,
                    "chave": key,
                    "obtido": [got_m, got_g],
                    "esperado": [exp_m, exp_g],
                }
            )

    # Avisos internos do provedor FotMob.
    warnings = []
    for key, st in (("mosquera", m), ("gomez", g)):
        src = st["_comparison_source"]
        totals = src["totals"]
        shot = src["shotSummary"]
        raw = json.loads(Path(ROOT / st["meta"]["rawFile"]).read_text(encoding="utf-8"))
        rating_ml = src["basicStats"].get("rating")
        rating_top = None
        for it in raw["firstSeasonStats"]["topStatCard"]["items"]:
            if it.get("localizedTitleId") == "rating":
                rating_top = it.get("statValue")
        warnings.append(
            {
                "jogador": st["bio"]["name"],
                "tipo": "rating_divergencia_interna",
                "detalhe": f"mainLeague.stats={rating_ml}; topStatCard={rating_top}",
            }
        )
        if shot["xGSum"] is not None and totals.get("expected_goals") is not None:
            if abs(shot["xGSum"] - totals["expected_goals"]) > 0.005:
                warnings.append(
                    {
                        "jogador": st["bio"]["name"],
                        "tipo": "shotmap_xg_vs_stats",
                        "detalhe": f"soma shotmap={shot['xGSum']} vs statsSection={totals['expected_goals']}",
                    }
                )
        if shot["xGOTSum"] is not None and totals.get("expected_goals_on_target") is not None:
            if abs(shot["xGOTSum"] - totals["expected_goals_on_target"]) > 0.005:
                warnings.append(
                    {
                        "jogador": st["bio"]["name"],
                        "tipo": "shotmap_xgot_vs_stats",
                        "detalhe": f"soma shotmap={shot['xGOTSum']} vs statsSection={totals['expected_goals_on_target']}",
                    }
                )
        if shot["onTargetFlagCount"] != totals.get("ShotsOnTarget"):
            warnings.append(
                {
                    "jogador": st["bio"]["name"],
                    "tipo": "shotmap_ontarget_flag",
                    "detalhe": f"isOnTarget=true: {shot['onTargetFlagCount']}; xGOT>0: {shot['onTargetByXGOT']}; stat ShotsOnTarget: {totals.get('ShotsOnTarget')} (isBlocked=true em {shot['blockedFlagCount']} chutes)",
                }
            )

    comparison = {
        "meta": {
            "titulo": "Henry Mosquera x Andrés Gómez — base unificada FotMob",
            "data": DATA_COLETA,
            "fontes": {
                "fotmob": {
                    "descricao": "FotMob (Opta) — #__NEXT_DATA__ extraído em navegador real",
                    "mosquera": PLAYERS["mosquera"]["url"],
                    "gomez": PLAYERS["gomez"]["url"],
                },
                "datafut": {
                    "descricao": "DataFut / @DataFutebol via WhoScored-Opta, publicado pelo SuperVasco",
                    "artigo_16_12_2026": "https://www.supervasco.com/noticias/comparacao-entre-henry-mosquera-e-andres-gomez-461946.html",
                    "artigo_30_09_2026": "https://www.supervasco.com/noticias/andres-gomez-e-o-4o-em-dribles-certos-no-brasileiro-2026-456810.html",
                },
            },
            "competicao": {
                "leagueId": m["mainLeague"]["leagueId"],
                "leagueName": m["mainLeague"]["leagueName"],
                "season": m["mainLeague"]["season"],
            },
            "minutos": {"mosquera": players["mosquera"]["minutos"], "gomez": players["gomez"]["minutos"]},
            "observacoes": [
                "Os totais e per90 vêm do FotMob; o índice existente no projeto usa essa mesma base.",
                "O per90 de rating é repetido como a própria nota (nota média por partida, não por 90 min).",
                "Métricas marcadas como derivadas são cálculos realizados sobre os totais do FotMob.",
                "DataFut/WhoScored-Opta diverge do FotMob em dribles, assistências e minutos de Mosquera; ver fontes/README.md.",
            ],
        },
        "players": players,
        "metricas": metricas,
        "verificacao": {
            "numeros_conhecidos": checks,
            "divergencias": divergencias,
            "avisos_fotmob": warnings,
            "divergencias_fontes": [
                {
                    "metrica": "Dribles certos",
                    "datafut": {"mosquera": 82, "gomez": 47, "acerto": "59,5% x 35,7%"},
                    "fotmob": {"mosquera": 95, "gomez": 66, "acerto": "66,4% x 40,5%"},
                },
                {
                    "metrica": "Assistências",
                    "datafut": {"mosquera": 5, "gomez": 5},
                    "fotmob": {"mosquera": 5, "gomez": 4},
                },
                {
                    "metrica": "Minutos (Mosquera)",
                    "datafut": {"mosquera": 1595},
                    "fotmob": {"mosquera": 1586},
                },
            ],
        },
    }

    (DADOS / "comparacao_completa.json").write_text(
        json.dumps(comparison, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    print("Arquivos gerados:")
    for k, cfg in PLAYERS.items():
        print(" -", cfg["out"], cfg["out"].stat().st_size, "bytes")
    print(" -", DADOS / "comparacao_completa.json", (DADOS / "comparacao_completa.json").stat().st_size, "bytes")
    print("Verificação números conhecidos:")
    for c in checks:
        print("  ", "OK" if c["ok"] else "DIVERGE", c["metrica"], c["mosquera"], "x", c["gomez"])
    print("Divergências:", len(divergencias))
    print("Avisos FotMob:", len(warnings))


if __name__ == "__main__":
    main()
