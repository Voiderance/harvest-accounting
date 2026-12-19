const localized = new Intl.NumberFormat("ru-RU", { maximumFractionDigits: 2 });
// Не теряем точность больших итоговых сумм при выводе в таблицах.
function formatDecimal(value: string | number, asMoney = false): string {
  if (typeof value === "number") return localized.format(value);
  const [whole, cents = ""] = value.split(".");
  const fraction = asMoney ? cents.padEnd(2, "0") : cents.replace(/0+$/, "");
  return localized.format(BigInt(whole)) + (fraction ? "," + fraction : "");
}
export const num = (v: string | number) => formatDecimal(v);
export const money = (v: string) => formatDecimal(v, true);
export const date = (v: string) => v.split("-").reverse().join(".");
export const today = () => {
  const d = new Date();
  return [
    d.getFullYear(),
    String(d.getMonth() + 1).padStart(2, "0"),
    String(d.getDate()).padStart(2, "0"),
  ].join("-");
};
// Деньги и массы передаём строками, не через Number: расчёт делает Django.
export function decimal(s: string) {
  const [whole, fraction = ""] = s.trim().replace(",", ".").split(".");
  return (
    (whole.replace(/^0+(?=\d)/, "") || "0") + "." + fraction.padEnd(2, "0")
  );
}
