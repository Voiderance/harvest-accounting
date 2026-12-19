import type { Crop, StorageLocation, Directories } from "./types";

export function message(e: unknown): string {
  return e instanceof Error ? e.message : "Не удалось выполнить действие.";
}
async function request(path: string, init?: RequestInit): Promise<Response> {
  let res: Response;
  try {
    res = await fetch("/api/" + path, { credentials: "same-origin", ...init });
  } catch {
    throw new Error(
      "Сервер недоступен. Проверьте запуск Django и повторите попытку.",
    );
  }
  if (!res.ok) {
    const data = await res.json().catch(() => null);
    throw new Error(
      typeof data?.error === "string"
        ? data.error
        : "Не удалось выполнить запрос (HTTP " + res.status + ").",
    );
  }
  return res;
}
export async function get<T>(path: string): Promise<T> {
  const res = await request(path);
  try {
    return await res.json();
  } catch {
    throw new Error(
      "Получен неожиданный ответ. Проверьте запуск сервера Django.",
    );
  }
}
export async function write<T = void>(
  path: string,
  method: "POST" | "PATCH" | "DELETE",
  body?: unknown,
): Promise<T> {
  const { csrf_token } = await get<{ csrf_token: string }>("csrf/");
  const res = await request(path, {
    method,
    headers: { "Content-Type": "application/json", "X-CSRFToken": csrf_token },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  return res.status === 204 ? (undefined as T) : res.json();
}
export async function directories(): Promise<Directories> {
  const [a, b] = await Promise.all([
    get<{ crops: Crop[] }>("crops/"),
    get<{ storage_locations: StorageLocation[] }>("storage-locations/"),
  ]);
  return { crops: a.crops, locations: b.storage_locations };
}
export async function exportCsv(suffix: string): Promise<void> {
  const res = await request("report/export/" + suffix);
  const url = URL.createObjectURL(await res.blob());
  const a = document.createElement("a");
  a.href = url;
  a.download = "otchet-urozhaya.csv";
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 10_000);
}
