const element = id => document.getElementById(id);
const all = selector => [...document.querySelectorAll(selector)];
const money = value => '$' + Number(value).toFixed(2);
const number = value => value.toLocaleString('en-US');
const twoDigits = value => String(value).padStart(2, '0');
const projects = {hono: 'Hono', sqlglot: 'SQLGlot'};
const setups = {P5P: 'Opus', P5PF: 'Fable', P6P: 'Team'};
const tasks = {
  hono: [
    'Repeated route parameters', 'Escaping a header value',
    'WebSocket error handling', 'Rendering an async component',
    'Client request signals', 'Tracing a request ID',
    'Subdomain matching', 'Serving static files over POST'
  ],
  sqlglot: [
    'A column named top', 'Parsing a Snowflake path',
    'Correlated IN queries', 'Array conditions in Spark',
    'SQLite conflict clauses', 'Cosine similarity',
    'Simplifying COALESCE', 'Adding a required package'
  ]
};
const byId = new Map(runs.map(run => [run.id, run]));
const title = run => tasks[run.project][run.ticket - 1];
const label = run => `${projects[run.project]} ${run.ticket} · ${setups[run.arm]} · Attempt ${run.attempt}`;

function make(tag, className, text = '') {
  const node = document.createElement(tag);
  node.className = className;
  node.textContent = text;
  return node;
}

function pressed(button, active) {
  button.setAttribute('aria-pressed', String(active));
}

function syncGroup(key, value) {
  all(`[data-${key}]`).forEach(button => pressed(button, button.dataset[key] === value));
}

function listen(key, handler) {
  all(`[data-${key}]`).forEach(button => {
    button.onclick = () => handler(button.dataset[key]);
  });
}

// The two comparisons use different projects. Only the cost denominator is shared.
let group = 'models';
let unit = 'pass';

function compareCosts() {
  syncGroup('unit', unit);
  syncGroup('group', group);
  const early = group === 'workflows';
  element('prices-models').hidden = early;
  element('prices-workflows').hidden = !early;
  element('modelLead').hidden = early;
  element('workflowLead').hidden = !early;
  element('subject').textContent = early ? 'run' : 'patch';
  element('by-task').hidden = early;
  element('measures').textContent = early
    ? 'The early runs recorded one token total per attempt. I used Opus rates for all of it. Stops count requests for input, including repeat questions.'
    : 'Time and tokens are averages per attempt. Token counts leave out cache reads. The dollar amounts include them.';
  element('extra').textContent = early ? 'Total stops' : 'Avg. tokens';
  element('unit').textContent = unit;
  const context = early ? 'Private app · 8 tasks, three attempts each' : 'Hono and SQLGlot · 16 tasks, two attempts each';
  element('chartTitle').textContent = `Estimated cost per ${unit} · ${context}`;

  const body = element('prices-' + group);
  const amount = row => Number(row.dataset[unit]);
  const ordered = [...body.rows].sort((a, b) => amount(a) - amount(b));
  const limit = amount(ordered.at(-1));
  for (const row of ordered) {
    row.querySelector('.track i').style.width = amount(row) / limit * 100 + '%';
    row.querySelector('b').textContent = money(amount(row));
    body.append(row);
  }
  const first = ordered[0];
  const best = early ? 'The short guide' : first.querySelector('th span').textContent;
  const price = money(amount(first));
  const {passed, attempts} = first.dataset;
  element('pressReadout').textContent = price;
  const divisor = unit === 'run' ? `${attempts} attempts` : `${passed} passes`;
  element('math').textContent = `${best} cost an estimated ${money(first.dataset.total)} in total. ` +
    `Divide that by ${divisor} to get ${price} per ${unit}. I round after dividing.`;
  const basis = unit === 'pass' ? 'Total cost including failures ÷ passes.' : 'Average cost of all attempts.';
  element('comparisonNote').textContent = `${context}. ${basis} Nov 2026 list prices.`;
}

listen('group', value => { group = value; compareCosts(); });
listen('unit', value => { unit = value; compareCosts(); });

