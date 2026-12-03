// Shared by every page.

export const API = "http://localhost:8000";

// Sends JSON to the backend and returns the answer.
// Throws an Error with the backend's message if something went wrong.
export async function postJson(path: string, body: object = {}) {
  const res = await fetch(`${API}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  const data = await res.json();
  if (!res.ok) {
    throw new Error(typeof data.detail === "string" ? data.detail : "Please check your inputs");
  }
  return data;
}

export async function getJson(path: string) {
  const res = await fetch(`${API}${path}`);
  if (!res.ok) throw new Error("Could not load the data");
  return res.json();
}

// fetch() throws a TypeError when the server is not running.
export function errorText(e: unknown) {
  if (e instanceof TypeError) return "Could not connect to the server";
  if (e instanceof Error) return e.message;
  return "Something went wrong";
}

// 1234.5 -> "$1,234.50" and -5.4 -> "-$5.40"
export function money(n: number) {
  const text = Math.abs(n).toLocaleString(undefined, {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });
  return (n < 0 ? "-$" : "$") + text;
}

export type Decision = "buy" | "wait" | "not_recommended";

export const decisionLabel: Record<Decision, string> = {
  buy: "Buy",
  wait: "Wait",
  not_recommended: "Not recommended",
};
