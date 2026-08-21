import { useMutation } from "@tanstack/react-query";

import { apiClient } from "../api/client";
import type {
  AICoachResponse,
} from "../types/aiCoach";

interface AICoachRequest {
  leagueMemberId: number;
  message: string;
}

export function useAICoach() {
  return useMutation({
    mutationFn: async ({
      leagueMemberId,
      message,
    }: AICoachRequest) => {
      const response =
        await apiClient.post<AICoachResponse>(
          `/ai-coach/members/${leagueMemberId}/chat`,
          {
            message,
          },
        );

      return response.data;
    },
  });
}