const STORAGE_KEY = 'daymark-habits-v1';
const TONES = ['sage', 'peach', 'blue', 'lilac'];
const MARKS = ['✳', '◒', '⌁', '✦'];
const CIRCUMFERENCE = 2 * Math.PI * 45;
let selectedPeriod = 'week';

const listElement = document.querySelector('#habit-list');
const formElement = document.querySelector('#habit-form');
const nameInput = document.querySelector('#habit-name');
const addToggle = document.querySelector('#add-toggle');
const installButton = document.querySelector('#install-button');
let pendingInstallPrompt = null;

function dateKey(date) {
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, '0');
  const day = String(date.getDate()).padStart(2, '0');
  return `${year}-${month}-${day}`;
}

function shiftDate(date, amount) {
  const shifted = new Date(date.getFullYear(), date.getMonth(), date.getDate());
  shifted.setDate(shifted.getDate() + amount);
  return shifted;
}

function makeId() {
  return globalThis.crypto?.randomUUID?.() ?? `habit-${Date.now()}-${Math.random().toString(16).slice(2)}`;
}

function starterHabits() {
  return [
    { id: makeId(), name: 'Read for 15 minutes', tone: 'sage', mark: '▤', completions: [] },
    { id: makeId(), name: 'Take a short walk', tone: 'peach', mark: '↗', completions: [] },
    { id: makeId(), name: 'Stretch for 5 minutes', tone: 'blue', mark: '〰', completions: [] },
  ];
}

function loadHabits() {
  try {
    const saved = localStorage.getItem(STORAGE_KEY);
    if (saved === null) {
      const initial = starterHabits();
      localStorage.setItem(STORAGE_KEY, JSON.stringify(initial));
      return initial;
    }
    const parsed = JSON.parse(saved);
    if (!Array.isArray(parsed)) return starterHabits();
    return parsed.filter((habit) => habit && typeof habit.id === 'string' && typeof habit.name === 'string')
      .map((habit) => ({
        id: habit.id,
        name: habit.name.slice(0, 50),
        tone: TONES.includes(habit.tone) ? habit.tone : 'sage',
        mark: typeof habit.mark === 'string' ? habit.mark : '✳',
        completions: Array.isArray(habit.completions) ? habit.completions.filter((day) => /^\d{4}-\d{2}-\d{2}$/.test(day)) : [],
      }));
  } catch {
    return starterHabits();
  }
}

let habits = loadHabits();

function saveHabits() {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(habits));
  } catch {
    // The app remains usable for this session if browser storage is unavailable.
  }
}

function escapeHtml(value) {
  return value.replace(/[&<>"']/g, (character) => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
  })[character]);
}

function currentStreak(habit, today) {
  const completedDays = new Set(habit.completions);
  let cursor = completedDays.has(today) ? new Date() : shiftDate(new Date(), -1);
  let streak = 0;
  while (completedDays.has(dateKey(cursor))) {
    streak += 1;
    cursor = shiftDate(cursor, -1);
  }
  return streak;
}

function renderHabits(today) {
  if (habits.length === 0) {
    listElement.innerHTML = '<div class="empty-state"><span class="empty-icon" aria-hidden="true">✿</span><strong>A little space for a new habit.</strong><span>Add one small thing you would like to do today.</span></div>';
    return;
  }

  listElement.innerHTML = habits.map((habit, index) => {
    const done = habit.completions.includes(today);
    const streak = currentStreak(habit, today);
    const tone = TONES.includes(habit.tone) ? habit.tone : TONES[index % TONES.length];
    const mark = habit.mark || MARKS[index % MARKS.length];
    return `<article class="habit-card${done ? ' is-done' : ''}">
      <button class="check-button" type="button" role="checkbox" aria-checked="${done}" aria-label="${done ? 'Mark incomplete' : 'Complete'} ${escapeHtml(habit.name)}" data-action="toggle" data-id="${escapeHtml(habit.id)}">
        ${done ? '<svg viewBox="0 0 20 20" fill="none" aria-hidden="true"><path d="m4.5 10.2 3.5 3.4 7.5-7.3" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="2.2"/></svg>' : ''}
      </button>
      <span class="habit-mark tone-${tone}" aria-hidden="true">${escapeHtml(mark)}</span>
      <span class="habit-copy"><span class="habit-name">${escapeHtml(habit.name)}</span><span class="habit-meta">${done ? 'Done for today — nicely done!' : 'A small step still counts.'}</span></span>
      ${streak ? `<span class="habit-streak" title="Current streak"><span class="flame" aria-hidden="true">♨</span>${streak} day${streak === 1 ? '' : 's'}</span>` : ''}
      <button class="delete-button" type="button" aria-label="Remove ${escapeHtml(habit.name)}" title="Remove habit" data-action="remove" data-id="${escapeHtml(habit.id)}">×</button>
    </article>`;
  }).join('');
}

