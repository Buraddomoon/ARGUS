import { useQuery } from "@tanstack/react-query";
import {
  Activity,
  CircleAlert,
  CircleCheck,
  CircleMinus,
  Clock3,
  Layers,
  RefreshCw,
  Server,
  TriangleAlert,
} from "lucide-react";
import { Tooltip } from "radix-ui";
import { useId } from "react";
import { useTranslation } from "react-i18next";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  essentialComponents,
  fetchReadiness,
  optionalComponents,
  type HealthState,
} from "./readiness";

const healthAppearance = {
  ok: { variant: "success", icon: CircleCheck },
  down: { variant: "warning", icon: CircleAlert },
  degraded: { variant: "warning", icon: TriangleAlert },
  disabled: { variant: "default", icon: CircleMinus },
  unavailable: { variant: "default", icon: CircleAlert },
} as const;

function ComponentGroup({
  group,
  names,
  components,
}: {
  group: "essential" | "optional";
  names: readonly string[];
  components: ReadonlyMap<string, HealthState | null>;
}) {
  const { t } = useTranslation();
  const heading = useId();
  const GroupIcon = group === "essential" ? Server : Layers;
  const knownComponents = t("status.components", { returnObjects: true });

  return (
    <section
      aria-labelledby={heading}
      className="min-w-0 rounded-xl border border-border bg-card"
    >
      <h2
        id={heading}
        className="flex items-center gap-2.5 border-b border-border px-4 py-4 text-base font-semibold sm:px-5"
      >
        <GroupIcon
          className="size-[1.125rem] shrink-0 text-accent-text"
          aria-hidden="true"
        />
        {t(`status.${group}`)}
      </h2>
      <dl className="divide-y divide-border">
        {names.map((name) => {
          const reported = components.get(name);
          const state = reported ?? "unavailable";
          const { variant, icon: Icon } = healthAppearance[state];
          const unavailableReason =
            reported === undefined
              ? "missing"
              : reported === null
                ? "invalid"
                : "reported";
          const label = Object.hasOwn(knownComponents, name)
            ? knownComponents[name as keyof typeof knownComponents]
            : name;
          const badge = (
            <Badge variant={variant}>
              <Icon aria-hidden="true" />
              {t(`status.states.${state}`)}
            </Badge>
          );
          return (
            <div
              key={name}
              className="flex items-center justify-between gap-3 px-4 py-3 sm:px-5"
            >
              <dt className="min-w-0 text-sm font-medium wrap-anywhere">
                {label}
              </dt>
              <dd className="shrink-0">
                {state === "unavailable" ? (
                  <Tooltip.Root>
                    <Tooltip.Trigger asChild>
                      <button
                        type="button"
                        className="cursor-help rounded-md"
                        aria-label={t("status.unavailableComponent", {
                          component: label,
                        })}
                      >
                        {badge}
                      </button>
                    </Tooltip.Trigger>
                    <Tooltip.Portal>
                      <Tooltip.Content
                        sideOffset={6}
                        className="z-20 max-w-64 rounded-md border border-info-text bg-card px-3 py-2 text-sm text-card-foreground"
                      >
                        {t(`status.unavailableReasons.${unavailableReason}`)}
                      </Tooltip.Content>
                    </Tooltip.Portal>
                  </Tooltip.Root>
                ) : (
                  badge
                )}
              </dd>
            </div>
          );
        })}
      </dl>
    </section>
  );
}

