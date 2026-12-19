import { lazy, Suspense } from "react";
import { Link } from "react-router-dom";
import { directories, exportCsv, get } from "../api";
import type { Dashboard, Report } from "../types";
import { reasons } from "../types";
import { date, money, num } from "../format";
import { useResource } from "../useResource";
import { FilterForm, useFilters } from "../components/Filters";
import Metrics from "../components/Metrics";
import {
  Empty,
  ErrorBox,
  Heading,
  Icon,
  Loading,
  RecordLink,
  Table,
  useAction,
} from "../components/ui";

const LossCharts = lazy(() => import("../components/LossCharts"));
export default function Analytics({ report = false }: { report?: boolean }) {
  const filters = useFilters(),
    type = report ? "report" : "dashboard";
  const d = useResource("analytics-dirs", directories);
  const r = useResource(type + filters.suffix, () =>
    get<Dashboard | Report>(type + "/" + filters.suffix),
  );
  const download = useAction();
  return (
    <>
      <Heading

        title={report ? "Отчёт по урожаю" : "Сводка хозяйства"}
        actions={
          report ? (
            <button
              className="button"
              disabled={!r.data || download.busy}
              onClick={() => download.run(() => exportCsv(filters.suffix))}
            >
              <Icon name="download" />
              {download.busy ? "Скачиваем…" : "Скачать CSV"}
            </button>
          ) : (
            <Link className="button" to="/batches">
              <Icon name="batches" />К партиям
            </Link>
          )
        }
      >
        {report
          ? "Сравнение партий по доле и стоимости потерь."
          : "Собранный урожай, текущие остатки и причины потерь в одном месте."}
      </Heading>
      {d.data && (
        <FilterForm
          key={filters.suffix}
          initial={filters.values}
          dirs={d.data}
          apply={filters.apply}
        />
      )}
      <ErrorBox text={d.error} onRetry={d.reload} />
      <ErrorBox text={r.error} onRetry={r.reload} />
      <ErrorBox text={download.error} />
      {r.loading && <Loading />}
      {r.data && (
        <>
          <Metrics totals={r.data.totals} />
          {report ? (
            <ReportBody value={r.data as Report} />
          ) : (
            <>
              <div className="section-lead">
                <div>

                  <h2>Структура потерь</h2>
                </div>
                <Link className="text-link" to={"/report" + filters.suffix}>
                  Открыть отчёт <Icon name="arrow" size={16} />
                </Link>
              </div>
              <Suspense fallback={<Loading />}>
                <LossCharts data={r.data as Dashboard} />
              </Suspense>
              {Number(r.data.totals.initial_quantity) === 0 && (
                <div className="onboarding panel">
                  <div>

                    <h2>
                      {filters.suffix
                        ? "Партии не найдены"
                        : "Как начать вести журнал"}
                    </h2>
                    <p>
                      {filters.suffix
                        ? "Сбросьте фильтры, чтобы увидеть остальные партии."
                        : "Сначала добавьте культуру и место хранения, затем внесите первый сбор."}
                    </p>
                  </div>
                  <div className="inline-actions">
                    <Link className="button secondary" to="/crops">
                      Культуры
                    </Link>
                    <Link className="button secondary" to="/storage">
                      Места хранения
                    </Link>
                  </div>
                </div>
              )}
            </>
          )}
          <p className="footnote">
            Период определяется датой сбора. В итогах учтены все операции
            выбранных партий.
          </p>
        </>
      )}
    </>
  );
}
function ReportBody({ value }: { value: Report }) {
  return (
    <>
      <div className="report-strip">
        <span>
          Общая доля потерь <b>{num(value.totals.loss_percent)} %</b>
        </span>
        {value.loss_by_reason.map((x) => (
          <span key={x.reason}>
            {reasons[x.reason]} <b>{num(x.quantity)} кг</b>
          </span>
        ))}
      </div>
      <section className="panel">
        <div className="panel-head">

          <h2>Партии по доле потерь</h2>
          <p>Сначала партии с наибольшим процентом потерь.</p>
        </div>
        {!value.batches.length ? (
          <Empty title="Нет партий по этим условиям">
            Измените фильтры или добавьте партию урожая.
          </Empty>
        ) : (
          <Table
            columns={[
              "Партия",
              "Культура",
              "Сбор",
              "Хранение",
              "Собрано, кг",
              "Потеряно, кг",
              "Потери, %",
              "Потери, ₽",
              "Остаток, кг",
            ]}
            rows={value.batches.map((x) => ({
              id: x.id,
              cells: [
                <RecordLink id={x.id}>№ {x.id}</RecordLink>,
                x.crop_name,
                date(x.harvest_date),
                x.storage_name,
                num(x.initial_quantity),
                num(x.lost_quantity),
                num(x.loss_percent),
                money(x.loss_cost),
                num(x.remaining_quantity),
              ],
            }))}
          />
        )}
      </section>
    </>
  );
}
