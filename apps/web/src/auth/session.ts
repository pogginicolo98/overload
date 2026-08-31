/**
 * Who is signed in, and how that changes.
 *
 * Server state, so it lives in TanStack Query (D29) rather than in a store of
 * ours. There is exactly one cache of API data in this client, and this is part
 * of it.
 */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { ApiError, api, unwrap } from "@/api/client";
import type { components } from "@/api/schema";

export type CurrentUser = components["schemas"]["User"];

export const CURRENT_USER_KEY = ["current-user"] as const;

/**
 * The signed-in account, or `null` when nobody is.
 *
 * A 401 is an answer and not a failure: it is what a cold start receives, and
 * turning it into `null` here is what keeps every caller from having to know
 * that a status code can mean "show the login form".
 */
async function fetchCurrentUser(): Promise<CurrentUser | null> {
  try {
    return await unwrap(api.GET("/api/v1/me/"));
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) return null;
    throw error;
  }
}

export function useCurrentUser() {
  return useQuery({
    queryKey: CURRENT_USER_KEY,
    queryFn: fetchCurrentUser,
    // Retrying would delay the login form on every cold start with no network,
    // and there is nothing to gain: a 401 is already an answer.
    retry: false,
    staleTime: Infinity,
  });
}

export function useSignIn() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (credentials: { username_or_email: string; password: string }) =>
      unwrap(api.POST("/api/v1/auth/sign-in/", { body: credentials })),
    onSuccess: (user) => {
      // The answer to signing in *is* the current user, so writing it into the
      // cache saves the round trip that would otherwise follow immediately.
      queryClient.setQueryData(CURRENT_USER_KEY, user);
    },
  });
}

export function useSignOut() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: () => unwrap(api.POST("/api/v1/auth/sign-out/", {})),
    onSuccess: () => {
      // What we already know, rather than a round trip to be told it.
      queryClient.setQueryData(CURRENT_USER_KEY, null);
      // And everything else goes, because all of it was read as somebody and
      // the next person's screen must not be built out of it. Removed rather
      // than invalidated: an invalidation refetches, which is a request as that
      // person for data that is no longer theirs.
      //
      // Not queryClient.clear(), which would take this query with it — the
      // observer then keeps rendering what it last had, and the interface stays
      // on the signed-in screen. There is a test for that.
      queryClient.removeQueries({
        predicate: (query) => query.queryKey[0] !== CURRENT_USER_KEY[0],
      });
    },
  });
}

/** The code a failure carries, which is the only part of it that is contract. */
export function errorCodeOf(error: unknown): string {
  return error instanceof ApiError ? error.code : "unexpected_error";
}

/**
 * The translation keys for a failure, most specific first.
 *
 * The fallback is not decoration. § The API contract lets the server add a code
 * at any time, and i18next renders a key it cannot find as the key itself — so
 * without this, a client that has not been updated puts
 * `errors.a_code_from_the_future` on the screen. Every place that shows a
 * failure goes through here, so no screen can forget it.
 */
export function errorKeys(error: unknown): [string, string] {
  return [`errors.${errorCodeOf(error)}`, "errors.unexpected_error"];
}
