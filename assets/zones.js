(() => {
  const field = document.getElementById('zone-field');
  const detail = document.getElementById('zone-detail');
  const totals = players.map(p => p.zones.reduce((a,b) => a+b, 0));
  const format = new Intl.NumberFormat('pt-BR', {style:'percent', maximumFractionDigits:1});
  const names = ['Mosquera', 'Gómez'];
  players[0].zones.forEach((_, i) => {
    const button = document.createElement('button');
    const label = ['Defesa', 'Meio', 'Ataque'][i%3] + ' · ' +
      ['faixa superior', 'faixa central', 'faixa inferior'][Math.floor(i/3)];
    const values = players.map((p,j) => p.zones[i] / totals[j]);
    button.setAttribute('aria-label', label + '. ' +
      values.map((v,j) => names[j] + ' ' + format.format(v)).join(', '));
    button.style.setProperty('--density', Math.max(...values));
    values.forEach(value => {
      const span = document.createElement('span');
      span.textContent = format.format(value);
      button.append(span);
    });
    button.onclick = () => {
      for (const cell of field.children) cell.setAttribute('aria-pressed', cell === button);
      const heading = document.createElement('strong');
      heading.textContent = label;
      detail.replaceChildren(heading);
      players.forEach((p,j) => {
        const row = document.createElement('div');
        row.textContent = names[j] + ' · ' + p.zones[i] + ' de ' +
          totals[j].toLocaleString('pt-BR') + ' registros (' + format.format(values[j]) + ')';
        const bar = document.createElement('i');
        bar.style.width = values[j]*100 + '%';
        row.append(bar);
        detail.append(row);
      });
    };
    field.append(button);
  });
  field.children[2].click();
})();
