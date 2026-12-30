import { api, ApiError, isRecord } from "@/api/client";
import type { components } from "@/api/schema";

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
] as const satisfies readonly (
  | components["schemas"]["Readiness"]["components"][string]
  | "degraded"
  | "unavailable"
)[];
export type HealthState = (typeof healthStates)[number];

function readHealth(value: unknown): HealthState | null {
  return healthStates.find((state) => state === value) ?? null;
}

export async function fetchReadiness(signal: AbortSignal) {
  let ready: boolean;
  let body: unknown;
  try {
    const result = await api.GET("/health/ready", {
      cache: "no-store",
      signal: AbortSignal.any([signal, AbortSignal.timeout(8_000)]),
    });
    if (result.response.status !== 200) {
      throw new Error("Unexpected status from the readiness endpoint");
    }
    ready = true;
    body = result.data;
  } catch (error) {
    if (!(error instanceof ApiError) || error.response.status !== 503) {
      throw error;
    }
    ready = false;
    body = error.body;
  }

  if (
    !isRecord(body) ||
    !isRecord(body.components) ||
    body.status !== (ready ? "ok" : 503)
  ) {
    throw new Error("Readiness response does not match the health contract");
  }

  return {
    ready,
    components: new Map(
      Object.entries(body.components).map(([key, value]) => [
        key,
        readHealth(value),
      ]),
    ),
  };
}
