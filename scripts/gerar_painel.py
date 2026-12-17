"""Gera os dados estáticos do painel, inclusive para uso via file://."""
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
players = json.loads((root / 'dados/comparacao_completa.json').read_text())['players']
metrics = ['dribbles_succeeded', 'chances_created', 'shots', 'touches_opp_box', 'goals', 'assists']
data = []
for key in ('mosquera', 'gomez'):
    player = players[key]
    stats = json.loads((root / f'dados/fotmob_{key}.json').read_text())['firstSeasonStats']
    shots = [
        {field: shot[field] for field in ('matchDate', 'x', 'y', 'min', 'isBlocked', 'eventType', 'expectedGoals', 'homeTeamName', 'awayTeamName')}
        for shot in stats['shotmap']
    ]
    # Grade de 3 × 3 em campo de 105 × 68 m, ataque para a direita.
    zones = [0] * 9
    for point in stats['heatmap']['coordinates']:
        x, y = point['x'], point['y']
        assert 0 <= x <= 105 and 0 <= y <= 68
        col = min(2, int(x * 3 / 105))
        row = min(2, int((68 - y) * 3 / 68))
        zones[row * 3 + col] += 1
    totals = player['totais']
    assert len(shots) == totals['shots']
    assert sum(s['eventType'] == 'Goal' for s in shots) == totals['goals']
    data.append(dict(name=player['nome'], minutes=player['minutos'],
                     totals={m: totals[m] for m in metrics}, shots=shots, zones=zones))

(root / 'assets/stats.js').write_text('// Gerado por scripts/gerar_painel.py\nconst players = ' +
                                      json.dumps(data, ensure_ascii=False, indent=2) + ';\n')
