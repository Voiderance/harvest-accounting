import {
  useEffect,
  useRef,
  useState,
  type FormEvent,
  type ReactNode,
} from "react";
import { Link } from "react-router-dom";
import { message } from "../api";

const icons = {
  overview: "M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z",
  batches: "m3 8 9-5 9 5-9 5-9-5Zm0 4 9 5 9-5M3 16l9 5 9-5",
  field:
    "m4 20 15-15M9 15q-6-1-5-7 6 1 5 7Zm5-5q-4-3-2-8 5 2 2 8Zm-5 5q3-5 9-4-2 6-9 4Z",
  storage: "m2 10 10-7 10 7M4 9v12h16V9M8 21V12h8v9M8 15h8M8 18h8",
  report: "M4 20h17M6 17v-6h3v6M11 17V4h3v13M16 17V8h3v9",
  plus: "M12 5v14M5 12h14",
  close: "m6 6 12 12M18 6 6 18",
  menu: "M3 6h18M3 12h18M3 18h18",
  filter: "M3 6h18M6 12h12M9 18h6",
  download: "M12 3v12m-5-5 5 5 5-5M4 17v4h16v-4",
  arrow: "M4 12h16m-6-6 6 6-6 6",
  back: "M20 12H4m6-6-6 6 6 6",
  calendar: "M4 6h16v15H4zM8 3v6m8-6v6M4 11h16",
  edit: "m4 16 11-11 4 4L8 20l-5 1 1-5Zm9-9 4 4",
  pin: "M20 10c0 5-8 11-8 11s-8-6-8-11a8 8 0 1 1 16 0ZM15 10a3 3 0 1 1-6 0 3 3 0 0 1 6 0Z",
  loss: "M3 6l7 7 4-4 7 7m-6 0h6v-6",
  sale: "M3 17l7-7 4 4 7-7m-6 0h6v6",
  money: "M8 21V3h6a5 5 0 0 1 0 10H6m0 4h10",
  delete: "M3 6h18M9 6V3h6v3M5 6l1 15h12l1-15M10 10v7m4-7v7",
  check: "m4 12 5 5L20 6",
  box: "m3 8 9-5 9 5v9l-9 5-9-5V8Zm0 0 9 5 9-5m-9 5v9",
} as const;
export type IconName = keyof typeof icons;
export function Icon({ name, size = 18 }: { name: IconName; size?: number }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.7"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d={icons[name]} />
    </svg>
  );
}
export function Heading({
  title,
  children,
  actions,
}: {
  title: string;
  children?: ReactNode;
  actions?: ReactNode;
}) {
  return (
    <div className="page-heading">
      <div>

        <h1>{title}</h1>
        {children && <p>{children}</p>}
      </div>
      {actions && <div className="heading-actions">{actions}</div>}
    </div>
  );
}
export function RecordLink({
  id,
  children,
}: {
  id: number;
  children?: ReactNode;
}) {
  return (
    <Link className="record-link" to={"/batches/" + id}>
      {children || "Партия № " + id}
      <span aria-hidden="true"> ↗</span>
    </Link>
  );
}
export function ErrorBox({
  text,
  onRetry,
}: {
  text?: string;
  onRetry?: () => void;
}) {
  return text ? (
    <div className="error-box" role="alert">
      {text}
      {onRetry && (
        <button type="button" className="text-button" onClick={onRetry}>
          Повторить
        </button>
      )}
    </div>
  ) : null;
}
export function Loading() {
  return (
    <p className="loading" role="status">
      Загружаем данные…
    </p>
  );
}
export function Empty({
  title,
  children,
}: {
  title: string;
  children?: ReactNode;
}) {
  return (
    <div className="empty">
      <Icon name="batches" size={26} />
      <strong>{title}</strong>
      {children && <div>{children}</div>}
    </div>
  );
}
export function Table({
  columns,
  rows,
}: {
  columns: string[];
  rows: { id: number | string; cells: ReactNode[] }[];
}) {
  return (
    <div className="table-scroll">
      <table className="data-table">
        <thead>
          <tr>
            {columns.map((x) => (
              <th key={x} scope="col" className={/кг|₽|%/.test(x) ? "numeric" : undefined}>
                {x}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.id}>
              {row.cells.map((c, i) => (
                <td key={columns[i]} data-label={columns[i]} className={/кг|₽|%/.test(columns[i]) ? "numeric" : undefined}>
                  {c}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
export function Modal({
  title,
  children,
  onClose,
  busy = false,
}: {
  title: string;
  children: ReactNode;
  onClose: () => void;
  busy?: boolean;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const d = ref.current;
    d?.showModal();
    return () => d?.close();
  }, []);
  return (
    <dialog
      ref={ref}
      aria-label={title}
      onCancel={(e) => {
        e.preventDefault();
        if (!busy) onClose();
      }}
    >
      <div className="dialog-heading">
        <h2>{title}</h2>
        <button
          className="icon-btn"
          type="button"
          aria-label="Закрыть"
          onClick={onClose}
          disabled={busy}
        >
          <Icon name="close" />
        </button>
      </div>
      {children}
    </dialog>
  );
}
export function useAction() {
  const [busy, setBusy] = useState(false),
    [error, setError] = useState("");
  const lock = useRef(false);
  async function run(action: () => Promise<void>) {
    if (lock.current) return;
    lock.current = true;
    setBusy(true);
    setError("");
    try {
      await action();
    } catch (e) {
      setError(message(e));
    } finally {
      lock.current = false;
      setBusy(false);
    }
  }
  return { busy, error, run };
}
export function Confirm({
  title,
  description,
  onConfirm,
  onClose,
}: {
  title: string;
  description: string;
  onConfirm: () => Promise<void>;
  onClose: () => void;
}) {
  const a = useAction();
  return (
    <Modal title={title} onClose={onClose} busy={a.busy}>
      <p className="dialog-note">{description}</p>
      <ErrorBox text={a.error} />
      <div className="form-actions">
        <button
          className="button secondary"
          onClick={onClose}
          disabled={a.busy}
        >
          Отмена
        </button>
        <button
          className="button danger"
          onClick={() => a.run(onConfirm)}
          disabled={a.busy}
        >
          {a.busy ? "Удаляем…" : "Удалить"}
        </button>
      </div>
    </Modal>
  );
}
export function FormActions({
  busy,
  onClose,
}: {
  busy: boolean;
  onClose: () => void;
}) {
  return (
    <div className="form-actions">
      <button
        type="button"
        className="button secondary"
        onClick={onClose}
        disabled={busy}
      >
        Отмена
      </button>
      <button className="button" type="submit" disabled={busy}>
        {busy ? "Сохраняем…" : "Сохранить"}
      </button>
    </div>
  );
}
export const submit = (action: () => void) => (e: FormEvent) => {
  e.preventDefault();
  action();
};
