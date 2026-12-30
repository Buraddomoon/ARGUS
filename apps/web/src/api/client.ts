import createClient from "openapi-fetch";
import type { paths } from "./schema";

type ProblemDetails =
  paths["/api/v1/meta"]["get"]["responses"][500]["content"]["application/problem+json"];

export function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function isProblemDetails(value: unknown): value is ProblemDetails {
  return (
    isRecord(value) &&
    typeof value.type === "string" &&
    typeof value.title === "string" &&
    typeof value.status === "number" &&
    typeof value.detail === "string" &&
    typeof value.instance === "string" &&
    typeof value.request_id === "string"
  );
}

export class ApiError extends Error {
  readonly problem: ProblemDetails | undefined;

  constructor(
    readonly response: Response,
    readonly body: unknown,
  ) {
    const problem =
      isProblemDetails(body) && body.status === response.status
        ? body
        : undefined;
    super(problem?.title ?? `Request failed (${response.status})`);
    this.name = "ApiError";
    this.problem = problem;
  }
}

const problemMediaType = "application/problem+json";
const safeMethods = new Set(["GET", "HEAD", "OPTIONS", "TRACE"]);

export function createApiClient<Schema extends object = paths>(
  getCsrfToken?: () => string | undefined,
) {
  const origin = window.location.origin;
  const client = createClient<Schema>({
    baseUrl: origin,
    credentials: "same-origin",
    mode: "same-origin",
    headers: { Accept: `application/json, ${problemMediaType}` },
    fetch: (request) => globalThis.fetch(request),
  });
  client.use({
    onRequest({ request }) {
      if (new URL(request.url).origin !== origin) {
        throw new TypeError("API requests must use the application's origin");
      }
      if (!safeMethods.has(request.method)) {
        const token = getCsrfToken?.();
        if (token) request.headers.set("X-CSRF-Token", token);
      }
    },
    async onResponse({ response }) {
      if (response.ok) return;
      const mediaType = response.headers
        .get("Content-Type")
        ?.split(";")[0]
        .trim()
        .toLowerCase();
      const body: unknown =
        mediaType === problemMediaType
          ? await response.json().catch((error: unknown) => {
              if (!(error instanceof SyntaxError)) throw error;
            })
          : undefined;
      throw new ApiError(response, body);
    },
  });
  return client;
}

export const api = createApiClient();
