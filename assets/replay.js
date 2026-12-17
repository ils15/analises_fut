(() => {
  const section = document.getElementById('tatica');
  const range = section.querySelector('#frame');
  const run = section.querySelector('#run');
  const rate = section.querySelector('#rate');
  const step = section.querySelectorAll('[data-step]');
  const fps = 30;
  // [quadro, lateral, profundidade]. Campo com 68 unidades de largura,
  // linha do gol em y=3.5. Marcos visuais estimados nos vídeos enviados.
  const original = [
    {
      color: '#c4f64c', initials: 'HM', end: 119,
      runner: [[0,16,36],[15,16.6,33.4],[26,17.5,31.7],[32,18.1,31],[39,19.6,30.6],[48,21.4,30],[61,23.7,28.7],[70,24.6,28],[79,25.3,27.4],[96,25.8,26.6],[119,26,26]],
      ball: [[0,16.5,34.6],[14,17,32.9],[19,17.7,31.7],[28,18,30.9],[32,18.7,30.5],[38,20.7,30],[45,21.6,29.6],[52,23.8,28.4],[63,24.9,27.6],[70,25.4,27.2],[78,29.4,19.7],[88,33.4,11.2],[97,36.7,3.5],[101,37,2],[109,36.6,2.7],[119,36.4,3.1]],
      markers: [
        [[0,18.7,30.2],[22,18.2,29],[32,17.8,29.4],[44,17.3,30.2],[60,19.3,29.2],[76,22,27],[119,24,23]],
        [[0,23,25.8],[32,24.5,25.3],[55,25.6,25.1],[70,27.6,24.9],[86,29,23.2],[119,30,21]],
        [[0,29.5,24],[36,30.8,22.9],[70,31.5,21.6],[119,32,18.5]]
      ],
      keeper: [[0,32,7],[70,32.4,6],[85,32.8,5.6],[94,34.4,5.1],[102,35.5,4.6],[119,35.5,4.6]]
    },
    {
      color: '#73caff', initials: 'AG', end: 131,
      runner: [[0,45,47.4],[12,44.4,46.4],[25,43.7,44.7],[38,42.5,42.9],[54,41,40.4],[65,40.3,38.7],[70,40,38],[82,39.1,36.5],[102,38.2,35],[131,37.4,33.8]],
      ball: [[0,49.8,51.2],[11,45,46.4],[16,44.3,45.1],[24,44,44],[32,42.6,42.5],[39,42.2,42],[48,41.7,40.1],[54,41.1,39.7],[60,40.4,38],[70,39.8,37.1],[82,38,28.1],[96,36.3,18.7],[109,35.1,10.1],[119,34.8,3.5],[123,34.6,2],[131,34.3,2.9]],
      markers: [
        [[0,39,29.5],[30,39,30.6],[50,39.3,32.2],[70,39.8,34.9],[86,40,35.1],[131,39.8,31]],
        [[0,49,48],[38,48.2,41.8],[70,47.6,37.8],[131,46.8,30.6]],
        [[0,30.4,27],[31,30,25],[70,30.4,22.5],[131,31,19]]
      ],
      keeper: [[0,34.5,8],[70,34.5,7.4],[94,34.8,6.2],[110,35.3,5.5],[121,35.5,4.9],[131,35.5,4.8]]
    }
  ];
  // Os instantes são relativos ao início dos recortes, em quadros a 30 fps.
  const pairs = {
    longe: {
      title: 'Chutes de fora da área', starts: [30.55,17.85],
      captions: ['Corte para dentro','Condução em diagonal'],
      note: 'Mosquera corta da esquerda para o centro. Gómez conduz por dentro e finaliza de mais longe.',
      events: [[35,'Duelo'],[70,'Chute']], trail: 'Chute', plays: original
    },
    dribles: {
      title: 'Saída da marcação', starts: [112.12,345.44],
      captions: ['Arranque pela ponta','Giro no meio'],
      note: 'Mosquera atrai o marcador perto da lateral e acelera. Gómez muda de direção sob pressão no meio.',
      events: [[30,'Finta'],[56,'Saída']], trail: 'Bola',
      plays: [
        {
          runner:[[0,4,31],[16,4.3,30.6],[25,4,30],[34,5.6,28.4],[47,6.8,25.6],[65,8.4,22.6],[83,10,20],[98,12,19],[115,14.5,18.5],[131,17,18]],
          ball:[[0,4.6,30.5],[16,4,30],[24,4.8,29.6],[32,6.8,27],[41,7.3,25.8],[51,7.7,24.3],[67,9,22],[78,10.6,19.8],[93,11.7,19.2],[102,13.3,18.7],[131,18,17.8]],
          markers:[[[0,5.4,27.4],[23,5.1,28.4],[37,4.8,28.9],[64,5,25.6],[105,8,22],[131,12,19]],[[0,13,20],[54,12,19],[80,11.4,18.7],[98,11,20],[131,15.7,19.4]]]
        },
        {
          runner:[[0,30,44],[16,30,45.2],[26,29,46],[37,26.6,47.6],[52,24,47.3],[71,22,44],[86,22.6,42],[100,23.3,40.6],[118,23,38.6],[131,24,37.3]],
          ball:[[0,26,40],[15,29.4,44.5],[21,29.6,45.8],[30,27.2,47.6],[44,24.5,48.4],[56,23.4,46],[76,22.5,42.4],[91,23.7,41.1],[104,23.1,39.3],[124,23.6,37.5],[131,24.4,36.5]],
          markers:[[[0,28,41.3],[19,28,44.4],[30,28.6,45],[48,29.3,44],[85,26,42],[131,25,39]],[[0,19,35],[46,19,37],[83,21,40],[109,21.7,40],[131,22.5,38]]]
        }
      ]
    },
    passes: {
      title: 'Assistências pelos lados', starts: [104.45,151.55],
      captions: ['Cruzamento pela direita','Passe rasteiro pela esquerda'],
      note: 'Mosquera cruza após o escanteio curto. Gómez acelera pela esquerda e passa por baixo, à frente da defesa. O círculo vazado marca quem recebe.',
      events: [[44,'Preparo'],[73,'Passe']], trail: 'Passe',
      plays: [
        {
          end:160, release:73,
          runner:[[0,62,10],[22,61,11],[41,59,13],[62,56.5,15],[73,55,15.5],[100,54,16],[160,52,16]],
          ball:[[0,62.7,10],[25,60,11.6],[48,57,14.8],[73,54.4,15.5],[86,45,13.2],[102,35,11.3],[112,30,10],[120,29.7,9.5],[131,31.9,3],[160,32,2]],
          receiver:[[0,28,15],[65,29,13],[99,30,11],[119,29,10],[142,30,8],[160,31,7]],
          markers:[[[0,58,9],[42,56,11],[74,52,14],[160,47,13]],[[0,36,14],[74,36,12],[110,34,11],[160,33,8]],[[0,28,12],[74,28,12],[108,28,11],[160,29,9]]],
          keeper:[[0,35,5],[75,35,5],[112,33,6],[130,32,6],[160,32,6]]
        },
        {
          end:116, release:73,
          runner:[[0,9,32],[22,9,26],[42,10,21],[60,12,17],[73,13.7,14.5],[95,15,12],[116,16,11]],
          ball:[[0,10,24],[25,10,22],[33,10,21.5],[50,11.5,17],[67,13,15.5],[73,14.5,14],[85,23,12],[97,32,9.2],[102,35.5,9],[111,36.6,3.5],[116,36.6,2.6]],
          receiver:[[0,38,32],[39,37,22],[73,36,14.5],[100,36,9],[116,36,6]],
          markers:[[[0,19,26],[38,17,20],[73,15.4,14.8],[116,17,11]],[[0,29,25],[60,30,15],[89,28,11],[116,27,10]],[[0,42,30],[65,40,15],[116,38,7]]],
          keeper:[[0,33,7],[73,32,6],[93,32.3,7.1],[111,34,7],[116,34,7]]
        }
      ]
    },
    entradas: {
      title: 'Infiltrações na área', starts:[93.92,61.5],
      captions:['Diagonal pela esquerda','Entre dois marcadores'],
      note:'Mosquera ganha espaço na ponta e entra na área em diagonal. Gómez avança por um intervalo menor entre os defensores.',
      events:[[28,'Avanço'],[65,'Entrada']], trail:'Chute',
      plays:[
        {
          release:101,
          runner:[[0,7,33],[26,10,28],[45,14,23.5],[65,17.7,19.8],[84,20.3,16.8],[101,22.8,14],[116,24,13],[131,24.6,12.2]],
          ball:[[0,7.6,32],[19,10.4,28],[28,11,27],[46,15,22.6],[62,18.6,19],[77,20,17.4],[94,22,14.4],[101,23.6,13.7],[116,33,6],[131,35,6]],
          markers:[[[0,10,31],[27,12,28.7],[66,15,23],[131,20,14]],[[0,33,24],[54,32,19],[97,30,14],[131,31,9]]],
          keeper:[[0,33,6],[84,32.4,6],[104,32,7],[118,32.6,6.5],[131,33.4,6]]
        },
        {
          release:84,
          runner:[[0,48,25],[20,47,23],[33,45,21.7],[47,44,20],[61,43.4,17.6],[74,42,16],[84,41,15],[103,40,14],[131,39,13]],
          ball:[[0,48,24.6],[19,46.4,22.6],[37,44.3,20.6],[45,44.5,20],[59,43.1,16.8],[73,42,15.5],[84,40.3,14.6],[103,31.5,3.4],[108,31,2.5],[131,31.4,3]],
          markers:[[[0,45,23],[28,44.7,22.9],[52,45,19],[85,43.4,15],[131,42,12]],[[0,43,22],[31,42,21],[61,41.2,18.3],[87,39.9,16],[131,38,12]],[[0,35,18],[54,35,15],[131,33,9]]],
          keeper:[[0,35,6],[85,35,6.5],[103,33.5,5.4],[131,33,5]]
        }
      ]
    },
    area: {
      title:'Finalizações na área', starts:[39.98,4.85],
      captions:['Diante do goleiro','Chegada pelo centro'],
      note:'Mosquera recebe em velocidade com o goleiro saindo. Gómez aparece no meio da área para concluir a jogada iniciada pela esquerda.',
      events:[[40,'Passe'],[75,'Chute']], trail:'Chute',
      plays:[
        {
          release:81,
          runner:[[0,27,35],[27,28,28],[46,29,23],[62,29.5,19.3],[81,29,15],[101,28,12],[131,26,9]],
          ball:[[0,40,34],[30,38,29],[44,30,24],[55,29.8,20.3],[72,29,16.6],[81,29.2,14],[99,35,3.4],[107,35,2.2],[131,35,3]],
          markers:[[[0,26,37],[45,26,26],[79,26,18],[131,27,12]],[[0,33,33],[48,32,25],[85,31,17],[131,33,10]]],
          keeper:[[0,34,6],[47,33,8],[77,31,12],[92,30,13],[131,30,13]]
        },
        {
          end:103, release:65,
          runner:[[0,38,21],[18,36,18],[35,35,16],[51,34.5,14],[65,34,13],[79,33,12],[103,33,11]],
          ball:[[0,20,13],[18,22,12],[33,25,13],[46,32,14],[56,34,13.3],[65,33.7,12.2],[78,36.6,3.5],[85,36,2.4],[103,36,3]],
          markers:[[[0,23,12],[31,25,11],[65,29,10],[103,30,9]],[[0,32,12],[37,32,12],[63,32,11],[103,34,8]],[[0,42,15],[47,40,13],[103,39,10]]],
          keeper:[[0,33,5],[54,34,5.2],[77,35,5],[103,35,5]]
        }
      ]
    }
  };
  const articles = [...section.querySelectorAll('article')];
  const views = articles.map(article => article.querySelector('canvas').getContext('2d'));
  const video = section.querySelector('#footage');
  const toggle = section.querySelector('#with-footage');
  const picker = section.querySelector('#play-type');
  const status = section.querySelector('#media-status');
  let pair, last, animation, start, base;
  function position(track, frame) {
    const i = track.findIndex(p => p[0] >= frame);
    if (i < 0) return track.at(-1).slice(1);
    if (!i) return track[0].slice(1);
    const [a,x,y] = track[i-1], [b,u,v] = track[i];
    const t = (frame-a)/(b-a);
    return [x+(u-x)*t, y+(v-y)*t];
  }
  function draw(ctx, p, frame) {
    ctx.setTransform(960/68,0,0,960/68,0,0);
    ctx.fillStyle = '#112c23';
    ctx.fillRect(0,0,68,58);
    for (let i=0; i<10; i++) {
      ctx.fillStyle = i%2 ? '#1c4838' : '#204f3e';
      ctx.fillRect(0,3.5+i*5.25,68,5.25);
    }
    ctx.strokeStyle='#93b6a6';
    ctx.lineWidth=.22;
    ctx.strokeRect(.1,3.5,67.8,52.5);
    ctx.strokeRect(13.84,3.5,40.32,16.5);
    ctx.strokeRect(24.84,3.5,18.32,5.5);
    ctx.strokeRect(30.34,1.4,7.32,2.1);
    ctx.beginPath();
    ctx.arc(34,14.5,9.15,.645,Math.PI-.645);
    ctx.stroke();
    ctx.beginPath();
    ctx.arc(34,56,9.15,Math.PI,Math.PI*2);
    ctx.stroke();
    function disk(x,y,r,color,edge='#0d211b') {
      ctx.beginPath();
      ctx.arc(x,y,r,0,Math.PI*2);
      ctx.fillStyle=color;
      ctx.fill();
      ctx.strokeStyle=edge;
      ctx.lineWidth=.21;
      ctx.stroke();
    }
    disk(34,14.5,.23,'white','white');
    function trail(track,start,color,dash) {
      if (frame<=start) return;
      ctx.beginPath();
      ctx.moveTo(...position(track,start));
      for (const [at,x,y] of track) if (at>start && at<frame) ctx.lineTo(x,y);
      ctx.lineTo(...position(track,frame));
      ctx.lineWidth=.52;
      ctx.strokeStyle=color;
      ctx.setLineDash(dash);
      ctx.stroke();
      ctx.setLineDash([]);
    }
    trail(p.runner,0,p.color,[]);
    for (const marker of p.markers) disk(...position(marker,frame),1.17,'#ff9284');
    if (p.receiver) disk(...position(p.receiver,frame),1.35,'#112c23',p.color);
    if (p.keeper) disk(...position(p.keeper,frame),1.2,'#ffce60');
    const [x,y] = position(p.runner,frame);
    disk(x,y,2.8,p.color+'36',p.color+'66');
    disk(x,y,1.85,p.color);
    ctx.font='bold 1.64px Arial';
    ctx.fillStyle='#101112';
    ctx.textAlign='center';
    ctx.textBaseline='middle';
    ctx.fillText(p.initials,x,y+.08);
    trail(p.ball,p.release ?? (pair.trail === 'Bola' ? 0 : 70),'white',[1,.7]);
    disk(...position(p.ball,frame),.77,'white');
  }

  function render(frame) {
    range.value = frame;
    views.forEach((ctx,i) => {
      const play = pair.plays[i];
      draw(ctx,play,Math.min(frame,play.end ?? last));
    });
    const time = (frame/fps).toFixed(2).replace('.',',')+' s';
    section.querySelector('output').textContent = time;
    range.setAttribute('aria-valuetext', time+' · quadro '+frame);
    step[0].disabled = frame===0;
    step[1].disabled = frame===last;
  }
  function pause() {
    video.pause();
    if (animation && !video.hidden && video.readyState >= 2) {
      render(Math.min(last, Math.floor(video.currentTime * fps + .001)));
    }
    cancelAnimationFrame(animation);
    animation = null;
    run.textContent = +range.value===last ? 'Rever' : 'Reproduzir';
  }
  function tick(now) {
    // Um único relógio para os dois campos, inclusive durante o carregamento do MP4.
    const elapsed = Math.max(0,now-start) * Number(rate.value) / 1000;
    const frame = Math.min(last, toggle.checked
      ? Math.floor(video.currentTime * fps + .001)
      : base + Math.floor(elapsed * fps));
    if (frame !== +range.value) render(frame);
    if (frame >= last || (toggle.checked && video.ended)) pause();
    else animation = requestAnimationFrame(tick);
  }
  function seek(frame) {
    pause();
    render(Math.max(0,Math.min(last,frame)));
    if (toggle.checked && video.readyState) video.currentTime = (+range.value + .1) / fps;
    run.textContent = +range.value===last ? 'Rever' : 'Reproduzir';
  }
  let request, objectURL;
  function fallback() {
    if (!toggle.checked) return;
    pause();
    toggle.checked = false;
    setVideo();
    status.hidden = false;
    status.textContent = 'Vídeo indisponível. Use a animação 2D ou abra os trechos no YouTube.';
  }
  async function setVideo() {
    pause();
    request?.abort();
    if (video.hasAttribute('src')) {
      video.removeAttribute('src');
      video.load();
    }
    if (objectURL) URL.revokeObjectURL(objectURL);
    objectURL = null;
    video.hidden = !toggle.checked;
    run.disabled = toggle.checked;
    status.hidden = !toggle.checked;
    if (!toggle.checked) return;
    status.textContent = 'Carregando o par de vídeos…';
    const path = 'assets/lances/' + picker.value + '.mp4';
    // O arquivo local já permite busca. Em HTTP use o par completo para
    // permitir avanço quadro a quadro mesmo sem suporte a requisições Range.
    request = new AbortController();
    const {signal} = request;
    try {
      if (location.protocol === 'file:') {
        video.src = path;
      } else {
        const response = await fetch(path, {signal});
        if (!response.ok) throw new Error('Vídeo indisponível');
        const blob = await response.blob();
        if (signal.aborted) return;
        objectURL = URL.createObjectURL(blob);
        video.src = objectURL;
      }
      video.load();
    } catch {
      if (!signal.aborted) fallback();
    }
  }
  video.onloadedmetadata = () => {
    if (!toggle.checked) return;
    video.currentTime = (+range.value + .1) / fps;
    run.disabled = false;
    status.hidden = true;
  };
  function stamp(seconds) {
    return [Math.floor(seconds/60),Math.floor(seconds%60)].map(n=>String(n).padStart(2,'0')).join(':');
  }
  function choose() {
    pause();
    pair = pairs[picker.value];
    last = Math.max(...pair.plays.map(p => p.end ?? 131));
    range.max = last;
    section.querySelector('h2').textContent = pair.title;
    section.querySelector('#replay-note').textContent = pair.note;
    section.querySelector('#trail-label').textContent = '┄ ' + pair.trail;
    section.querySelector('.replay-key span:nth-child(3)').hidden = !pair.plays[0].keeper;
    const events = [[0,'Início'], ...pair.events, [last,'Fim']];
    section.querySelectorAll('[data-frame]').forEach((button,i) => {
      button.dataset.frame = events[i][0];
      button.textContent = events[i][1];
    });
    const sources = [document.getElementById('source-m'),document.getElementById('source-g')];
    const times = articles.map((article,i) => {
      const p = pair.plays[i];
      p.color = original[i].color;
      p.initials = original[i].initials;
      const name = article.querySelector('h3').textContent;
      article.querySelector('strong').textContent = pair.captions[i];
      article.querySelector('canvas').setAttribute('aria-label',name + ' · ' + pair.captions[i]);
      const link = article.querySelector('.source-time');
      const from = pair.starts[i];
      link.href = sources[i].href + '&t=' + Math.floor(from) + 's';
      link.textContent = 'YouTube · ' + stamp(from) + ' ↗';
      link.setAttribute('aria-label',name + ' no YouTube em ' + stamp(from));
      return name + ' · ' + stamp(from) + ' a ' + stamp(from+(p.end ?? last)/fps);
    });
    section.querySelector('#source-ranges').textContent = times.join(' / ');
    render(0);
    setVideo();
  }
  run.onclick = () => {
    if (animation) return pause();
    if (+range.value===last) seek(0);
    base = +range.value;
    start = performance.now();
    run.textContent = 'Pausar';
    if (toggle.checked) {
      video.playbackRate = +rate.value;
      video.play().catch(error => { if (error.name !== 'AbortError') fallback(); });
    }
    animation = requestAnimationFrame(tick);
  };
  video.onerror = fallback;
  rate.onchange = () => {
    base = +range.value;
    start = performance.now();
    if (toggle.checked) video.playbackRate = +rate.value;
  };
  range.oninput = () => seek(+range.value);
  toggle.onchange = setVideo;
  picker.onchange = choose;
  section.querySelectorAll('[data-frame],[data-step]').forEach(button => {
    button.onclick = () => seek(Number(button.dataset.frame ?? (+range.value + Number(button.dataset.step))));
  });
  document.addEventListener('visibilitychange', () => { if (document.hidden) pause(); });
  new MutationObserver(() => { if (section.closest('[hidden]')) pause(); })
    .observe(document.getElementById('panel-densidade'), {attributes:true, attributeFilter:['hidden']});
  choose();
})();
