import { readSetting, writeSetting } from "./history";

export type Theme = "light" | "dark" | "system";
export function readTheme(): Theme {
  const saved = readSetting("supportloop.theme.v1");
  return saved === "light" || saved === "dark" ? saved : "system";
}
export function applyTheme(theme: Theme) {
  document.documentElement.dataset.theme =
    theme === "system"
      ? matchMedia("(prefers-color-scheme: dark)").matches
        ? "dark"
        : "light"
      : theme;
  document.documentElement.style.colorScheme =
    document.documentElement.dataset.theme;
}
export function saveTheme(theme: Theme) {
  writeSetting("supportloop.theme.v1", theme);
  applyTheme(theme);
}
applyTheme(readTheme());
