const STORAGE_KEY = 'daymark-habits-v1';
const TONES = ['sage', 'peach', 'blue', 'lilac'];
const MARKS = ['✳', '◒', '⌁', '✦'];
const CIRCUMFERENCE = 2 * Math.PI * 45;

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

function renderWeek() {
  const today = new Date();
  const days = Array.from({ length: 7 }, (_, index) => shiftDate(today, index - 6));
  const checkIns = days.map((day) => habits.reduce((sum, habit) => sum + Number(habit.completions.includes(dateKey(day))), 0));
  const max = Math.max(habits.length, 1);
  document.querySelector('#week-chart').innerHTML = days.map((day, index) => {
    const isToday = index === 6;
    const percent = checkIns[index] === 0 ? 5 : Math.max(12, (checkIns[index] / max) * 100);
    const weekday = new Intl.DateTimeFormat(undefined, { weekday: 'short' }).format(day);
    return `<div class="day-column${isToday ? ' is-today' : ''}" title="${checkIns[index]} of ${habits.length} habits checked in">
      <div class="day-bar-wrap"><span class="day-bar" style="height:${percent}%"></span></div>
      <span class="day-label">${escapeHtml(weekday.slice(0, 1))}</span>
    </div>`;
  }).join('');
  document.querySelector('#week-total').textContent = String(checkIns.reduce((sum, count) => sum + count, 0));
}

function render() {
  const now = new Date();
  const today = dateKey(now);
  document.querySelector('#today-date').textContent = new Intl.DateTimeFormat(undefined, {
    weekday: 'long', month: 'long', day: 'numeric',
  }).format(now);
  renderHabits(today);
  renderProgress(today);
  renderWeek();
}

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