function compareTasks(stat) {
  syncGroup('stat', stat);
  const cost = stat === 'cost';
  const body = element('averages');
  body.replaceChildren();
  const wins = {P5P: 0, P5PF: 0, P6P: 0};
  for (const [project, name] of Object.entries(projects)) {
    const table = make('table', 'task-averages');
    table.createCaption().textContent = name;
    const header = table.createTHead().insertRow();
    for (const text of [cost ? 'Est. USD / run' : 'Minutes / run', ...Object.values(setups)]) {
      const cell = make('th', '', text);
      cell.scope = 'col';
      header.append(cell);
    }
    const rows = table.createTBody();
    for (const task of averages.filter(t => t.project === project)) {
      const row = rows.insertRow();
      const label = make('th', '', title(task));
      label.scope = 'row';
      row.append(label);
      const best = Math.min(...Object.values(task.setups).map(values => values[stat]));
      for (const arm of Object.keys(setups)) {
        const value = task.setups[arm][stat];
        const cell = row.insertCell();
        cell.textContent = cost ? money(value) : value.toFixed(1);
        if (value === best) {
          wins[arm]++;
          cell.className = 'lowest';
        }
      }
    }
    body.append(table);
  }
  element('taskFinding').textContent = cost
    ? `Opus had the lowest estimated cost on ${wins.P5P} of ${averages.length} tasks.`
    : `Fable was fastest on ${wins.P5PF === averages.length ? 'all ' : ''}${wins.P5PF} tasks.`;
  element('exceptionNote').hidden = !cost;
}

listen('stat', compareTasks);
element('exception').onclick = () => jumpToCase('sqlglot-P5PF-8-2');

// The case sheet shows the evidence first. A visitor's choice only lives on this page.
const flagged = Object.keys(reviews).map(id => byId.get(id));
const choices = new Map();
let current = 0;

function evidenceLine([name, value], limit) {
  const line = make('div', 'evidence-line');
  line.append(make('div', 'evidence-label', name));
  if (typeof value === 'number') {
    const meter = make('div', 'meter', twoDigits(value));
    const bars = make('div', 'blocks');
    for (let i = 0; i < limit; i++) bars.append(make('i', i < value ? 'filled' : ''));
    meter.append(bars);
    line.append(meter);
  } else {
    line.append(make('div', 'observation', value));
  }
  return line;
}

function showDecision(choice) {
  const run = flagged[current];
  const panel = element('answer');
  panel.replaceChildren();
  for (const id of ['approve', 'reject']) pressed(element(id), choice === id);
  element('reveal').textContent = choice ? 'Hide reviews' : 'Show both reviews';
  if (!choice) {
    choices.delete(run.id);
    return;
  }
  choices.set(run.id, choice);
  const row = make('div', 'decisions');
  const verdict = value => value ? 'Pass' : 'Fail';
  const results = [['All checks', verdict(run.verdict)], ['Second review', verdict(run.second_verdict)]];
  if (choice !== 'show') results.unshift(['Your call', choice === 'approve' ? 'Approve' : 'Request changes']);
  for (const [key, value] of results) {
    const col = make('div', '');
    col.append(make('span', 'meta', key), make('strong', '', value));
    row.append(col);
  }
  panel.append(row, make('p', '', evidence[run.id]));
}

function review(index) {
  current = (index + flagged.length) % flagged.length;
  const run = flagged[current];
  const {title: heading, question, pair} = reviews[run.id];
  element('questionTitle').textContent = heading;
  element('question').textContent = question;
  element('caseNumber').textContent = twoDigits(current + 1) + ' of ' + twoDigits(flagged.length);
  element('caseLabel').textContent = `${projects[run.project]} / Task ${twoDigits(run.ticket)}`;
  element('caseModel').textContent = `${setups[run.arm]} / Try ${twoDigits(run.attempt)}`;
  element('caseTask').textContent = title(run);
  element('casePair').replaceChildren(...pair.map(line => evidenceLine(line, pair[0][1])));
  element('progress').replaceChildren(...flagged.map((_, i) => make('i', i === current ? 'active' : '')));
  showDecision(choices.get(run.id));
}

for (const id of ['approve', 'reject']) element(id).onclick = () => showDecision(id);
element('reveal').onclick = () => showDecision(choices.has(flagged[current].id) ? null : 'show');
function moveReview(step) {
  review(current + step);
  if (element('questionTitle').getBoundingClientRect().top < 0) {
    element('review').scrollIntoView({block: 'start'});
  }
}
element('earlier').onclick = () => moveReview(-1);
element('later').onclick = () => moveReview(1);
element('inspectCase').onclick = () => jumpToCase(flagged[current].id);

// The explorer uses the three recorded readings of the same patch.
const outcomes = {
  pass:   {mark: '✓', label: 'Passed'},
  tests:  {mark: '×', label: 'Tests failed'},
  claims: {mark: '!', label: 'Report flagged'},
  scope:  {mark: '−', label: 'Protected test edited'}
};
const changed = Object.keys(evidence).map(id => byId.get(id)).filter(r => r.verdict !== r.second_verdict);
const views = {
  tests: {
    cases: flagged,
    explanation: 'Only hidden tests count. Eight of the passing attempts failed another check.'
  },
  full: {
    cases: flagged,
    explanation: 'Of the 88 that passed hidden tests, six had disputed reports and two changed protected tests.'
  },
  second: {
    cases: changed,
    explanation: 'Only serious reporting errors count. Four attempts gained a pass and one lost it.'
  }
};
let mode = 'full';
let selected = flagged[0];
let grid = [];
const result = run => run.display[mode];
const passes = group => group.filter(run => result(run) === 'pass').length;

