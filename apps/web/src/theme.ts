const themeStorageKey = "argus-theme";
type Theme = "dark" | "light";

export function readStoredTheme(): Theme {
  try {
    return localStorage.getItem(themeStorageKey) === "light" ? "light" : "dark";
  } catch {
    return "dark";
  }
}

export function storeTheme(theme: Theme) {
  try {
    localStorage.setItem(themeStorageKey, theme);
  } catch {
    // The current page can still use the selected theme when persistence is blocked.
  }
}
