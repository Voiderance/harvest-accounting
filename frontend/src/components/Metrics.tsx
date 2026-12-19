import type { Totals } from "../types";
import { money, num } from "../format";
import { Icon, type IconName } from "./ui";

const items: [keyof Totals, string, IconName][] = [
  ["initial_quantity", "Собрано", "field"],
  ["sold_quantity", "Продано", "sale"],
  ["lost_quantity", "Потеряно", "loss"],
  ["remaining_quantity", "Остаток", "box"],
  ["loss_cost", "Стоимость потерь", "money"],
];
export default function Metrics({ totals }: { totals: Totals }) {
  return (
    <div className="metrics">
      {items.map(([key, title, icon]) => (
        <article key={key} className={"metric metric-" + key}>
          <span className="metric-label">
            <Icon name={icon} size={16} />
            {title}
          </span>
          <strong>
            {key === "loss_cost" ? money(totals[key]) : num(totals[key])}
            <small>{key === "loss_cost" ? "₽" : "кг"}</small>
          </strong>
        </article>
      ))}
    </div>
  );
}
