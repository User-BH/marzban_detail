export function humanBytes(n?: number | null): string {
  if (n == null) return "0 B";
  const units = ["B", "KB", "MB", "GB", "TB", "PB"];
  let v = Math.abs(n);
  const sign = n < 0 ? "-" : "";
  let i = 0;
  while (v >= 1024 && i < units.length - 1) {
    v /= 1024;
    i++;
  }
  return `${sign}${i === 0 ? Math.round(v) : v.toFixed(2)} ${units[i]}`;
}

export function bps(n?: number | null): string {
  return `${humanBytes(n)}/s`;
}

export function timeAgo(iso?: string | null): string {
  if (!iso) return "-";
  const d = new Date(iso).getTime();
  const diff = Date.now() - d;
  if (isNaN(diff)) return "-";
  const s = Math.floor(diff / 1000);
  if (s < 60) return `${s}s`;
  const m = Math.floor(s / 60);
  if (m < 60) return `${m}m`;
  const h = Math.floor(m / 60);
  if (h < 24) return `${h}h`;
  return `${Math.floor(h / 24)}d`;
}

export function fromUnix(ts?: number | null): string {
  if (!ts) return "-";
  return new Date(ts * 1000).toLocaleDateString();
}
