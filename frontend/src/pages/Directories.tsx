import { useState } from "react";
import { get, write } from "../api";
import { num } from "../format";
import type { Crop, StorageLocation } from "../types";
import { useResource } from "../useResource";
import {
  Confirm,
  Empty,
  ErrorBox,
  FormActions,
  Heading,
  Icon,
  Loading,
  Modal,
  submit,
  Table,
  useAction,
} from "../components/ui";

type Entry = Crop &
  Partial<Pick<StorageLocation, "note" | "remaining_quantity">>;
export default function Directory({ storage = false }: { storage?: boolean }) {
  const path = storage ? "storage-locations/" : "crops/";
  const r = useResource(path, async () =>
    storage
      ? (await get<{ storage_locations: StorageLocation[] }>(path))
          .storage_locations
      : (await get<{ crops: Crop[] }>(path)).crops,
  );
  const [edit, setEdit] = useState<Entry | "new" | null>(null),
    [del, setDel] = useState<Entry | null>(null);
  const [notice, setNotice] = useState("");
  const singular = storage ? "место хранения" : "культуру";
  function done(text: string) {
    setEdit(null);
    setDel(null);
    setNotice(text);
    r.reload();
  }
  return (
    <>
      <Heading

        title={storage ? "Места хранения" : "Культуры"}
        actions={
          <button className="button" onClick={() => setEdit("new")}>
            <Icon name="plus" />
            Добавить {singular}
          </button>
        }
      >
        {storage
          ? "Склады и погреба хозяйства с суммарным остатком по их партиям."
          : "Культуры, которые можно выбрать при добавлении партии урожая."}
      </Heading>
      {notice && (
        <p className="notice" role="status">
          {notice}
        </p>
      )}
      <ErrorBox text={r.error} onRetry={r.reload} />
      {r.loading && <Loading />}
      {r.data && (
        <section className="panel">
          <div className="panel-head">

            <h2>
              {storage ? "Список мест хранения" : "Список культур"}{" "}
              <small>{r.data.length}</small>
            </h2>
          </div>
          {!r.data.length ? (
            <Empty
              title={storage ? "Мест хранения пока нет" : "Культур пока нет"}
            >
              Нажмите «Добавить {singular}», чтобы создать первую запись.
            </Empty>
          ) : (
            <Table
              columns={
                storage
                  ? ["Место хранения", "Примечание", "Остаток, кг", "Действия"]
                  : ["Культура", "Действия"]
              }
              rows={(r.data as Entry[]).map((x) => ({
                id: x.id,
                cells: [
                  <strong>{x.name}</strong>,
                  ...(storage
                    ? [
                        x.note || "Нет примечания",
                        num(x.remaining_quantity || "0"),
                      ]
                    : []),
                  <div className="inline-actions">
                    <button
                      className="text-button"
                      onClick={() => setEdit(x)}
                      aria-label={"Изменить: " + x.name}
                    >
                      <Icon name="edit" size={15} />
                      Изменить
                    </button>
                    <button
                      className="text-button destructive"
                      onClick={() => setDel(x)}
                      aria-label={"Удалить: " + x.name}
                    >
                      <Icon name="delete" size={15} />
                      Удалить
                    </button>
                  </div>,
                ],
              }))}
            />
          )}
        </section>
      )}
      {edit && (
        <EntryForm
          entry={edit === "new" ? undefined : edit}
          storage={storage}
          path={path}
          onClose={() => setEdit(null)}
          onDone={() => done("Запись сохранена.")}
        />
      )}
      {del && (
        <Confirm
          title={"Удалить " + singular + "?"}
          description={
            "«" +
            del.name +
            "». Запись можно удалить, только если с ней не связаны партии."
          }
          onClose={() => setDel(null)}
          onConfirm={async () => {
            await write(path + del.id + "/", "DELETE");
            done("Запись удалена.");
          }}
        />
      )}
    </>
  );
}
function EntryForm({
  entry,
  storage,
  path,
  onDone,
  onClose,
}: {
  entry?: Entry;
  storage: boolean;
  path: string;
  onDone: () => void;
  onClose: () => void;
}) {
  const [name, setName] = useState(entry?.name || ""),
    [note, setNote] = useState(entry?.note || "");
  const a = useAction();
  return (
    <Modal
      title={
        (entry ? "Изменить " : "Добавить ") +
        (storage ? "место хранения" : "культуру")
      }
      onClose={onClose}
      busy={a.busy}
    >
      <form
        onSubmit={submit(() =>
          a.run(async () => {
            if (!name.trim()) throw new Error("Введите название.");
            await write(
              path + (entry ? entry.id + "/" : ""),
              entry ? "PATCH" : "POST",
              { name: name.trim(), ...(storage ? { note: note.trim() } : {}) },
            );
            onDone();
          }),
        )}
      >
        <fieldset disabled={a.busy}>
          <label>
            Название
            <input
              autoFocus
              required
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder={
                storage ? "Например, северный склад" : "Например, картофель"
              }
            />
          </label>
          {storage && (
            <label>
              Примечание <span className="muted">(необязательно)</span>
              <textarea
                rows={3}
                value={note}
                onChange={(e) => setNote(e.target.value)}
              />
            </label>
          )}
        </fieldset>
        <ErrorBox text={a.error} />
        <FormActions busy={a.busy} onClose={onClose} />
      </form>
    </Modal>
  );
}