export function StatusPage() {
  const { t, i18n } = useTranslation();
  const health = useQuery({
    queryKey: ["health", "ready"],
    queryFn: ({ signal }) => fetchReadiness(signal),
    retry: false,
    refetchOnWindowFocus: false,
  });
  const data = health.data;
  const observedAt = data ? new Date(health.dataUpdatedAt) : undefined;
  const formattedObservation =
    observedAt &&
    new Intl.DateTimeFormat(i18n.resolvedLanguage, {
      dateStyle: "medium",
      timeStyle: "medium",
    }).format(observedAt);
  const optionalNames = [
    ...new Set<string>([
      ...optionalComponents,
      ...(data?.components.keys() ?? []),
    ]),
  ].filter(
    (name) => !essentialComponents.some((essential) => essential === name),
  );
  const hasPartialData =
    data &&
    data.components.size > 0 &&
    [...essentialComponents, ...optionalNames].some(
      (name) => data.components.get(name) == null,
    );

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div className="max-w-2xl space-y-2">
          <div className="mb-4 grid size-12 place-items-center rounded-xl border border-border bg-card text-accent-text">
            <Activity className="size-6" aria-hidden="true" />
          </div>
          <h1 className="text-3xl font-bold tracking-tight sm:text-4xl">
            {t("pages.status")}
          </h1>
          <p className="text-sm leading-relaxed text-info-text sm:text-base">
            {t("status.description")}
          </p>
        </div>
        <Button
          aria-disabled={health.isFetching}
          onClick={() => {
            if (!health.isFetching) void health.refetch();
          }}
        >
          <RefreshCw
            aria-hidden="true"
            className={
              health.isFetching ? "motion-safe:animate-spin" : undefined
            }
          />
          {t(health.isError ? "status.retry" : "status.refresh")}
        </Button>
      </div>

      <div role="status" className="empty:sr-only">
        {health.isPending ? (
          <p className="rounded-xl border border-border bg-card p-5">
            {t("status.loading")}
          </p>
        ) : health.isFetching ? (
          <p className="text-sm text-info-text">{t("status.refreshing")}</p>
        ) : data && !health.isError ? (
          <span className="sr-only">
            {t("status.readiness")} ·{" "}
            {t(data.ready ? "status.ready" : "status.notReady")} ·{" "}
            {formattedObservation}
          </span>
        ) : null}
      </div>
      {health.isError && (
        <div
          role="alert"
          className="flex gap-3 rounded-xl border border-border bg-card p-4"
        >
          <TriangleAlert
            className="mt-0.5 size-5 shrink-0 text-high-text"
            aria-hidden="true"
          />
          <div className="text-sm">
            <p className="font-semibold">{t("status.error")}</p>
            {data && <p className="mt-1 text-info-text">{t("status.stale")}</p>}
          </div>
        </div>
      )}

      {data && (
        <>
          <div className="grid gap-4 rounded-xl border border-border bg-card p-4 sm:grid-cols-2 sm:p-5">
            <dl>
              <dt className="flex items-center gap-3 text-sm text-info-text">
                <Activity
                  className="size-5 shrink-0 text-accent-text"
                  aria-hidden="true"
                />
                {t("status.readiness")}
              </dt>
              <dd className="mt-1.5 ml-8">
                <Badge variant={data.ready ? "success" : "warning"}>
                  {data.ready ? (
                    <CircleCheck aria-hidden="true" />
                  ) : (
                    <CircleAlert aria-hidden="true" />
                  )}
                  {t(data.ready ? "status.ready" : "status.notReady")}
                </Badge>
              </dd>
            </dl>
            <dl>
              <dt className="flex items-center gap-3 text-sm text-info-text">
                <Clock3
                  className="size-5 shrink-0 text-accent-text"
                  aria-hidden="true"
                />
                {t("status.observedAt")}
              </dt>
              <dd className="mt-1.5 ml-8">
                <time
                  dateTime={observedAt?.toISOString()}
                  className="font-mono text-sm"
                >
                  {formattedObservation}
                </time>
              </dd>
            </dl>
          </div>
          {data.components.size === 0 ? (
            <p className="rounded-xl border border-border bg-card p-5">
              {t("status.empty")}
            </p>
          ) : (
            <>
              {hasPartialData && (
                <p className="text-sm text-info-text">{t("status.partial")}</p>
              )}
              <Tooltip.Provider>
                <div className="grid items-start gap-4 md:grid-cols-2">
                  <ComponentGroup
                    group="essential"
                    names={essentialComponents}
                    components={data.components}
                  />
                  <ComponentGroup
                    group="optional"
                    names={optionalNames}
                    components={data.components}
                  />
                </div>
              </Tooltip.Provider>
            </>
          )}
        </>
      )}
    </div>
  );
}
