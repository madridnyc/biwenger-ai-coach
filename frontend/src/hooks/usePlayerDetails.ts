import {
  useQuery,
} from "@tanstack/react-query";

import {
  apiClient,
} from "../api/client";

import type {
  PlayerHistory,
  PlayerPrediction,
  PlayerRole,
} from "../types/coach";

export interface PlayerDetails {
  prediction: PlayerPrediction;
  role: PlayerRole;
  history: PlayerHistory;
}

export function usePlayerDetails(
  playerId: number | null,
) {
  return useQuery({
    queryKey: [
      "player-details",
      playerId,
    ],

    queryFn: async (): Promise<
      PlayerDetails
    > => {
      if (playerId === null) {
        throw new Error(
          "No se ha seleccionado ningún jugador.",
        );
      }

      const [
        predictionResponse,
        roleResponse,
        historyResponse,
      ] = await Promise.all([
        apiClient.get<PlayerPrediction>(
          `/predictions/players/${playerId}`,
        ),

        apiClient.get<PlayerRole>(
          `/player-roles/players/${playerId}`,
        ),

        apiClient.get<PlayerHistory>(
          `/players/${playerId}/history`,
        ),
      ]);

      return {
        prediction:
          predictionResponse.data,

        role:
          roleResponse.data,

        history:
          historyResponse.data,
      };
    },

    enabled:
      playerId !== null,

    staleTime: 0,

    refetchOnMount: true,

    retry: 1,
  });
}