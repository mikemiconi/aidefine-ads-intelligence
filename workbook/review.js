'use strict';
(() => {
  const byId = id => document.getElementById(id);
  const write = (id, value) => { byId(id).textContent = value; };
  const make = (name, value) => {
    const node = document.createElement(name);
    node.textContent = String(value).replace(/(\d) €/g, '$1\u00a0€');
    return node;
  };
  const list = JSON.parse(byId('cases').textContent);
  const exercises = list.map(data => ({
    data, picks: {}, first: null, submitted: false, step: 0, reviewing: false,
  }));
  const select = /** @type {HTMLSelectElement} */ (byId('case'));
  const next = /** @type {HTMLButtonElement} */ (byId('go'));
  const meter = /** @type {HTMLProgressElement} */ (byId('meter'));
  const answers = byId('answers');
  const quiz = byId('quiz');
  const result = byId('result');
  const activity = byId('activity');
  let session = exercises[0];
  const closed = key => { byId(key).removeAttribute('open'); };
  const focusActivity = id => {
    byId(id).focus({preventScroll: true});
    if (activity.getBoundingClientRect().top < 0 || window.innerWidth <= 860) {
      activity.scrollIntoView({block: 'start'});
    }
  };
  const needs = s => s.data.groups.findIndex(g => !Object.hasOwn(g.options, s.picks[g.letter]));
  function progress() {
    const {data, picks, step} = session;
    const group = data.groups[step];
    const value = Object.keys(picks).length;
    meter.max = data.groups.length;
    meter.value = value;
    write('progress', 'Scelta ' + (step + 1) + ' di ' + data.groups.length);
    next.disabled = !picks[group.letter];
    write('go', step === data.groups.length - 1 || (session.first && needs(session) < 0)
      ? 'Verifica le scelte' : 'Avanti');
  }
  function showStep(moveFocus) {
    const {data, step, picks, first} = session;
    const group = data.groups[step];
    result.hidden = true;
    quiz.hidden = false;
    write('attempt', first ? 'Correzione assistita' : 'Primo tentativo');
    write('question', group.title);
    write('subtitle', 'Scegli una risposta. ' + group.weight + ' punti.');
    byId('back').hidden = step === 0;
    answers.replaceChildren();
    for (const [code, label] of Object.entries(group.options)) {
      const row = document.createElement('label');
      row.className = 'option';
      const input = document.createElement('input');
      input.type = 'radio';
      input.name = group.letter;
      input.value = code;
      input.checked = picks[group.letter] === code;
      input.addEventListener('change', () => {
        picks[group.letter] = code;
        progress();
      });
      row.append(make('b', code), make('span', label), input);
      answers.append(row);
    }
    progress();
    if (moveFocus) focusActivity('question');
  }
  function evaluate(data, picks) {
    const mask = data.groups.map(g => picks[g.letter] === g.expected ? '1' : '0').join('');
    const warnings = data.groups.flatMap(g => {
      const code = picks[g.letter], entry = g.warnings[code];
      return entry ? [{code, type: entry[0], reason: entry[1]}] : [];
    });
    return {points: data.totals[mask], warnings};
  }
  function showResult(moveFocus) {
    const {data, picks, first, reviewing} = session;
    const {points, warnings} = evaluate(data, picks);
    const complete = points === 100 && !warnings.length;
    const original = evaluate(data, first);
    result.hidden = false;
    quiz.hidden = true;
    result.dataset.tone = warnings.length ? 'stop' : complete ? 'done' : 'review';
    write('verdict', warnings.length ? 'Errore critico sul budget'
      : complete ? (reviewing ? 'Risposta corretta con aiuto' : 'Tutte le scelte corrette')
        : 'Risposta da rivedere');
    write('round', reviewing ? 'Correzione assistita' : 'Primo tentativo');
    write('mode', 'Caso ' + data.id + ' · ' + data.mode);
    write('grade', points + '/100');
    write('safety', warnings.length ? 'Decisione da correggere prima di procedere.' : 'Nessun errore critico di budget.');
    const changes = data.groups.filter(g => first[g.letter] !== picks[g.letter])
      .map(g => first[g.letter] + ' → ' + picks[g.letter]);
    write('history', reviewing ? 'Primo tentativo · ' + original.points + '/100 · ' +
      (original.warnings.length ? 'Errore critico' : 'Nessun errore critico') + '. ' +
      (changes.length ? changes.join(', ') : 'Nessuna modifica.') : '');
    const alert = byId('warning');
    alert.replaceChildren();
    for (const item of warnings) {
      const p = document.createElement('p');
      p.append(make('strong', 'Rivedi ' + item.code), make('span', item.reason));
      alert.append(p);
    }
    write('cap', data.cap + ' €');
    write('authorized', data.authorized + ' €');
    write('formula', data.formula.replace(/(\d) €/g, '$1\u00a0€'));
    write('follow', '«' + data.next.replace(/(\d) €/g, '$1\u00a0€') + '»');
    const retry = byId('retry');
    const different = byId('different');
    const firstError = data.groups.find(g => picks[g.letter] !== g.expected);
    retry.hidden = complete;
    retry.textContent = firstError ? 'Rivedi la scelta ' + (warnings[0]?.code[0] || firstError.letter) : '';
    const candidate = exercises.find(s => !s.first && !Object.keys(s.picks).length);
    different.hidden = !candidate || warnings.length > 0;
    if (candidate) {
      different.className = complete ? 'primary' : 'secondary';
      different.textContent = 'Prova il caso ' + candidate.data.id;
      different.onclick = () => openCase(candidate, true);
    }
    const rows = byId('rows');
    rows.replaceChildren();
    for (const g of data.groups) {
      const code = picks[g.letter];
      const missed = code !== g.expected;
      const row = document.createElement('li');
      if (missed) row.dataset.missed = 'yes';
      row.append(make('b', g.title + ' · ' + (missed ? '0' : g.weight) + '/' + g.weight),
        'Hai scelto ' + code + ' · ' + g.options[code]);
      if (missed) row.append(make('span', 'Correzione ' + g.expected + ' · ' + g.options[g.expected]));
      if (g.warnings[code]) row.append(make('span', g.warnings[code][0]));
      rows.append(row);
    }
    closed('breakdown');
    if (moveFocus) focusActivity('verdict');
  }
  function openCase(target, moveFocus) {
    session = target;
    const d = target.data;
    select.value = d.id;
    write('amount', d.request + ' €');
    write('time', d.periods);
    write('window', d.windows);
    write('limits', d.limits);
    write('raw', d.raw);
    closed('more');
    const metrics = byId('metrics');
    metrics.replaceChildren();
    for (const [key, value] of d.metrics) {
      const pair = document.createElement('div');
      pair.append(make('dt', key), make('dd', value));
      metrics.append(pair);
    }
    if (session.submitted) showResult(false);
    else showStep(false);
    if (moveFocus) {
      select.focus({preventScroll: true});
      window.scrollTo(0, 0);
    }
  }
  byId('choices').addEventListener('submit', event => {
    event.preventDefault();
    if (session.submitted || next.disabled) return;
    if (session.step + 1 < session.data.groups.length && !(session.first && needs(session) < 0)) {
      session.step++;
      showStep(true);
      return;
    }
    const missing = needs(session);
    if (missing !== -1) {
      session.step = missing;
      showStep(true);
      return;
    }
    if (!session.first) session.first = Object.freeze({...session.picks});
    session.submitted = true;
    showResult(true);
  });
  byId('back').addEventListener('click', () => {
    if (session.step > 0) session.step--;
    showStep(true);
  });
  byId('retry').addEventListener('click', () => {
    const {data, picks} = session;
    const wrong = data.groups.filter(g => picks[g.letter] !== g.expected);
    if (!wrong.length) return;
    const priority = wrong.find(g => g.warnings[picks[g.letter]]) || wrong[0];
    session.step = data.groups.indexOf(priority);
    session.submitted = false;
    session.reviewing = true;
    delete session.picks[priority.letter];
    showStep(true);
  });
  for (const {data} of exercises) {
    select.add(new Option('Caso ' + data.id + ' · ' + data.mode, data.id));
  }
  select.addEventListener('change', () => openCase(exercises[select.selectedIndex], true));
  openCase(session, false);
})();
