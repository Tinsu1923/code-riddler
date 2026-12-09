// Calls to the Django API (see API_HANDOFF.md). Every request carries a fresh
// Firebase ID token. In development Vite proxies /api to Django on port 8000.
import { auth } from "./firebase";

export class ApiError extends Error {
  constructor(message, status, data) {
    super(message);
    this.status = status;
    this.data = data;
  }
}

// DRF field errors look like {"title": ["This field is required."], "riddles": [{...}]}.
function describeErrors(data) {
  if (!data || typeof data !== "object") return "";
  if (data.detail) return String(data.detail);
  const parts = [];
  const walk = (value, label) => {
    if (Array.isArray(value)) value.forEach((v, i) => walk(v, typeof v === "object" ? `${label} ${i + 1}` : label));
    else if (value && typeof value === "object") Object.entries(value).forEach(([k, v]) => walk(v, `${label} ${k}`.trim()));
    else if (value) parts.push(`${label.replace(/_/g, " ")}: ${value}`.trim());
  };
  walk(data, "");
  return parts.join(" ");
}

export async function apiFetch(path, { method = "GET", body } = {}) {
  const user = auth.currentUser;
  if (!user) throw new ApiError("Sign in first.", 401);

  const headers = {
    Accept: "application/json",
    Authorization: `Bearer ${await user.getIdToken()}`,
  };
  if (body !== undefined) headers["Content-Type"] = "application/json";

  let response;
  try {
    response = await fetch(`/api${path}`, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError("Can't reach the Django server. Is it running on port 8000?", 0);
  }

  if (response.status === 204) return undefined;
  if (!response.headers.get("content-type")?.includes("application/json")) {
    throw new ApiError(
      `Expected JSON from Django (HTTP ${response.status}). Is the Django server running on port 8000?`,
      response.status,
    );
  }
  const data = await response.json();
  if (!response.ok) {
    const fallback = {
      401: "Your session expired. Please sign in again.",
      403: "That action isn't available to your account.",
      404: "That item no longer exists.",
      503: "Login checking or content screening is unavailable right now. Try again.",
    }[response.status];
    throw new ApiError(describeErrors(data) || fallback || "Request failed.", response.status, data);
  }
  return data;
}

export const api = {
  profile: () => apiFetch("/profile/"),
  updateProfile: (fields) => apiFetch("/profile/", { method: "PATCH", body: fields }),

  challenges: (params = {}) => {
    const query = new URLSearchParams(Object.entries(params).filter(([, v]) => v)).toString();
    return apiFetch(`/challenges/${query ? `?${query}` : ""}`);
  },
  challenge: (id) => apiFetch(`/challenges/${id}/`),
  preview: (payload) => apiFetch("/challenges/preview/", { method: "POST", body: payload }),
  publish: (payload) => apiFetch("/challenges/", { method: "POST", body: payload }),
  replace: (id, payload) => apiFetch(`/challenges/${id}/`, { method: "PUT", body: payload }),
  archive: (id) => apiFetch(`/challenges/${id}/`, { method: "DELETE" }),
  report: (id, reason, details = "") =>
    apiFetch(`/challenges/${id}/report/`, { method: "POST", body: { reason, details } }),

  start: (id) => apiFetch(`/challenges/${id}/start/`, { method: "POST" }),
  attempt: (id) => apiFetch(`/attempts/${id}/`),
  act: (attemptId, riddleId, action, answer) =>
    apiFetch(`/attempts/${attemptId}/action/`, {
      method: "POST",
      body: { riddle_id: riddleId, action, ...(action === "answer" ? { answer } : {}) },
    }),

  weekly: () => apiFetch("/weekly/"),
  startWeekly: (id) => apiFetch(`/weekly/${id}/start/`, { method: "POST" }),
  leaderboard: () => apiFetch("/leaderboard/"),
  weeklyLeaderboard: (id) => apiFetch(`/weekly/${id}/leaderboard/`),
};
