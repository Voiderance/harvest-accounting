import { useState } from "react";
import { write } from "../api";
import { decimal, num, today } from "../format";
import type { Batch, Reason } from "../types";
import { reasons } from "../types";
import { ErrorBox, FormActions, Modal, submit, useAction } from "./ui";
import { decimalField } from "./BatchForm";
export default function MovementForm({
  batch,
  type,
  onDone,
  onClose,
}: {
  batch: Batch;
  type: "sale" | "loss";
  onDone: () => void;
  onClose: () => void;
}) {
  const [quantity, setQuantity] = useState(""),
    [day, setDay] = useState(
      today() < batch.harvest_date ? batch.harvest_date : today(),
    ),
    [reason, setReason] = useState<Reason | "">(""),
    [comment, setComment] = useState("");
  const a = useAction();
  return (
    <Modal
      title={type === "sale" ? "Записать продажу" : "Записать потерю"}
      onClose={onClose}
      busy={a.busy}
    >
      <p className="dialog-note">
        Партия № {batch.id} · {batch.crop_name}. Доступно:{" "}
        <strong>{num(batch.remaining_quantity)} кг</strong>.
      </p>
      <form
        onSubmit={submit(() =>
          a.run(async () => {
            if (/^0+(?:[.,]0+)?$/.test(quantity))
              throw new Error("Масса операции должна быть больше нуля.");
            await write("batches/" + batch.id + "/movements/", "POST", {
              operation_type: type,
              quantity: decimal(quantity),
              operation_date: day,
              loss_reason: type === "loss" ? reason : null,
              comment: comment.trim(),
            });
            onDone();
          }),
        )}
      >
        <fieldset disabled={a.busy}>
          <div className="form-grid">
            {decimalField("Масса, кг", quantity, setQuantity)}
            <label>
              Дата операции
              <input
                required
                type="date"
                min={batch.harvest_date}
                value={day}
                onChange={(e) => setDay(e.target.value)}
              />
            </label>
          </div>
          {type === "loss" && (
            <label>
              Причина потери
              <select
                aria-label="Причина потери"
                required
                value={reason}
                onChange={(e) => setReason(e.target.value as Reason)}
              >
                <option value="" disabled>
                  Выберите причину
                </option>
                {Object.entries(reasons).map(([v, n]) => (
                  <option key={v} value={v}>
                    {n}
                  </option>
                ))}
              </select>
            </label>
          )}
          <label>
            Комментарий <span className="muted">(необязательно)</span>
            <textarea
              rows={3}
              value={comment}
              onChange={(e) => setComment(e.target.value)}
            />
          </label>
        </fieldset>
        <ErrorBox text={a.error} />
        <FormActions busy={a.busy} onClose={onClose} />
      </form>
    </Modal>
  );
}
