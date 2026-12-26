/**
 * Light and dark mode. This is a normal script in the page head, not a module,
 * so the theme is set before the page is drawn and never flashes.
 */
(() => {
  const STORAGE_KEY = "theme";
  const root = document.documentElement;
  const systemIsDark = window.matchMedia("(prefers-color-scheme: dark)");

  /** Return the user's choice, or null if there is none or storage is blocked. */
  function readChoice() {
    try {
      const choice = localStorage.getItem(STORAGE_KEY);
      return choice === "light" || choice === "dark" ? choice : null;
    } catch {
      return null;
    }
  }

  function saveChoice(theme) {
    try {
      localStorage.setItem(STORAGE_KEY, theme);
    } catch {
      // The theme still changes, but only on this page.
    }
  }

  function applyTheme(theme) {
    root.dataset.theme = theme;
    updateLabels();
    window.dispatchEvent(new Event("themechange"));
  }

  function updateLabels() {
    const text = root.dataset.theme === "dark" ? "Light mode" : "Dark mode";
    document.querySelectorAll(".theme-toggle span").forEach((label) => { label.textContent = text; });
  }

  /** Without a choice, the page follows the computer's setting. */
  function applyCurrentTheme() {
    applyTheme(readChoice() ?? (systemIsDark.matches ? "dark" : "light"));
  }

  applyCurrentTheme();
  systemIsDark.addEventListener("change", applyCurrentTheme);
  // Another open tab changed the theme.
  window.addEventListener("storage", applyCurrentTheme);

  document.addEventListener("DOMContentLoaded", () => {
    updateLabels();
    document.querySelectorAll(".theme-toggle").forEach((button) => {
      button.addEventListener("click", () => {
        const theme = root.dataset.theme === "dark" ? "light" : "dark";
        saveChoice(theme);
        applyTheme(theme);
      });
    });
  });
})();
