import {
  useMutation,
  useQueryClient,
} from "@tanstack/react-query";

import {
  apiClient,
} from "../api/client";
import type {
  RealSyncResponse,
} from "../types/coach";


export function useSync() {
  const queryClient =
    useQueryClient();

  return useMutation({
    mutationFn: async (): Promise<RealSyncResponse> => {
      const response =
        await apiClient.post<RealSyncResponse>(
          "/sync/real",
        );

      return response.data;
    },

    onSuccess: async (
      result,
    ) => {
      const leagueMemberId =
        result.league_member_id;

      await Promise.all([
        queryClient.invalidateQueries({
          queryKey: [
            "coach-plan",
            leagueMemberId,
          ],
        }),

        queryClient.invalidateQueries({
          queryKey: [
            "proactive-coach",
            leagueMemberId,
          ],
        }),

        queryClient.invalidateQueries({
          queryKey: [
            "transfer-optimizations",
            leagueMemberId,
          ],
        }),

        queryClient.invalidateQueries({
          queryKey: [
            "player-details",
          ],
        }),
      ]);

      await Promise.all([
        queryClient.refetchQueries({
          queryKey: [
            "coach-plan",
            leagueMemberId,
          ],
          type: "active",
        }),

        queryClient.refetchQueries({
          queryKey: [
            "proactive-coach",
            leagueMemberId,
          ],
          type: "active",
        }),

        queryClient.refetchQueries({
          queryKey: [
            "transfer-optimizations",
            leagueMemberId,
          ],
          type: "active",
        }),
      ]);
    },
  });
}