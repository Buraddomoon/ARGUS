import {
  QueryClient,
  QueryClientProvider,
  useMutation,
} from "@tanstack/react-query";
import {
  act,
  cleanup,
  render,
  renderHook,
  screen,
  waitFor,
} from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { setupServer } from "msw/node";
import type { PropsWithChildren } from "react";
import { afterAll, afterEach, beforeAll, expect, test, vi } from "vitest";
import { api, ApiError, createApiClient } from "@/api/client";
import { useEtagMutation, usePaginatedList } from "@/api/hooks";
import { formValidationMessages } from "@/api/validation";
import { firstFindingsPage, validationLocation } from "./fixtures/rest-v1.json";

type Finding = (typeof firstFindingsPage.items)[number];
type FindingsPage = Omit<typeof firstFindingsPage, "next_cursor"> & {
  next_cursor: string | null;
};
type ListQuery = {
  limit: number;
  sort: string;
  cursor?: string;
  priority?: string;
};
type Edit = { priority: string };
type ValidationInput = { items: { limit: string }[] };
type JsonResponse<Body> = { content: { "application/json": Body } };
type TestPaths = {
  "/api/v1/findings": {
    get: {
      parameters: { query: ListQuery };
      responses: { 200: JsonResponse<FindingsPage> };
    };
  };
  "/api/v1/findings/{id}": {
    get: {
      parameters: { path: { id: string } };
      responses: { 200: JsonResponse<Finding> };
    };
    patch: {
      parameters: { path: { id: string } };
      requestBody: { content: { "application/json": Edit } };
      responses: { 200: JsonResponse<Finding> };
    };
  };
  "/api/v1/example": {
    post: {
      requestBody: { content: { "application/json": ValidationInput } };
      responses: { 204: { content?: never } };
    };
  };
};

const requestId = "019b3f00-0000-7000-8000-000000000010";
const url = (path: string) => new URL(path, location.origin).href;
const server = setupServer();

function problem(status: number, type: string, title: string, extensions = {}) {
  return HttpResponse.json(
    {
      type,
      title,
      status,
      detail: "Synthetic response from the REST API contract example.",
      instance: `urn:uuid:${requestId}`,
      request_id: requestId,
      ...extensions,
    },
    {
      status,
      headers: {
        "Content-Type": "application/problem+json; charset=utf-8",
        "X-Request-ID": requestId,
      },
    },
  );
}

function queryContext() {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false, gcTime: Infinity } },
  });
  function wrapper({ children }: PropsWithChildren) {
    return (
      <QueryClientProvider client={client}>{children}</QueryClientProvider>
    );
  }
  return { client, wrapper };
}

beforeAll(() => server.listen({ onUnhandledFrame: "error" }));
afterEach(() => {
  cleanup();
  server.resetHandlers();
});
afterAll(() => server.close());

test("uses the generated metadata operation without a CSRF header", async () => {
  const getCsrfToken = vi.fn(() => "test-csrf");
  const client = createApiClient(getCsrfToken);
  server.use(
    http.get(url("/api/v1/meta"), ({ request }) => {
      expect(request.credentials).toBe("same-origin");
      expect(request.headers.get("X-CSRF-Token")).toBeNull();
      return HttpResponse.json({
        api_version: "v1",
        server_version: "0.0.0",
        supported_bundle_formats: [1],
      });
    }),
  );

  const { data } = await client.GET("/api/v1/meta");
  expect(data?.supported_bundle_formats).toEqual([1]);
  expect(getCsrfToken).not.toHaveBeenCalled();
  await expect(
    client.GET("/api/v1/meta", { baseUrl: "https://example.invalid" }),
  ).rejects.toThrow("API requests must use the application's origin");
});

