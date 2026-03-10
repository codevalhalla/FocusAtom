const timerEl = document.getElementById('focus-timer');
const pauseBtn = document.getElementById('pause-btn');

let paused = false;
let pausedAccumulatedMs = 0;
let pausedAt = null;

function updateTimer() {
  if (!timerEl) return;
  const startDate = new Date(timerEl.dataset.start);
  const now = new Date();

  const pauseOffset = paused ? (now - pausedAt) : 0;
  const elapsedMs = Math.max(0, now - startDate - pausedAccumulatedMs - pauseOffset);
  const totalSeconds = Math.floor(elapsedMs / 1000);

  const hours = String(Math.floor(totalSeconds / 3600)).padStart(2, '0');
  const minutes = String(Math.floor((totalSeconds % 3600) / 60)).padStart(2, '0');
  const seconds = String(totalSeconds % 60).padStart(2, '0');

  timerEl.textContent = `${hours}:${minutes}:${seconds}`;
}

if (pauseBtn) {
  pauseBtn.addEventListener('click', () => {
    paused = !paused;
    if (paused) {
      pausedAt = new Date();
      pauseBtn.textContent = 'Resume';
    } else {
      pausedAccumulatedMs += new Date() - pausedAt;
      pausedAt = null;
      pauseBtn.textContent = 'Pause';
    }
  });
}

updateTimer();
setInterval(updateTimer, 1000);
