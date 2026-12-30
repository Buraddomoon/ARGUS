import {
  useInfiniteQuery,
  useMutation,
  useQueryClient,
  type QueryKey,
} from "@tanstack/react-query";

type CursorPage = {
  items: readonly unknown[];
  as_of: string;
  next_cursor: string | null;
};

export function usePaginatedList<
  Query extends object,
  Page extends CursorPage,
>({
  queryKey,
  query,
  fetchPage,
}: {
  queryKey: QueryKey;
  query: Query;
  fetchPage: (
    params: Query & { cursor?: string },
    signal: AbortSignal,
  ) => Promise<Page>;
}) {
  return useInfiniteQuery({
    queryKey: [...queryKey, query],
    initialPageParam: undefined as string | undefined,
    queryFn: ({ pageParam, signal }) =>
      fetchPage({ ...query, cursor: pageParam }, signal),
    getNextPageParam: (page) => page.next_cursor ?? undefined,
  });
}

export function useEtagMutation<Input, Result>({
  mutate,
  invalidate,
}: {
  mutate: (input: Input, headers: { "If-Match": string }) => Promise<Result>;
  invalidate: readonly QueryKey[];
}) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: ({ input, etag }: { input: Input; etag: string }) =>
      mutate(input, { "If-Match": etag }),
    retry: false,
    onSuccess: async () => {
      await Promise.all(
        invalidate.map((queryKey) => client.invalidateQueries({ queryKey })),
      );
    },
  });
}
