"use client";
// How pages in the browser talk to the API: always through /bff, which adds the
// login (see src/app/bff). The browser itself never sees a login token.
import { useCallback, useEffect, useState } from "react";
import { ApiError, messageOf, readError } from "./errors";

type Options = { method?: "GET" | "POST" | "PUT" | "PATCH" | "DELETE"; body?: object | FormData };

export async function api<T>(path: string, { method = "GET", body }: Options = {}): Promise<T> {
  const isForm = body instanceof FormData;
  const response = await fetch(`/bff/${path}`, {
    method,
    headers: body && !isForm ? { "Content-Type": "application/json" } : undefined,
    body: body ? (isForm ? body : JSON.stringify(body)) : undefined,
    cache: "no-store",
  });
  const text = await response.text();
  let data: unknown = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    /* not JSON: readError below has a message for it */
  }
  if (!response.ok) throw readError(response.status, data, response.headers.get("Retry-After"));
  return data as T;
}

export function goToLogin() {
  const here = window.location.pathname + window.location.search;
  window.location.assign(`/login?next=${encodeURIComponent(here)}`);
}

/** Loads something when the page opens. Pass null to load nothing yet. */
export function useApi<T>(path: string | null) {
  const [state, setState] = useState<{ path: string | null; data: T | null; error: ApiError | Error | null }>({
    path: null,
    data: null,
    error: null,
  });
  const [round, setRound] = useState(0);

  useEffect(() => {
    if (path === null) return;
    let stale = false; // a newer request was started, so ignore this answer
    api<T>(path).then(
      (data) => !stale && setState({ path, data, error: null }),
      (error: Error) => {
        if (stale) return;
        if (error instanceof ApiError && error.status === 401) return goToLogin();
        setState((old) => ({ path, data: old.path === path ? old.data : null, error }));
      },
    );
    return () => {
      stale = true;
    };
  }, [path, round]);

  const current = state.path === path;
  return {
    data: current ? state.data : null,
    error: current && state.error ? messageOf(state.error) : null,
    status: current && state.error instanceof ApiError ? state.error.status : null,
    loading: path !== null && !current,
    reload: useCallback(() => setRound((n) => n + 1), []),
    setData: useCallback((data: T) => setState({ path, data, error: null }), [path]),
  };
}

/** For buttons and forms: runs one action at a time and keeps its error. */
export function useAction() {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<ApiError | null>(null);
  const run = useCallback(async (action: () => Promise<void>) => {
    setBusy(true);
    setError(null);
    try {
      await action();
    } catch (problem) {
      if (problem instanceof ApiError && problem.status === 401 && problem.code !== "invalid_credentials") goToLogin();
      setError(problem instanceof ApiError ? problem : new ApiError(messageOf(problem), 0));
    } finally {
      setBusy(false);
    }
  }, []);
  return { busy, error, fields: error?.fields ?? {}, run, clear: useCallback(() => setError(null), []) };
}