test("displays the documented 422 message at its nested form field", async () => {
  server.use(
    http.post(url("/api/v1/example"), async ({ request }) => {
      expect(await request.json()).toEqual({ items: [{ limit: "bad" }] });
      return problem(
        422,
        "urn:uuid:7c86ffb4-25b4-46ba-ba04-59df01279736",
        "Unprocessable Content",
        {
          errors: [
            validationLocation,
            { source: "body", path: [], code: "invalid_body" },
            { ...validationLocation, source: "query" },
          ],
        },
      );
    }),
  );
  const client = createApiClient<TestPaths>();
  const { wrapper } = queryContext();
  const invalidInteger = "Enter a whole number.";

  function ExampleForm() {
    const save = useMutation({
      mutationFn: () =>
        client.POST("/api/v1/example", { body: { items: [{ limit: "bad" }] } }),
    });
    const messages = formValidationMessages(save.error, (code) =>
      code === "int_parsing" ? invalidInteger : "Review the submitted values.",
    );
    const limitMessages = messages.forField(["items", 0, "limit"]);
    return (
      <form
        onSubmit={(event) => {
          event.preventDefault();
          save.mutate();
        }}
      >
        <label htmlFor="first-limit">First limit</label>
        <input
          id="first-limit"
          defaultValue="bad"
          aria-invalid={Boolean(limitMessages.length)}
          aria-describedby={
            limitMessages.length ? "first-limit-error" : undefined
          }
        />
        <span id="first-limit-error">{limitMessages.join(" ")}</span>
        <label htmlFor="second-limit">Second limit</label>
        <input
          id="second-limit"
          aria-invalid={Boolean(
            messages.forField(["items", 1, "limit"]).length,
          )}
        />
        <button type="submit">Save</button>
        {messages.form.length > 0 && (
          <p role="alert">{messages.form.join(" ")}</p>
        )}
        {save.error instanceof ApiError && (
          <output>{save.error.problem?.request_id}</output>
        )}
      </form>
    );
  }

  render(<ExampleForm />, { wrapper });
  await userEvent.click(screen.getByRole("button", { name: "Save" }));
  expect((await screen.findByText(requestId)).textContent).toBe(requestId);
  const first = screen.getByRole("textbox", { name: "First limit" });
  expect(first.getAttribute("aria-invalid")).toBe("true");
  expect(
    document.getElementById(first.getAttribute("aria-describedby")!)
      ?.textContent,
  ).toBe(invalidInteger);
  const second = screen.getByRole("textbox", { name: "Second limit" });
  expect(second.getAttribute("aria-invalid")).toBe("false");
  expect(screen.getByRole("alert").textContent).toBe(
    "Review the submitted values. Enter a whole number.",
  );
});

test("keeps the documented sort and cutoff across cursor pages and resets for new filters", async () => {
  const requests: Record<string, string>[] = [];
  server.use(
    http.get(url("/api/v1/findings"), ({ request }) => {
      const params = Object.fromEntries(new URL(request.url).searchParams);
      requests.push(params);
      if (params.cursor || params.priority) {
        return HttpResponse.json({
          items: [],
          as_of: firstFindingsPage.as_of,
          next_cursor: null,
        });
      }
      return HttpResponse.json(firstFindingsPage);
    }),
  );
  const client = createApiClient<TestPaths>();
  const { wrapper } = queryContext();
  const query: ListQuery = { limit: 2, sort: "-priority,first_seen" };

  const { result, rerender } = renderHook(
    (params: ListQuery) =>
      usePaginatedList({
        queryKey: ["findings"],
        query: params,
        fetchPage: async (query, signal) => {
          const { data } = await client.GET("/api/v1/findings", {
            params: { query },
            signal,
          });
          if (!data) throw new Error("Missing findings page");
          return data;
        },
      }),
    { wrapper, initialProps: query },
  );

  await waitFor(() =>
    expect(result.current.data?.pages).toEqual([firstFindingsPage]),
  );
  expect(result.current.hasNextPage).toBe(true);
  await act(async () => {
    await result.current.fetchNextPage();
  });
  await waitFor(() => expect(result.current.data?.pages).toHaveLength(2));
  expect(result.current.data?.pages.map(({ as_of }) => as_of)).toEqual([
    firstFindingsPage.as_of,
    firstFindingsPage.as_of,
  ]);
  expect(result.current.hasNextPage).toBe(false);
  rerender({ ...query, priority: "P1" });
  await waitFor(() => expect(result.current.data?.pages[0].items).toEqual([]));
  expect(result.current.data?.pages).toHaveLength(1);
  expect(requests).toEqual([
    { limit: "2", sort: query.sort },
    { limit: "2", sort: query.sort, cursor: firstFindingsPage.next_cursor },
    { limit: "2", sort: query.sort, priority: "P1" },
  ]);
});

