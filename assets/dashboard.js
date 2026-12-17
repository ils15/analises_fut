(() => {
  const get = id => document.getElementById(id);
  const labels = {
    dribbles_succeeded: 'Dribles certos',
    chances_created: 'Chances criadas',
    shots: 'Finalizações',
    touches_opp_box: 'Toques na área adversária',
    goals: 'Gols',
    assists: 'Assistências'
  };
  const decimal = new Intl.NumberFormat('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  function drawBars(mode) {
    const average = mode === '90';
    get('bars').replaceChildren();
    for (const [key, label] of Object.entries(labels)) {
      const values = players.map(p => p.totals[key] * (average ? 90 / p.minutes : 1));
      const formatted = values.map(v => average ? decimal.format(v) : String(v));
      const row = document.createElement('div');
      row.className = 'stat';
      row.setAttribute('role', 'img');
      row.setAttribute('aria-label', label + (average ? ' por 90 minutos. ' : ' no total. ') +
        players.map((p,i) => p.name + ' ' + formatted[i]).join(', '));
      const max = Math.max(...values);
      const bar = i => '<i><b style="width:' + (max ? 100 * values[i]/max : 0) + '%"></b></i>';
      row.innerHTML = '<strong>' + formatted[0] + '</strong><span>' + label +
        '</span><strong>' + formatted[1] + '</strong>' + bar(0) + bar(1);
      get('bars').append(row);
    }
  }
  const modes = document.querySelectorAll('#painel .switch button');
  modes.forEach(button => button.onclick = () => {
    modes.forEach(b => b.setAttribute('aria-pressed', b === button));
    drawBars(button.value);
  });

  const results = { Goal: 'Gol', Miss: 'Fora', Post: 'Na trave', AttemptSaved: 'Defesa' };
  const dots = get('dots');
  let visible, current;
  function show(index) {
    dots.children[current]?.classList.remove('selected');
    current = (index + visible.length) % visible.length;
    const { shot, player } = visible[current];
    dots.children[current].classList.add('selected');
    get('selection').setAttribute('cx', dots.children[current].getAttribute('cx'));
    get('selection').setAttribute('cy', dots.children[current].getAttribute('cy'));
    get('shot-detail').textContent = players[player].name + ' · ' + shot.min + '′ · ' +
      (shot.isBlocked ? 'Bloqueio' : results[shot.eventType]) + ' · ' + decimal.format(shot.expectedGoals) + ' xG\n' +
      shot.homeTeamName + ' × ' + shot.awayTeamName;
  }
  function drawShots() {
    const filter = get('shooter').value;
    visible = [];
    dots.replaceChildren();
    players.forEach((p, player) => {
      const active = filter === 'all' || filter === String(player);
      const count = get(player ? 'goals-count' : 'shots-count');
      count.hidden = !active;
      count.textContent = p.name.split(' ')[1] + ' · ' + p.shots.length + ' chutes · ' + p.totals.goals + ' gols';
      if (!active) return;
      // Campo de 105 × 68 m, girado para atacar em direção ao topo.
      p.shots.forEach(shot => visible.push({
        shot, player, cx: (68 - shot.y) * 10, cy: (105 - shot.x) * 10 + 20
      }));
    });
    // Desenhar os gols por último mantém seus centros clicáveis em áreas densas.
    const isGoal = item => item.shot.eventType === 'Goal';
    visible.sort((a, b) => Number(isGoal(a)) - Number(isGoal(b)));
    visible.forEach(({shot, player, cx, cy}) => {
      const dot = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
      dot.setAttribute('cx', cx);
      dot.setAttribute('cy', cy);
      dot.setAttribute('r', shot.eventType === 'Goal' ? 10 : 7);
      dot.classList.add(player ? 'gomez' : 'mosquera');
      if (shot.eventType === 'Goal') dot.classList.add('goal');
      dots.append(dot);
    });
    show(Math.max(0, visible.findIndex(isGoal)));
  }
  function nearest(event) {
    const point = new DOMPoint(event.clientX, event.clientY)
      .matrixTransform(get('field').getScreenCTM().inverse());
    let distance = 18;
    let best = current;
    visible.forEach(({cx, cy}, index) => {
      const d = Math.hypot(point.x - cx, point.y - cy);
      if (d <= distance) {
        best = index;
        distance = d;
      }
    });
    if (best !== current) show(best);
  }
  get('field').onpointermove = nearest;
  get('field').onpointerdown = nearest;
  get('shooter').onchange = drawShots;
  get('previous').onclick = () => show(current - 1);
  get('next').onclick = () => show(current + 1);
  get('field').onkeydown = event => {
    if (['ArrowRight', 'ArrowLeft'].includes(event.key)) {
      event.preventDefault();
      show(current + (event.key === 'ArrowRight' ? 1 : -1));
    }
  };
  drawBars('90');
  drawShots();
  get('painel').hidden = false;
})();
