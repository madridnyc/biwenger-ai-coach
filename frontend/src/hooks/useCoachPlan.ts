import { useQuery } from "@tanstack/react-query";

import {
  longRunningApiClient,
} from "../api/client";
import type {
  PlanningResult,
} from "../types/coach";

const COACH_PLAN_STALE_TIME_MS =
  5 * 60 * 1000;

const COACH_PLAN_GC_TIME_MS =
  15 * 60 * 1000;

export function useCoachPlan(
  leagueMemberId: number,
) {
  return useQuery({
    queryKey: [
      "coach-plan",
      leagueMemberId,
    ],

    queryFn: async ({
      signal,
    }) => {
      const response =
        await longRunningApiClient.get<PlanningResult>(
          `/coach/members/${leagueMemberId}/daily-plan`,
          {
            signal,
          },
        );

      return response.data;
    },

    enabled:
      Number.isInteger(
        leagueMemberId,
      ) &&
      leagueMemberId > 0,

    retry: false,

    staleTime:
      COACH_PLAN_STALE_TIME_MS,

    gcTime:
      COACH_PLAN_GC_TIME_MS,

    refetchOnMount: false,
    refetchOnWindowFocus: false,
    refetchOnReconnect: false,
  });
}