test("uses the current CSRF token and the read ETag, then surfaces a stale edit", async () => {
  const finding = firstFindingsPage.items[0];
  const path = { id: finding.id };
  const route = "/api/v1/findings/{id}";
  const detail = url(`/api/v1/findings/${path.id}`);
  const queryKey = ["findings", path.id];
  let version = '"1"';
  const patches: { csrf: string | null; etag: string | null }[] = [];
  server.use(
    http.get(detail, () =>
      HttpResponse.json(finding, { headers: { ETag: version } }),
    ),
    http.patch(detail, async ({ request }) => {
      const csrf = request.headers.get("X-CSRF-Token");
      const etag = request.headers.get("If-Match");
      patches.push({ csrf, etag });
      if (etag !== version) {
        return problem(
          412,
          "urn:uuid:ccf62f9f-5c0f-4ef9-8bc0-4798215170e6",
          "Precondition Failed",
        );
      }
      expect(await request.json()).toEqual({ priority: "P2" });
      version = '"2"';
      return HttpResponse.json(
        { ...finding, priority: "P2" },
        { headers: { ETag: version } },
      );
    }),
  );

  let token = "earlier";
  const apiClient = createApiClient<TestPaths>(() => token);
  const { response } = await apiClient.GET(route, { params: { path } });
  const etag = response.headers.get("ETag")!;
  expect(etag).toBe('"1"');
  token = "current";
  const { client, wrapper } = queryContext();
  client.setQueryData(queryKey, finding);
  const invalidate = vi.spyOn(client, "invalidateQueries");
  const { result } = renderHook(
    () =>
      useEtagMutation({
        mutate: (body: Edit, headers) =>
          apiClient.PATCH(route, { body, headers, params: { path } }),
        invalidate: [queryKey],
      }),
    { wrapper },
  );
  const edit = { input: { priority: "P2" }, etag };
  await act(async () => {
    const { response } = await result.current.mutateAsync(edit);
    expect(response.headers.get("ETag")).toBe('"2"');
  });
  expect(client.getQueryState(queryKey)?.isInvalidated).toBe(true);

  await act(async () => {
    await expect(result.current.mutateAsync(edit)).rejects.toMatchObject({
      name: "ApiError",
      response: { status: 412 },
      problem: { title: "Precondition Failed", request_id: requestId },
    });
  });
  expect(invalidate).toHaveBeenCalledExactlyOnceWith({ queryKey });
  expect(patches).toEqual([
    { csrf: "current", etag: '"1"' },
    { csrf: "current", etag: '"1"' },
  ]);
});

test("keeps the HTTP status when a proxy error or malformed problem has no details", async () => {
  server.use(
    http.get(url("/api/v1/meta"), () =>
      HttpResponse.html("<p>Bad Gateway</p>", { status: 502 }),
    ),
  );
  await expect(api.GET("/api/v1/meta")).rejects.toMatchObject({
    message: "Request failed (502)",
    response: { status: 502 },
    problem: undefined,
  });
  server.use(
    http.get(
      url("/api/v1/meta"),
      () =>
        new HttpResponse("{", {
          status: 500,
          headers: { "Content-Type": "application/problem+json" },
        }),
    ),
  );
  await expect(api.GET("/api/v1/meta")).rejects.toMatchObject({
    message: "Request failed (500)",
    response: { status: 500 },
    problem: undefined,
  });
});
