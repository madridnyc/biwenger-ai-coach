import { useQuery } from "@tanstack/react-query";

import { apiClient } from "../api/client";
import type {
  TransferOptimizationResponse,
} from "../types/transfers";

export function useTransferOptimizations(
  leagueMemberId: number,
) {
  return useQuery({
    queryKey: [
      "transfer-optimizations",
      leagueMemberId,
    ],
    queryFn: async () => {
      const response =
        await apiClient.get<TransferOptimizationResponse>(
          `/transfer-optimizations/members/${leagueMemberId}`,
        );

      return response.data;
    },
    enabled: leagueMemberId > 0,
    retry: 1,
    staleTime: 60_000,
  });
}