const configuredApiBase = process.env.NEXT_PUBLIC_API_URL?.trim() || "/api/v1";

export const API_BASE = configuredApiBase.endsWith("/")
  ? configuredApiBase.slice(0, -1)
  : configuredApiBase;

export function apiUrl(path: string): string {
  const normalizedPath = path.startsWith("/") ? path : `/${path}`;
  const apiPrefix = "/api/v1";
  const pathWithoutApiPrefix = normalizedPath === apiPrefix
    ? ""
    : normalizedPath.startsWith(`${apiPrefix}/`)
      ? normalizedPath.slice(apiPrefix.length)
      : normalizedPath;

  if (/^https?:\/\//i.test(API_BASE)) {
    const apiBase = API_BASE.endsWith(apiPrefix)
      ? API_BASE
      : `${API_BASE}${apiPrefix}`;
    return `${apiBase}${pathWithoutApiPrefix}`;
  }

  if (normalizedPath === apiPrefix || normalizedPath.startsWith(`${apiPrefix}/`)) {
    return normalizedPath;
  }

  return `${API_BASE}${normalizedPath}`;
}