function renderProgress(today) {
  const completed = habits.filter((habit) => habit.completions.includes(today)).length;
  const total = habits.length;
  const ratio = total ? completed / total : 0;
  document.querySelector('#complete-count').textContent = String(completed);
  document.querySelector('#total-count').textContent = String(total);
  document.querySelector('#progress-arc').style.strokeDasharray = String(CIRCUMFERENCE);
  document.querySelector('#progress-arc').style.strokeDashoffset = String(CIRCUMFERENCE * (1 - ratio));
  const caption = total === 0
    ? 'Add a habit to begin your day.'
    : completed === total
      ? 'You showed up for yourself today.'
      : completed === 0
        ? 'Your first check-in is waiting.'
        : `${total - completed} more ${total - completed === 1 ? 'habit' : 'habits'} to go at your pace.`;
  document.querySelector('#progress-caption').textContent = caption;
}

function periodData(today) {
  if (selectedPeriod === 'week' || selectedPeriod === 'month') {
    const length = selectedPeriod === 'week' ? 7 : 30;
    const days = Array.from({ length }, (_, index) => shiftDate(today, index - length + 1));
    const values = days.map((day) => habits.reduce((sum, habit) => sum + Number(habit.completions.includes(dateKey(day))), 0));
    const labels = days.map((day, index) => {
      if (selectedPeriod === 'week') return new Intl.DateTimeFormat(undefined, { weekday: 'short' }).format(day).slice(0, 1);
      return index % 5 === 0 || index === days.length - 1 ? String(day.getDate()) : '';
    });
    return { title: selectedPeriod === 'week' ? 'Weekly overview' : 'Monthly overview', range: selectedPeriod === 'week' ? 'Last 7 days' : 'Last 30 days', values, labels, expectedDays: length, activeDays: values.filter((value) => value > 0).length };
  }

  const values = [];
  const labels = [];
  for (let month = 1; month <= 12; month += 1) {
    const prefix = `${today.getFullYear()}-${String(month).padStart(2, '0')}-`;
    values.push(habits.reduce((sum, habit) => sum + habit.completions.filter((day) => day.startsWith(prefix)).length, 0));
    labels.push(month % 2 === 1 || month === 12 ? new Intl.DateTimeFormat(undefined, { month: 'short' }).format(new Date(today.getFullYear(), month - 1, 1)) : '');
  }
  const expectedDays = (Date.UTC(today.getFullYear(), today.getMonth(), today.getDate()) - Date.UTC(today.getFullYear(), 0, 1)) / 86400000 + 1;
  return { title: 'Yearly overview', range: `${today.getFullYear()} so far`, values, labels, expectedDays, activeDays: values.filter((value) => value > 0).length };
}

