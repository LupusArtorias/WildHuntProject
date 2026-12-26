(function () {
  const button = document.getElementById('theme-toggle');
  if (!button) return;

  function applyTheme(mode) {
    const isDark = mode === 'dark';
    document.body.classList.toggle('dark-mode', isDark);
    document.body.classList.toggle('light-mode', !isDark);
    button.textContent = isDark ? 'Switch to Light Mode' : 'Switch to Dark Mode';
  }

  let savedTheme;
  try {
    savedTheme = localStorage.getItem('whp_theme');
  } catch {
    // The theme can still be changed for this page.
  }

  const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
  applyTheme(savedTheme || (prefersDark ? 'dark' : 'light'));

  button.addEventListener('click', () => {
    const next = document.body.classList.contains('dark-mode') ? 'light' : 'dark';
    applyTheme(next);
    try {
      localStorage.setItem('whp_theme', next);
    } catch {
      // The current selection still applies until the page is reloaded.
    }
  });

  button.hidden = false;
})();
