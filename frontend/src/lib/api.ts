// In dev, Vite's proxy rewrites /api/* → the backend.
// In prod (Cloud Run), VITE_API_URL is baked at build time to the backend's URL.
export const API_BASE = import.meta.env.VITE_API_URL || "/api";

export function apiUrl(path: string): string {
  return `${API_BASE.replace(/\/$/, "")}${path}`;
}

export function newSessionId(): string {
  // Crypto-random, URL-safe, at least 8 chars (matches backend constraint).
  const bytes = new Uint8Array(12);
  crypto.getRandomValues(bytes);
  return Array.from(bytes)
    .map((b) => b.toString(16).padStart(2, "0"))
    .join("");
}
