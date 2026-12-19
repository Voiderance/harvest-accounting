import { useEffect, useState } from "react";
import { message } from "./api";

type Result<T> = { key: string; data?: T; error?: string };
// Ключ включает фильтры и номер обновления. Запоздалый ответ не заменит новый.
export function useResource<T>(key: string, fetcher: () => Promise<T>) {
  const [revision, setRevision] = useState(0);
  const [result, setResult] = useState<Result<T>>();
  const current = key + "|" + revision;
  useEffect(() => {
    let active = true;
    fetcher()
      .then((data) => {
        if (active) setResult({ key: current, data });
      })
      .catch((e) => {
        if (active) setResult({ key: current, error: message(e) });
      });
    return () => {
      active = false;
    };
    // fetcher зависит только от явно переданного ключа.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [current]);
  return {
    data: result?.key === current ? result.data : undefined,
    error: result?.key === current ? result.error : undefined,
    loading: result?.key !== current,
    reload: () => setRevision((x) => x + 1),
  };
}
