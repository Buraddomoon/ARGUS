export const essentialComponents = [
  "api",
  "postgres",
  "redis",
  "worker",
] as const;
export const optionalComponents = [
  "runner",
  "scanners",
  "dast",
  "smtp",
  "greenbone",
  "kev",
  "epss",
  "nvd",
  "cve",
  "osv",
  "cwe",
] as const;

const healthStates = [
  "ok",
  "down",
  "degraded",
  "disabled",
  "unavailable",
] as const;
export type HealthState = (typeof healthStates)[number];

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function readHealth(value: unknown): HealthState | null {
  return healthStates.find((state) => state === value) ?? null;
}

export async function fetchReadiness(signal: AbortSignal) {
  const response = await fetch("/health/ready", {
    headers: { Accept: "application/json, application/problem+json" },
    cache: "no-store",
    signal: AbortSignal.any([signal, AbortSignal.timeout(8_000)]),
  });
  if (response.status !== 200 && response.status !== 503) {
    throw new Error(`Readiness request failed (${response.status})`);
  }

  const body: unknown = await response.json();
  if (
    !isRecord(body) ||
    !isRecord(body.components) ||
    (response.status === 200 && body.status !== "ok") ||
    (response.status === 503 && body.status !== 503)
  ) {
    throw new Error("Readiness response does not match the health contract");
  }

  return {
    ready: response.status === 200,
    components: new Map(
      Object.entries(body.components).map(([key, value]) => [
        key,
        readHealth(value),
      ]),
    ),
  };
}
