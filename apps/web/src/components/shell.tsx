import { Link, Outlet, useRouterState } from "@tanstack/react-router";
import { Languages, Menu, Moon, Shield, Sun, X } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { Button } from "@/components/ui/button";
import { languages } from "@/i18n";
import { cn } from "@/lib/utils";
import { navigation, pages } from "@/navigation";

export const themeStorageKey = "argus-theme";

export function Shell() {
  const { t, i18n } = useTranslation();
  const [menuOpen, setMenuOpen] = useState(false);
  const [light, setLight] = useState(
    () => document.documentElement.dataset.theme === "light",
  );
  const main = useRef<HTMLElement>(null);
  const menuToggle = useRef<HTMLButtonElement>(null);
  const path = useRouterState({ select: (state) => state.location.pathname });
  const previousPath = useRef(path);
  const page = pages.find(
    (item) => item.path === (path.replace(/\/$/, "") || "/"),
  );
  const heading = page ? t(`pages.${page.key}`) : t("shell.notFound");
  const locale = i18n.resolvedLanguage ?? "pt-BR";

  useEffect(() => {
    document.documentElement.lang = locale;
    document.title = `${heading} · ARGUS`;
  }, [locale, heading]);

  useEffect(() => {
    if (previousPath.current !== path) {
      previousPath.current = path;
      setMenuOpen(false);
      main.current?.focus();
    }
  }, [path]);

  function toggleTheme() {
    const nextTheme = light ? "dark" : "light";
    document.documentElement.dataset.theme = nextTheme;
    localStorage.setItem(themeStorageKey, nextTheme);
    setLight(!light);
  }

  return (
    <div className="grid min-h-dvh grid-cols-1 grid-rows-[auto_auto_1fr] lg:grid-cols-[15rem_minmax(0,1fr)] lg:grid-rows-[auto_1fr]">
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:top-3 focus:left-3 focus:z-20 focus:rounded focus:bg-primary focus:p-3 focus:text-primary-foreground"
      >
        {t("shell.skip")}
      </a>
      <header className="flex min-h-16 items-center justify-between gap-2 border-b border-border bg-card px-4 sm:px-6 lg:col-start-2 lg:row-start-1">
        <div className="flex min-w-0 items-center gap-3">
          <Button
            ref={menuToggle}
            variant="outline"
            className="px-2.5 lg:hidden"
            aria-controls="main-navigation"
            aria-expanded={menuOpen}
            aria-label={t(menuOpen ? "shell.closeMenu" : "shell.openMenu")}
            onClick={() => setMenuOpen(!menuOpen)}
          >
            {menuOpen ? <X aria-hidden="true" /> : <Menu aria-hidden="true" />}
          </Button>
          <p className="text-sm font-medium">
            <span className="lg:hidden">ARGUS</span>
            <span className="hidden lg:inline">{heading}</span>
          </p>
        </div>
        <div className="flex shrink-0 items-center gap-2">
          <label className="flex items-center gap-2 rounded-lg border border-info-text px-2.5 text-sm">
            <Languages className="hidden size-4 sm:block" aria-hidden="true" />
            <span className="sr-only">{t("shell.language")}</span>
            <select
              value={locale}
              className="min-h-10 max-w-34 bg-card font-medium"
              onChange={(event) => void i18n.changeLanguage(event.target.value)}
            >
              {Object.entries(languages).map(([code, label]) => (
                <option key={code} value={code} lang={code}>
                  {label}
                </option>
              ))}
            </select>
          </label>
          <Button
            variant="outline"
            className="px-2.5"
            aria-label={t(light ? "shell.darkTheme" : "shell.lightTheme")}
            onClick={toggleTheme}
          >
            {light ? <Moon aria-hidden="true" /> : <Sun aria-hidden="true" />}
          </Button>
        </div>
      </header>
      <aside
        className={cn(
          "border-b border-border bg-card lg:sticky lg:top-0 lg:col-start-1 lg:row-span-2 lg:flex lg:max-h-dvh lg:flex-col lg:self-start lg:border-r lg:border-b-0",
          !menuOpen && "hidden",
        )}
      >
        <div className="hidden items-center gap-3 border-b border-border px-4 py-4 lg:flex">
          <div className="grid size-10 shrink-0 place-items-center rounded-lg bg-primary text-primary-foreground">
            <Shield className="size-5" aria-hidden="true" />
          </div>
          <div>
            <p className="text-base leading-5 font-bold tracking-wide">ARGUS</p>
            <p className="text-xs text-info-text">{t("shell.workspace")}</p>
          </div>
        </div>
        <nav
          id="main-navigation"
          aria-label={t("shell.navigation")}
          className="max-h-[55dvh] space-y-4 overflow-y-auto p-3 lg:max-h-none"
          onKeyDown={(event) => {
            if (menuOpen && event.key === "Escape") {
              setMenuOpen(false);
              menuToggle.current?.focus();
            }
          }}
        >
          {navigation.map(({ group, items }) => (
            <div key={group}>
              <p
                id={`nav-${group}`}
                className="px-2.5 pb-1 text-xs font-semibold tracking-wide text-info-text uppercase"
              >
                {t(`groups.${group}`)}
              </p>
              <ul aria-labelledby={`nav-${group}`} className="space-y-0.5">
                {items.map(({ key, path: to, icon: Icon }) => (
                  <li key={key}>
                    <Link
                      to={to}
                      activeOptions={{ exact: true }}
                      activeProps={{
                        className:
                          "bg-primary text-primary-foreground font-semibold",
                      }}
                      className="flex min-h-9 items-center gap-2.5 rounded-md px-2.5 py-1.5 text-sm hover:underline"
                      onClick={(event) => {
                        if (
                          menuOpen &&
                          !event.metaKey &&
                          !event.ctrlKey &&
                          !event.shiftKey &&
                          !event.altKey &&
                          page?.path === to
                        ) {
                          setMenuOpen(false);
                          main.current?.focus();
                        }
                      }}
                    >
                      <Icon aria-hidden="true" className="size-4 shrink-0" />
                      {t(`pages.${key}`)}
                    </Link>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </nav>
      </aside>
      <main
        id="main-content"
        ref={main}
        tabIndex={-1}
        className="mx-auto w-full max-w-6xl min-w-0 px-4 py-7 sm:px-8 sm:py-10 lg:col-start-2 lg:row-start-2"
      >
        <Outlet />
      </main>
    </div>
  );
}
