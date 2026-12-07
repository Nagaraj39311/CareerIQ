(() => {
  const storageKey = "careeriq_theme";
  const root = document.documentElement;
  let theme = localStorage.getItem(storageKey) === "dark" ? "dark" : "light";

  function toggleMarkup() {
    const nextTheme = theme === "dark" ? "light" : "dark";
    return `<button type="button" class="theme-toggle" data-theme-toggle aria-label="Switch to ${nextTheme} mode" title="Switch to ${nextTheme} mode" aria-pressed="${theme === "dark"}">
      <svg class="theme-icon-sun" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="4"></circle><path d="M12 2v2m0 16v2M4.93 4.93l1.42 1.42m11.3 11.3 1.42 1.42M2 12h2m16 0h2M4.93 19.07l1.42-1.42m11.3-11.3 1.42-1.42"></path></svg>
      <svg class="theme-icon-moon" viewBox="0 0 24 24" aria-hidden="true"><path d="M20.2 15.1A8.5 8.5 0 0 1 8.9 3.8 8.5 8.5 0 1 0 20.2 15.1Z"></path></svg>
    </button>`;
  }

  function updateButtons() {
    const nextTheme = theme === "dark" ? "light" : "dark";
    document.querySelectorAll("[data-theme-toggle]").forEach(button => {
      button.setAttribute("aria-label", `Switch to ${nextTheme} mode`);
      button.setAttribute("title", `Switch to ${nextTheme} mode`);
      button.setAttribute("aria-pressed", String(theme === "dark"));
    });
  }

  function applyTheme(nextTheme, persist = false) {
    theme = nextTheme === "dark" ? "dark" : "light";
    root.dataset.theme = theme;
    updateButtons();
    if (persist) localStorage.setItem(storageKey, theme);
  }

  function insertPageToggles() {
    document.querySelectorAll("[data-theme-toggle-slot]").forEach(slot => {
      slot.innerHTML = toggleMarkup();
    });
    updateButtons();
  }

  window.themeToggleMarkup = toggleMarkup;
  document.addEventListener("click", event => {
    if (event.target.closest("[data-theme-toggle]")) {
      applyTheme(theme === "dark" ? "light" : "dark", true);
    }
  });
  window.addEventListener("storage", event => {
    if (event.key === storageKey) applyTheme(event.newValue);
  });

  applyTheme(theme);
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", insertPageToggles, { once: true });
  } else {
    insertPageToggles();
  }
})();
