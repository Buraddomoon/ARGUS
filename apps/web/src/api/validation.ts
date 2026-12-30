import { ApiError, isRecord } from "./client";

const validationType = "urn:uuid:7c86ffb4-25b4-46ba-ba04-59df01279736";
type FieldPath = readonly (number | string)[];

function isFieldPath(path: unknown): path is FieldPath {
  return (
    Array.isArray(path) &&
    path.every(
      (segment) =>
        typeof segment === "string" ||
        (Number.isInteger(segment) && segment >= 0),
    )
  );
}

export function formValidationMessages(
  error: unknown,
  messageForCode: (code: string) => string,
) {
  const fields = new Map<string, string[]>();
  const form: string[] = [];
  if (
    error instanceof ApiError &&
    error.response.status === 422 &&
    error.problem?.type === validationType &&
    isRecord(error.body) &&
    Array.isArray(error.body.errors)
  ) {
    for (const entry of error.body.errors as unknown[]) {
      if (!isRecord(entry) || typeof entry.code !== "string") continue;
      const message = messageForCode(entry.code);
      if (
        entry.source === "body" &&
        isFieldPath(entry.path) &&
        entry.path.length
      ) {
        const key = JSON.stringify(entry.path);
        const messages = fields.get(key) ?? [];
        messages.push(message);
        fields.set(key, messages);
      } else {
        form.push(message);
      }
    }
  }
  return {
    form,
    forField: (path: FieldPath): readonly string[] =>
      fields.get(JSON.stringify(path)) ?? [],
  };
}
