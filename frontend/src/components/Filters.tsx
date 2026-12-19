import { useState } from "react";
import { useSearchParams } from "react-router-dom";
import type { Directories } from "../types";
import { ErrorBox, Icon } from "./ui";

const names = [
  "harvest_date_from",
  "harvest_date_to",
  "crop_id",
  "storage_id",
] as const;
type FilterKey = (typeof names)[number];
type Query = Record<FilterKey, string>;
export function useFilters() {
  const [params, setParams] = useSearchParams();
  const values = Object.fromEntries(
    names.map((x) => [x, params.get(x) || ""]),
  ) as Query;
  const query = new URLSearchParams(
    names.filter((x) => values[x]).map((x) => [x, values[x]]),
  ).toString();
  return {
    values,
    suffix: query ? "?" + query : "",
    apply: (q: Query) =>
      setParams(
        Object.fromEntries(names.filter((x) => q[x]).map((x) => [x, q[x]])),
      ),
  };
}
export function FilterForm({
  initial,
  dirs,
  apply,
  dates = true,
}: {
  initial: Query;
  dirs: Directories;
  apply: (q: Query) => void;
  dates?: boolean;
}) {
  const [v, set] = useState(initial),
    [error, setError] = useState("");
  function update(k: FilterKey, s: string) {
    set({ ...v, [k]: s });
    setError("");
  }
  return (
    <form
      className="filter-form"
      onSubmit={(e) => {
        e.preventDefault();
        if (
          v.harvest_date_from &&
          v.harvest_date_to &&
          v.harvest_date_from > v.harvest_date_to
        ) {
          setError("Начало периода не может быть позже его окончания.");
          return;
        }
        apply(v);
      }}
    >
      <div className="filter-title">
        <Icon name="filter" />
        Фильтры <span>{dates ? "По дате сбора партии" : ""}</span>
      </div>
      <div className="filter-fields">
        {dates && (
          <>
            <label>
              Сбор с
              <input
                type="date"
                value={v.harvest_date_from}
                onChange={(e) => update("harvest_date_from", e.target.value)}
              />
            </label>
            <label>
              Сбор по
              <input
                type="date"
                value={v.harvest_date_to}
                onChange={(e) => update("harvest_date_to", e.target.value)}
              />
            </label>
          </>
        )}
        <label>
          Культура
          <select
            aria-label="Культура"
            value={v.crop_id}
            onChange={(e) => update("crop_id", e.target.value)}
          >
            <option value="">Все культуры</option>
            {dirs.crops.map((x) => (
              <option key={x.id} value={x.id}>
                {x.name}
              </option>
            ))}
          </select>
        </label>
        <label>
          Место хранения
          <select
            aria-label="Место хранения"
            value={v.storage_id}
            onChange={(e) => update("storage_id", e.target.value)}
          >
            <option value="">Все места</option>
            {dirs.locations.map((x) => (
              <option key={x.id} value={x.id}>
                {x.name}
              </option>
            ))}
          </select>
        </label>
        <div className="filter-buttons">
          <button className="button small" type="submit">
            Применить
          </button>
          <button
            className="text-button"
            type="button"
            onClick={() => {
              const clear = {
                harvest_date_from: "",
                harvest_date_to: "",
                crop_id: "",
                storage_id: "",
              };
              set(clear);
              setError("");
              apply(clear);
            }}
          >
            Сбросить
          </button>
        </div>
      </div>
      <ErrorBox text={error} />
    </form>
  );
}
