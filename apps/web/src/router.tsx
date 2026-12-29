import {
  createRootRoute,
  createRoute,
  createRouter,
  lazyRouteComponent,
  Link,
  type RouterHistory,
} from "@tanstack/react-router";
import { Activity } from "lucide-react";
import { useTranslation } from "react-i18next";
import { Shell } from "@/components/shell";
import { Button } from "@/components/ui/button";
import { pages, type Page } from "@/navigation";

function FoundationPage({ page }: { page: Page["key"] }) {
  const { t } = useTranslation();
  return (
    <>
      <h1 className="text-3xl font-bold tracking-tight">
        {t(`pages.${page}`)}
      </h1>
      <p className="mt-2 text-info-text">{t("shell.unavailable")}</p>
      {page === "overview" && (
        <Button asChild className="mt-5">
          <Link to="/status">
            <Activity aria-hidden="true" />
            {t("pages.status")}
          </Link>
        </Button>
      )}
    </>
  );
}

function NotFound() {
  const { t } = useTranslation();
  return (
    <>
      <h1 className="text-3xl font-bold tracking-tight">
        {t("shell.notFound")}
      </h1>
      <Link to="/" className="mt-4 inline-flex text-accent-text underline">
        {t("shell.backHome")}
      </Link>
    </>
  );
}

const rootRoute = createRootRoute({
  component: Shell,
  notFoundComponent: NotFound,
});
const StatusPage = lazyRouteComponent(
  () => import("@/status/status-page"),
  "StatusPage",
);
const routeTree = rootRoute.addChildren(
  pages.map(({ path, key }) =>
    createRoute({
      getParentRoute: () => rootRoute,
      path,
      component:
        key === "status" ? StatusPage : () => <FoundationPage page={key} />,
    }),
  ),
);

export function createAppRouter(history?: RouterHistory) {
  return createRouter({ routeTree, history, scrollRestoration: true });
}

declare module "@tanstack/react-router" {
  interface Register {
    router: ReturnType<typeof createAppRouter>;
  }
}
