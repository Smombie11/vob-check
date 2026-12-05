export const API_BASE = "/api/v1";

export function apiUrl(path: string): string {
  const normalizedPath = path.startsWith("/") ? path : `/${path}`;
  if (normalizedPath === API_BASE || normalizedPath.startsWith(`${API_BASE}/`)) {
    return normalizedPath;
  }
  return `${API_BASE}${normalizedPath}`;
}