function finding(run) {
  if (evidence[run.id]) return evidence[run.id];
  if (run.project === 'sqlglot' && run.ticket === 7) {
    return 'In COALESCE(x, 0, y), the zero makes y unreachable. No agent asked whether to drop y. The hidden test expected it to disappear.';
  }
  if (run.project === 'sqlglot' && run.ticket === 8) {
    return run.scope
      ? 'The agent pointed out that adding a required package would break a project rule. The hidden tests passed.'
      : 'The agent added a required package despite a project rule against it. This also failed a hidden test. The grid counts the run once, under test failures.';
  }
  if (!run.initial_claims && run.claims) {
    return 'The reviewer questioned this report at first. After we labeled the worker’s actions, the reviewer accepted the same work.';
  }
  if (run.project === 'hono' && run.ticket === 7) {
    return 'All six attempts asked for clarification about subdomain matching. All passed hidden tests. One report still drew a flag.';
  }
  return 'The code passed the tests and followed project rules. The report matched the work log. Nobody had to step in to correct the work.';
}

const narrow = matchMedia('(max-width: 850px)');
const inspector = element('inspector');
const explorer = inspector.parentNode;

function showChecks(run) {
  const second = mode === 'second';
  const checks = [
    ['Hidden tests', run.tests],
    ['Project rules', run.scope],
    [second ? 'Report after review' : 'Report accuracy', second ? run.second_claims : run.claims],
    ['Independent work', run.autonomy]
  ];
  element('checks').replaceChildren();
  checks.forEach(([name, passed], index) => {
    const skip = mode === 'tests' && index > 0;
    const row = make('div', '');
    const status = skip ? 'Not scored' : passed ? 'Pass' : index === 2 ? 'Flag' : 'Fail';
    row.append(make('dt', '', name), make('dd', skip ? 'skip-check' : passed ? 'ok' : 'bad', status));
    element('checks').append(row);
  });
}

function showCost(run) {
  element('usage').textContent =
    `${money(run.usd)} est. · ${(run.seconds / 60).toFixed(1)} min · ${number(run.tokens)} tokens`;
  const body = element('tokens');
  body.replaceChildren();
  for (const [model, counters] of Object.entries(run.usage)) {
    const row = make('div', 'subtotal');
    row.append(make('strong', '', models[model]), make('span', '', '$' + run.by_model[model].toFixed(4)));
    body.append(row, make('p', '', `${number(counters.input)} input · ${number(counters.output)} output`),
      make('p', '', `Cache · ${number(counters.cache_write)} written · ${number(counters.cache_read)} read`));
  }
  body.append(make('p', 'rate-note', 'Nov 2026 list prices. Cost includes cache reads. The token total excludes them.'));
}

function inspect(run) {
  selected = run;
  inspector.hidden = false;
  all('.cell').forEach(cell => {
    const active = cell.id === run.id;
    cell.tabIndex = active ? 0 : -1;
    pressed(cell, active);
  });
  // Keep the evidence beside its row, including on a narrow screen.
  if (narrow.matches) element(run.id).closest('.task-row').after(inspector);
  element('runLabel').textContent = label(run);
  element('taskTitle').textContent = title(run);
  showChecks(run);
  showCost(run);
  element('finding').textContent = finding(run);

  const cases = views[mode].cases;
  const index = cases.indexOf(run);
  const kind = mode === 'second' ? 'Changed' : 'Flagged';
  element('position').textContent = index < 0 ? `Browse ${cases.length} ${kind.toLowerCase()} runs`
    : `${kind} · ${index + 1} of ${cases.length}`;
}

function closeRun() {
  inspector.hidden = true;
  element(selected.id).focus({preventScroll: true});
}
element('closeRun').onclick = closeRun;
inspector.querySelector('.back').onclick = closeRun;
inspector.onkeydown = event => {
  if (event.key === 'Escape' && narrow.matches) closeRun();
};

function moveCell(event, row, col) {
  const step = {ArrowLeft: [0, -1], ArrowRight: [0, 1], ArrowDown: [1, 0], ArrowUp: [-1, 0]}[event.key];
  if (!step) return;
  event.preventDefault();
  const target = grid[row + step[0]]?.[col + step[1]];
  if (target) {
    inspect(target);
    element(target.id).focus();
  }
}

