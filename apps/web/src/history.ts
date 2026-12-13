import type { Session } from "./api";

export type HistoryEntry = {
  id: string;
  title: string;
  customer: string;
  expires: string;
  updated: string;
};
const KEY = "supportloop.history.v1";

export function readSetting(key: string): string | null {
  try {
    return localStorage.getItem(key);
  } catch {
    return null;
  }
}
export function writeSetting(key: string, value: string) {
  try {
    localStorage.setItem(key, value);
    return true;
  } catch {
    return false;
  }
}
export function readHistory(): HistoryEntry[] {
  try {
    const value: unknown = JSON.parse(readSetting(KEY) ?? "[]");
    if (!Array.isArray(value)) return [];
    const valid = value
      .filter(
        (x): x is HistoryEntry =>
          !!x &&
          typeof x.id === "string" &&
          /^[\da-f]{8}-[\da-f]{4}-[\da-f]{4}-[\da-f]{4}-[\da-f]{12}$/i.test(
            x.id,
          ) &&
          typeof x.title === "string" &&
          x.title.length <= 160 &&
          typeof x.customer === "string" &&
          x.customer.length <= 100 &&
          typeof x.expires === "string" &&
          Date.parse(x.expires) > Date.now() &&
          typeof x.updated === "string",
      )
      .slice(0, 24);
    if (valid.length !== value.length) writeSetting(KEY, JSON.stringify(valid));
    return valid;
  } catch {
    return [];
  }
}
export function rememberSession(session: Session) {
  const history = [
    {
      id: session.id,
      title: session.scenario.title,
      customer: session.scenario.name,
      expires: session.expires_at,
      updated: session.updated_at,
    },
    ...readHistory().filter((x) => x.id !== session.id),
  ].slice(0, 24);
  writeSetting(KEY, JSON.stringify(history));
  return history;
}
export function forgetSession(id: string) {
  const history = readHistory().filter((x) => x.id !== id);
  writeSetting(KEY, JSON.stringify(history));
  return history;
}
