import { useQuery } from "@tanstack/react-query";

import { apiClient } from "../api/client";
import type { ProactiveCoachBrief } from "../types/proactiveCoach";

async function fetchBrief(
  leagueMemberId: number,
): Promise<ProactiveCoachBrief> {
  const { data } = await apiClient.get<ProactiveCoachBrief>(
    `/ai-coach/members/${leagueMemberId}/proactive-brief`,
    {
      params: {
        maximum_actions: 5,
      },
    },
  );

  return data;
}

export function useProactiveCoach(
  leagueMemberId: number,
) {
  return useQuery({
    queryKey: [
      "proactive-coach",
      leagueMemberId,
    ],
    queryFn: () =>
      fetchBrief(
        leagueMemberId,
      ),
    staleTime: 60_000,
  });
}