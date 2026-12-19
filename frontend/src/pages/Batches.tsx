import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { directories, get, write } from "../api";
import type { Batch, BatchDetails, Movement } from "../types";
import { reasons } from "../types";
import { date, money, num } from "../format";
import { useResource } from "../useResource";
import BatchForm from "../components/BatchForm";
import MovementForm from "../components/MovementForm";
import { FilterForm, useFilters } from "../components/Filters";
import Metrics from "../components/Metrics";
import {
  Confirm,
  Empty,
  ErrorBox,
  Heading,
  Icon,
  Loading,
  RecordLink,
  Table,
} from "../components/ui";

export function BatchList() {
  const filters = useFilters(),
    r = useResource("list" + filters.suffix, () =>
      get<{ batches: Batch[] }>("batches/" + filters.suffix),
    ),
    dirs = useResource("batch-dirs", directories);
  const [open, setOpen] = useState(false),
    navigate = useNavigate();
  return (
    <>
      <Heading

        title="Партии урожая"
        actions={
          <button
            className="button"
            disabled={!dirs.data}
            onClick={() => setOpen(true)}
          >
            <Icon name="plus" />
            Добавить партию
          </button>
        }
      >
        Каждая партия относится к одной культуре, дате сбора и месту хранения.
      </Heading>
      {dirs.data && (
        <FilterForm
          key={filters.suffix}
          dirs={dirs.data}
          initial={filters.values}
          apply={filters.apply}
          dates={false}
        />
      )}
      <ErrorBox text={dirs.error} onRetry={dirs.reload} />
      <ErrorBox text={r.error} onRetry={r.reload} />
      {r.loading && <Loading />}
      {r.data && (
        <section className="panel">
          <div className="panel-head">

            <h2>
              Журнал партий <small>{r.data.batches.length}</small>
            </h2>
          </div>
          {r.data.batches.length ? (
            <Table
              columns={[
                "Партия",
                "Культура",
                "Дата сбора",
                "Хранение",
                "Собрано, кг",
                "Продано, кг",
                "Потеряно, кг",
                "Остаток, кг",
              ]}
              rows={r.data.batches.map((x) => ({
                id: x.id,
                cells: [
                  <RecordLink id={x.id}>№ {x.id}</RecordLink>,
                  <strong>{x.crop_name}</strong>,
                  date(x.harvest_date),
                  x.storage_name,
                  num(x.initial_quantity),
                  num(x.sold_quantity),
                  num(x.lost_quantity),
                  num(x.remaining_quantity),
                ],
              }))}
            />
          ) : (
            <Empty
              title={
                filters.suffix
                  ? "Нет партий по этим условиям"
                  : "Пока нет партий урожая"
              }
            >
              {filters.suffix
                ? "Попробуйте другие условия."
                : "Заполните справочники и добавьте первый сбор."}
            </Empty>
          )}
        </section>
      )}
      {open && dirs.data && (
        <BatchForm
          dirs={dirs.data}
          onClose={() => setOpen(false)}
          onDone={(b) => navigate("/batches/" + b.id)}
        />
      )}
    </>
  );
}
export function BatchPage() {
  const { id } = useParams();
  const navigate = useNavigate(),
    r = useResource("batch" + id, () =>
      get<BatchDetails>("batches/" + id + "/"),
    ),
    dirs = useResource("edit-dirs", directories);
  const [op, setOp] = useState<"sale" | "loss" | null>(null),
    [edit, setEdit] = useState(false),
    [del, setDel] = useState(false),
    [movement, setMovement] = useState<Movement | null>(null),
    [notice, setNotice] = useState("");
  function done(text: string) {
    setEdit(false);
    setOp(null);
    setMovement(null);
    setNotice(text);
    r.reload();
  }
  const b = r.data;
  return (
    <>
      <Link className="back-link" to="/batches">
        <Icon name="back" size={15} />
        Все партии
      </Link>
      {r.loading && <Loading />}
      <ErrorBox text={r.error} onRetry={r.reload} />
      {b && (
        <>
          <Heading

            title={b.crop_name + " · Партия № " + b.id}
            actions={
              <>
                <button
                  className="button"
                  disabled={Number(b.remaining_quantity) === 0}
                  onClick={() => setOp("sale")}
                >
                  <Icon name="sale" />
                  Записать продажу
                </button>
                <button
                  className="button secondary"
                  disabled={Number(b.remaining_quantity) === 0}
                  onClick={() => setOp("loss")}
                >
                  <Icon name="loss" />
                  Записать потерю
                </button>
              </>
            }
          >
            {b.storage_name} · Сбор {date(b.harvest_date)}
          </Heading>
          {notice && (
            <p className="notice" role="status">
              {notice}
            </p>
          )}
          <Metrics totals={b} />
          <section className="panel batch-facts">
            <div>

              <dl>
                <div>
                  <dt>Учётная стоимость</dt>
                  <dd>{money(b.unit_cost)} ₽/кг</dd>
                </div>
                <div>
                  <dt>Доля потерь</dt>
                  <dd>{num(b.loss_percent)} %</dd>
                </div>
              </dl>
            </div>
            <div>
              {b.has_movements ? (
                <p className="muted">
                  Партия защищена от изменений, пока у неё есть операции.
                </p>
              ) : (
                <div className="inline-actions">
                  <button
                    className="button secondary small"
                    onClick={() => setEdit(true)}
                    disabled={!dirs.data}
                  >
                    <Icon name="edit" size={15} />
                    Изменить партию
                  </button>
                  <button
                    className="text-button destructive"
                    onClick={() => setDel(true)}
                  >
                    Удалить партию
                  </button>
                </div>
              )}
            </div>
          </section>
          <ErrorBox text={dirs.error} onRetry={dirs.reload} />
          <section className="panel">
            <div className="panel-head">

              <h2>
                История операций <small>{b.movements.length}</small>
              </h2>
            </div>
            {b.movements.length ? (
              <Table
                columns={[
                  "Операция",
                  "Дата",
                  "Масса, кг",
                  "Причина",
                  "Комментарий",
                  "Действие",
                ]}
                rows={b.movements.map((m) => ({
                  id: m.id,
                  cells: [
                    <span className={"pill " + m.operation_type}>
                      {m.operation_type === "sale" ? "Продажа" : "Потеря"}
                    </span>,
                    date(m.operation_date),
                    num(m.quantity),
                    m.loss_reason ? reasons[m.loss_reason] : "Не применяется",
                    m.comment || "Нет комментария",
                    <button
                      className="text-button destructive"
                      aria-label={"Удалить операцию № " + m.id}
                      onClick={() => setMovement(m)}
                    >
                      Удалить
                    </button>,
                  ],
                }))}
              />
            ) : (
              <Empty title="Операций пока нет">
                Запишите продажу или потерю, чтобы обновить остаток партии.
              </Empty>
            )}
          </section>
          {edit && dirs.data && (
            <BatchForm
              dirs={dirs.data}
              batch={b}
              onClose={() => setEdit(false)}
              onDone={() => done("Параметры партии сохранены.")}
            />
          )}
          {op && (
            <MovementForm
              batch={b}
              type={op}
              onClose={() => setOp(null)}
              onDone={() => done("Операция записана.")}
            />
          )}
          {del && (
            <Confirm
              title="Удалить партию?"
              description={
                "Партия № " +
                b.id +
                " будет удалена. Это действие нельзя отменить."
              }
              onClose={() => setDel(false)}
              onConfirm={async () => {
                await write("batches/" + b.id + "/", "DELETE");
                navigate("/batches");
              }}
            />
          )}
          {movement && (
            <Confirm
              title="Удалить операцию?"
              description={
                "Операция от " +
                date(movement.operation_date) +
                " будет удалена. В остаток вернётся " +
                num(movement.quantity) +
                " кг."
              }
              onClose={() => setMovement(null)}
              onConfirm={async () => {
                await write("movements/" + movement.id + "/", "DELETE");
                done("Операция удалена, остаток восстановлен.");
              }}
            />
          )}
        </>
      )}
    </>
  );
}
