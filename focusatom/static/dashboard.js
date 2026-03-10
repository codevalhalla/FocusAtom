async function refreshGlobalCounter() {
  try {
    const response = await fetch('/api/global-focus');
    if (!response.ok) {
      return;
    }
    const data = await response.json();
    const counterEl = document.getElementById('global-counter');
    if (counterEl) {
      counterEl.textContent = data.active_focus_sessions;
    }
  } catch (error) {
    console.error('Could not update global counter:', error);
  }
}

refreshGlobalCounter();
setInterval(refreshGlobalCounter, 15000);