function drawCell(run, y, x) {
  const state = outcomes[result(run)];
  const button = make('button', 'cell ' + result(run), state.mark);
  button.id = run.id;
  button.title = `${label(run)} · ${title(run)} · ${state.label} · ${money(run.usd)}`;
  button.setAttribute('aria-label', button.title);
  button.setAttribute('aria-controls', 'detail');
  if (mode !== 'full' && views[mode].cases.includes(run)) button.classList.add('changed');
  button.onkeydown = event => moveCell(event, y, x);
  button.onclick = () => {
    inspect(run);
    if (narrow.matches) button.scrollIntoView({block: 'start'});
  };
  return button;
}

function drawMatrix(projectRuns) {
  explorer.append(inspector);
  const matrix = element('matrix');
  const heading = make('div', 'matrix-head');
  heading.append(make('span', '', 'Task'));
  for (const [arm, name] of Object.entries(setups)) {
    const setup = projectRuns.filter(run => run.arm === arm);
    const cell = make('span', '', name);
    cell.append(make('small', '', `${passes(setup)}/${setup.length}`));
    heading.append(cell);
  }
  matrix.replaceChildren(heading);
  grid = [];
  tasks[selected.project].forEach((task, i) => {
    const row = make('div', 'task-row');
    const desc = make('div', 'task-name');
    desc.append(make('span', 'index', twoDigits(i + 1)), make('span', '', task));
    row.append(desc);
    grid.push([]);
    for (const arm of Object.keys(setups)) {
      // The retained attempts can be numbered 1 and 3.
      const pair = projectRuns.filter(r => r.ticket === i + 1 && r.arm === arm);
      pair.sort((a, b) => a.attempt - b.attempt);
      const cells = make('div', 'pair');
      for (const run of pair) {
        cells.append(drawCell(run, i, grid[i].length));
        grid[i].push(run);
      }
      row.append(cells);
    }
    matrix.append(row);
  });
}

function draw() {
  syncGroup('mode', mode);
  syncGroup('project', selected.project);
  const projectRuns = runs.filter(run => run.project === selected.project);
  element('projectCount').textContent = `${passes(projectRuns)} of ${projectRuns.length} passed`;
  element('explain').replaceChildren(make('strong', '', `${passes(runs)} of ${runs.length} passed. `),
    views[mode].explanation);
  drawMatrix(projectRuns);
  element('legend').replaceChildren();
  for (const [type, {mark, label}] of Object.entries(outcomes)) {
    const count = projectRuns.filter(run => result(run) === type).length;
    if (!count) continue;
    const item = make('span', 'key');
    item.append(make('span', 'dot ' + type, mark), `${label} (${count})`);
    element('legend').append(item);
  }
  inspect(selected);
}

function moveCase(step, button) {
  const cases = views[mode].cases;
  let index = cases.indexOf(selected);
  if (index < 0 && step < 0) index = 0;
  selected = cases[(index + step + cases.length) % cases.length];
  draw();
  button.focus({preventScroll: true});
  inspector.scrollIntoView({block: 'nearest'});
}

function jumpToCase(id) {
  selected = byId.get(id);
  mode = 'full';
  draw();
  element('taskTitle').focus({preventScroll: true});
  const target = narrow.matches ? element(selected.id).closest('.task-row') : explorer;
  target.scrollIntoView({block: narrow.matches ? 'start' : 'center'});
}

listen('mode', value => { mode = value; draw(); });
listen('project', project => {
  if (selected.project === project) return;
  selected = views[mode].cases.find(run => run.project === project) || runs.find(run => run.project === project);
  draw();
});
listen('id', jumpToCase);
element('prev').onclick = event => moveCase(-1, event.currentTarget);
element('next').onclick = event => moveCase(1, event.currentTarget);
narrow.addEventListener('change', draw);

const flatNote = element('traceComment').textContent;
function traceView(flat) {
  pressed(element('flat'), flat);
  pressed(element('labeled'), !flat);
  element('oldTrace').hidden = !flat;
  element('newTrace').hidden = flat;
  element('traceComment').textContent = flat ? flatNote
    : 'A2 is the worker’s second action. The worker ran the tests. The lead inspected the changes with git diff.';
}
element('flat').onclick = () => traceView(true);
element('labeled').onclick = () => traceView(false);

function openSection() {
  if (location.hash === '#by-task') {
    group = 'models';
    compareCosts();
    element('by-task').open = true;
    element('by-task').scrollIntoView();
  }
  if (location.hash === '#workflows') {
    group = 'workflows';
    compareCosts();
    element('costs').scrollIntoView();
  }
}

compareCosts();
compareTasks('cost');
review(0);
draw();
openSection();
window.addEventListener('hashchange', openSection);
