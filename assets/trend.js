(() => {
  const chart = document.getElementById('trend');
  const month = document.getElementById('month');
  const play = document.getElementById('play');
  const buttons = document.querySelectorAll('#evolucao .switch button');
  const months = ['Jan','Fev','Mar','Abr','Mai','Jun','Jul','Ago','Set','Out','Nov'];
  const localMonth = new Intl.DateTimeFormat('en', {timeZone:'America/Sao_Paulo', month:'numeric'});
  const shots = players.map(p => p.shots.map(s => ({
    month: Number(localMonth.format(new Date(s.matchDate))),
    shots: 1, goals: Number(s.eventType === 'Goal'), xg: s.expectedGoals
  })));
  let metric = 'shots', timer;
  function draw() {
    const until = Number(month.value);
    const series = shots.map(events => months.map((_,i) =>
      events.reduce((sum,e) => sum + (e.month <= i+1 ? e[metric] : 0), 0)));
    const ceiling = Math.max(2, Math.ceil(Math.max(...series.map(s => s.at(-1)))/2)*2);
    const x = i => 32 + i*30;
    const y = v => 136 - 120*v/ceiling;
    const labels = document.querySelectorAll('#running-totals span');
    const caption = months[until-1];
    month.setAttribute('aria-valuetext', caption);
    document.getElementById('month-name').textContent = caption;
    let svg = '';
    for (const tick of [0, ceiling/2, ceiling]) {
      svg += '<path d="M28 '+y(tick)+'H338" stroke="#ffffff30"/><text x="12" y="'+(y(tick)+4)+'">'+tick+'</text>';
    }
    months.forEach((m,i) => {
      if (i%2===0) svg += '<text x="'+x(i)+'" y="157">'+m+'</text>';
    });
    svg += '<path d="M'+x(until-1)+' 10v126" stroke="#ffffff66" stroke-dasharray="3 4"/>';
    series.forEach((values,j) => {
      const value = values[until-1];
      labels[j].textContent = (j ? 'Gómez ' : 'Mosquera ') +
        value.toLocaleString('pt-BR', {minimumFractionDigits:metric==='xg'?2:0, maximumFractionDigits:2});
      const points = values.slice(0,until).map((v,i) => x(i)+','+y(v)).join(' ');
      svg += '<g class="line-'+j+'"><polyline fill="none" stroke-width="3" points="'+points+'"/>' +
        '<circle cx="'+x(until-1)+'" cy="'+y(value)+'" r="'+(j?4:6)+'"/></g>';
    });
    chart.innerHTML = svg;
    chart.setAttribute('aria-label', document.querySelector('#evolucao [aria-pressed=true]').textContent + ' · ' + caption + ' · ' + [...labels].map(el=>el.textContent).join(', '));
  }
  function pause() {
    clearInterval(timer);
    timer = null;
    play.textContent = 'Reproduzir';
  }
  play.onclick = () => {
    if (timer) return pause();
    if (month.value === month.max) month.value = month.min;
    draw();
    play.textContent = 'Pausar';
    timer = setInterval(() => {
      month.stepUp();
      draw();
      if (month.value === month.max) pause();
    }, 950);
  };
  function selectMonth(event) {
    const point = new DOMPoint(event.clientX, event.clientY).matrixTransform(chart.getScreenCTM().inverse());
    pause();
    month.value = String(1 + Math.round((point.x - 32) / 30));
    draw();
  }
  chart.onpointerdown = event => {
    chart.setPointerCapture(event.pointerId);
    selectMonth(event);
  };
  chart.onpointermove = event => {
    if (chart.hasPointerCapture(event.pointerId)) selectMonth(event);
  };
  month.oninput = () => { pause(); draw(); };
  buttons.forEach(button => button.onclick = () => {
    metric = button.value;
    buttons.forEach(b => b.setAttribute('aria-pressed', b === button));
    draw();
  });
  document.addEventListener('visibilitychange', () => { if (document.hidden) pause(); });
  draw();
})();