function renderAnalytics(today) {
  const chart = document.querySelector('#week-chart');
  const data = periodData(today);
  const total = data.values.reduce((sum, value) => sum + value, 0);
  const possible = habits.length * data.expectedDays;
  const rate = possible ? Math.round((total / possible) * 100) : 0;
  const max = Math.max(habits.length, ...data.values, 1);
  const todayIndex = selectedPeriod === 'year' ? today.getMonth() : data.values.length - 1;

  document.querySelector('#week-title').textContent = data.title;
  document.querySelector('#range-label').textContent = data.range;
  document.querySelector('#week-total').textContent = String(total);
  document.querySelector('#week-summary-text').textContent = selectedPeriod === 'year'
    ? `${data.activeDays} of 12 months active`
    : `${data.activeDays} of ${data.expectedDays} days active`;
  document.querySelector('#week-rate').textContent = `${rate}% complete`;
  chart.dataset.period = selectedPeriod;
  chart.style.setProperty('--bar-count', String(data.values.length));
  chart.setAttribute('aria-label', `${data.title}: ${total} habit check-ins, ${rate}% of planned habit days`);
  chart.innerHTML = data.values.map((value, index) => {
    const height = value === 0 ? 4 : Math.max(12, (value / max) * 100);
    const label = data.labels[index];
    const isToday = index === todayIndex;
    const unit = selectedPeriod === 'year' ? 'check-ins' : 'habits';
    return `<div class="day-column${isToday ? ' is-today' : ''}" title="${value} ${unit}${value === 1 ? '' : 's'}${isToday && selectedPeriod !== 'year' ? ' · today' : ''}">
      <div class="day-bar-wrap"><span class="day-bar" style="height:${height}%"></span></div>
      <span class="day-label">${escapeHtml(label)}</span>
    </div>`;
  }).join('');
  document.querySelectorAll('.period-tab').forEach((button) => {
    const active = button.dataset.period === selectedPeriod;
    button.classList.toggle('is-active', active);
    button.setAttribute('aria-pressed', String(active));
  });
}

function render() {
  const now = new Date();
  const today = dateKey(now);
  document.querySelector('#today-date').textContent = new Intl.DateTimeFormat(undefined, {
    weekday: 'long', month: 'long', day: 'numeric',
  }).format(now);
  renderHabits(today);
  renderProgress(today);
  renderAnalytics(now);
}

document.querySelector('#period-tabs').addEventListener('click', (event) => {
  const button = event.target.closest('button[data-period]');
  if (!button) return;
  selectedPeriod = button.dataset.period;
  renderAnalytics(new Date());
});

addToggle.addEventListener('click', () => {
  const willOpen = formElement.hidden;
  formElement.hidden = !willOpen;
  addToggle.setAttribute('aria-expanded', String(willOpen));
  if (willOpen) nameInput.focus();
});

document.querySelector('#form-cancel').addEventListener('click', () => {
  formElement.reset();
  formElement.hidden = true;
  addToggle.setAttribute('aria-expanded', 'false');
  addToggle.focus();
});

formElement.addEventListener('submit', (event) => {
  event.preventDefault();
  const name = nameInput.value.trim();
  if (!name) return;
  const index = habits.length;
  habits.push({
    id: makeId(),
    name: name.slice(0, 50),
    tone: TONES[index % TONES.length],
    mark: MARKS[index % MARKS.length],
    completions: [],
  });
  saveHabits();
  formElement.reset();
  formElement.hidden = true;
  addToggle.setAttribute('aria-expanded', 'false');
  render();
  addToggle.focus();
});

listElement.addEventListener('click', (event) => {
  const button = event.target.closest('button[data-action]');
  if (!button) return;
  const habit = habits.find((item) => item.id === button.dataset.id);
  if (!habit) return;

  if (button.dataset.action === 'toggle') {
    const today = dateKey(new Date());
    habit.completions = habit.completions.includes(today)
      ? habit.completions.filter((day) => day !== today)
      : [...habit.completions, today];
    saveHabits();
    render();
  }

  if (button.dataset.action === 'remove' && window.confirm(`Remove “${habit.name}” and its check-in history?`)) {
    habits = habits.filter((item) => item.id !== habit.id);
    saveHabits();
    render();
  }
});

window.addEventListener('beforeinstallprompt', (event) => {
  event.preventDefault();
  pendingInstallPrompt = event;
  installButton.hidden = false;
});

installButton.addEventListener('click', async () => {
  if (!pendingInstallPrompt) return;
  pendingInstallPrompt.prompt();
  await pendingInstallPrompt.userChoice;
  pendingInstallPrompt = null;
  installButton.hidden = true;
});

window.addEventListener('appinstalled', () => {
  pendingInstallPrompt = null;
  installButton.hidden = true;
});

if ('serviceWorker' in navigator && location.protocol !== 'file:') {
  window.addEventListener('load', () => {
    navigator.serviceWorker.register('./service-worker.js').catch(() => {});
  });
}

render();
