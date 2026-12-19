import { useState } from "react";
import { Link } from "react-router-dom";
import { write } from "../api";
import type { Batch, Directories } from "../types";
import { today, decimal } from "../format";
import { Modal, ErrorBox, FormActions, submit, useAction } from "./ui";

export function decimalField(
  label: string,
  value: string,
  set: (s: string) => void,
  hint?: string,
) {
  return (
    <label>
      {label}
      <input
        required
        type="text"
        aria-label={label}
        inputMode="decimal"
        pattern="[0-9]{1,10}([.,][0-9]{1,2})?"
        title="До десяти цифр перед запятой и до двух после неё"
        placeholder="0,00"
        value={value}
        onChange={(e) => set(e.target.value)}
      />
      {hint && <small>{hint}</small>}
    </label>
  );
}
export default function BatchForm({
  dirs,
  batch,
  onDone,
  onClose,
}: {
  dirs: Directories;
  batch?: Batch;
  onDone: (b: Batch) => void;
  onClose: () => void;
}) {
  const [crop, setCrop] = useState(batch ? String(batch.crop_id) : ""),
    [storage, setStorage] = useState(batch ? String(batch.storage_id) : "");
  const [day, setDay] = useState(batch?.harvest_date || today()),
    [amount, setAmount] = useState(batch?.initial_quantity || ""),
    [cost, setCost] = useState(batch?.unit_cost || "");
  const a = useAction(),
    ready = dirs.crops.length > 0 && dirs.locations.length > 0;
  return (
    <Modal
      title={batch ? "Изменить партию" : "Новая партия урожая"}
      onClose={onClose}
      busy={a.busy}
    >
      {!ready ? (
        <>
          <p>
            Для партии нужны культура и место хранения. Сначала заполните оба
            справочника.
          </p>
          <div className="inline-actions">
            <Link className="button secondary" to="/crops">
              Культуры
            </Link>
            <Link className="button secondary" to="/storage">
              Места хранения
            </Link>
          </div>
        </>
      ) : (
        <form
          onSubmit={submit(() =>
            a.run(async () => {
              if (/^0+(?:[.,]0+)?$/.test(amount))
                throw new Error("Собранная масса должна быть больше нуля.");
              const b = await write<Batch>(
                "batches/" + (batch ? batch.id + "/" : ""),
                batch ? "PATCH" : "POST",
                {
                  crop_id: Number(crop),
                  storage_id: Number(storage),
                  harvest_date: day,
                  initial_quantity: decimal(amount),
                  unit_cost: decimal(cost),
                },
              );
              onDone(b);
            }),
          )}
        >
          <fieldset disabled={a.busy}>
            <div className="form-grid">
              <label>
                Культура
                <select
                  aria-label="Культура"
                  autoFocus
                  required
                  value={crop}
                  onChange={(e) => setCrop(e.target.value)}
                >
                  <option value="" disabled>
                    Выберите культуру
                  </option>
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
                  required
                  value={storage}
                  onChange={(e) => setStorage(e.target.value)}
                >
                  <option value="" disabled>
                    Выберите место
                  </option>
                  {dirs.locations.map((x) => (
                    <option key={x.id} value={x.id}>
                      {x.name}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                Дата сбора
                <input
                  type="date"
                  required
                  value={day}
                  onChange={(e) => setDay(e.target.value)}
                />
              </label>
              {decimalField("Собрано, кг", amount, setAmount)}
              {decimalField(
                "Учётная стоимость, ₽/кг",
                cost,
                setCost,
                "Используется для расчёта потерь, не является ценой продажи.",
              )}
            </div>
          </fieldset>
          <ErrorBox text={a.error} />
          <FormActions busy={a.busy} onClose={onClose} />
        </form>
      )}
    </Modal>
  );
}
