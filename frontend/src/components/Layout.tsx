import { useEffect, useState } from "react";
import { Link, NavLink, Outlet, useLocation } from "react-router-dom";
import { Icon, type IconName } from "./ui";

const items: [string, string, IconName][] = [
  ["/", "Главная", "overview"],
  ["/batches", "Партии урожая", "batches"],
  ["/report", "Отчёт", "report"],
  ["/crops", "Культуры", "field"],
  ["/storage", "Места хранения", "storage"],
];
export default function Layout() {
  const { pathname, search } = useLocation(),
    [menu, setMenu] = useState(false);
  const title =
    items.find(([path]) => path === pathname)?.[1] ||
    (pathname.startsWith("/batches/")
      ? "Карточка партии"
      : "Страница не найдена");
  useEffect(() => {
    setMenu(false);
    document.title = title + " | Полевой журнал";
    window.scrollTo(0, 0);
  }, [pathname, title]);
  const keepFilters = pathname === "/" || pathname === "/report";
  return (
    <div className="app-shell">
      <a className="skip" href="#content">
        Перейти к содержимому
      </a>
      <aside className="sidebar">
        <div className="brandrow">
          <Link className="brand" to="/">
            <img src="/grain.svg" alt="" width="44" height="44" />
            <span>
              Полевой журнал<small>Учёт урожая и потерь</small>
            </span>
          </Link>
          <button
            className="menu-toggle"
            aria-expanded={menu}
            aria-controls="primary-nav"
            onClick={() => setMenu(!menu)}
          >
            {menu ? "Закрыть" : "Меню"} <Icon name={menu ? "close" : "menu"} />
          </button>
        </div>
        <nav
          id="primary-nav"
          className={"navigation" + (menu ? " open" : "")}
          aria-label="Навигация"
        >
          {items.map(([path, label, icon], i) => (
            <div key={path}>
              {(i === 0 || i === 3) && (
                <div className="nav-section">
                  {i === 0 ? "Рабочее место" : "Справочники"}
                </div>
              )}
              <NavLink
                end={path === "/"}
                to={
                  path +
                  (keepFilters && (path === "/" || path === "/report")
                    ? search
                    : "")
                }
                onClick={() => setMenu(false)}
              >
                <Icon name={icon} />
                {label}
              </NavLink>
            </div>
          ))}
        </nav>
        <div className="sidebar-foot">
          <span className="foot-dot" />
          Локальное хозяйство
        </div>
      </aside>
      <div className="workspace">
        <header className="topline">
          <span>
            Рабочее место <b>/</b> <strong>{title}</strong>
          </span>
          <span className="date-stamp">
            <Icon name="calendar" size={15} />
            {new Intl.DateTimeFormat("ru-RU", {
              day: "numeric",
              month: "long",
              year: "numeric",
            }).format(new Date())}
          </span>
        </header>
        <main id="content" className="content">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
