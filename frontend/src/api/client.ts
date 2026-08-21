import axios, {
  AxiosError,
  type AxiosRequestConfig,
} from "axios";

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL?.trim() ||
  "http://127.0.0.1:8001";

const DEFAULT_TIMEOUT_MS =
  120_000;

const LONG_OPERATION_TIMEOUT_MS =
  600_000;

const DEFAULT_HEADERS = {
  Accept: "application/json",
  "Content-Type": "application/json",
};

export const apiClient =
  axios.create({
    baseURL: API_BASE_URL,
    timeout: DEFAULT_TIMEOUT_MS,
    headers: DEFAULT_HEADERS,
  });

export const longRunningApiClient =
  axios.create({
    baseURL: API_BASE_URL,
    timeout:
      LONG_OPERATION_TIMEOUT_MS,
    headers: DEFAULT_HEADERS,
  });

export interface BiwengerLineupRequest {
  league_member_id: number;

  formation:
    | "3-4-3"
    | "3-5-2"
    | "4-1-4-1"
    | "4-2-3-1"
    | "4-3-3"
    | "4-4-2"
    | "5-3-2"
    | "5-4-1";

  starter_player_ids: number[];

  reserve_player_ids:
    Array<number | null>;

  captain_player_id:
    number | null;

  striker_player_id:
    number | null;
}

export interface BiwengerLineupPlayer {
  player_id: number;
  biwenger_id: number;
  player_name: string;
}

export interface BiwengerLineupPreviewResponse {
  league_member_id: number;
  formation: string;

  starters:
    BiwengerLineupPlayer[];

  reserves:
    Array<
      BiwengerLineupPlayer | null
    >;

  captain:
    BiwengerLineupPlayer | null;

  striker:
    BiwengerLineupPlayer | null;

  valid: boolean;
}

export interface BiwengerCurrentLineupResponse {
  formation: string | null;

  starter_biwenger_ids:
    number[];

  reserve_biwenger_ids:
    Array<number | null>;

  captain_biwenger_id:
    number | null;

  striker_biwenger_id:
    number | null;

  starter_player_ids:
    number[];

  reserve_player_ids:
    Array<number | null>;

  captain_player_id:
    number | null;

  striker_player_id:
    number | null;

  raw_lineup:
    Record<string, unknown>;
}

export interface BiwengerLineupSaveResponse {
  success: boolean;
  verified: boolean;
  message: string;

  biwenger_response:
    Record<string, unknown>;

  current_lineup:
    | BiwengerCurrentLineupResponse
    | null;
}

interface ApiErrorResponse {
  detail?: unknown;
  message?: unknown;
}

function createRequestConfig(
  signal?: AbortSignal,
): AxiosRequestConfig {
  if (!signal) {
    return {};
  }

  return {
    signal,
  };
}

export function getApiErrorMessage(
  error: unknown,
  fallbackMessage = (
    "Se produjo un error al comunicarse con el backend."
  ),
): string {
  if (
    axios.isAxiosError<ApiErrorResponse>(
      error,
    )
  ) {
    const axiosError =
      error as AxiosError<ApiErrorResponse>;

    if (
      axiosError.code ===
      "ERR_CANCELED"
    ) {
      return (
        "La petición fue cancelada."
      );
    }

    if (
      axiosError.code ===
      "ECONNABORTED"
    ) {
      return (
        "La operación tardó demasiado tiempo. " +
        "El backend puede seguir procesándola."
      );
    }

    const detail =
      axiosError.response
        ?.data?.detail;

    if (
      typeof detail ===
      "string"
    ) {
      return detail;
    }

    if (
      Array.isArray(detail)
    ) {
      return detail
        .map((entry) => {
          if (
            typeof entry ===
              "object" &&
            entry !== null &&
            "msg" in entry
          ) {
            return String(
              (
                entry as {
                  msg: unknown;
                }
              ).msg,
            );
          }

          return String(entry);
        })
        .join(" ");
    }

    const responseMessage =
      axiosError.response
        ?.data?.message;

    if (
      typeof responseMessage ===
      "string"
    ) {
      return responseMessage;
    }

    if (
      axiosError.message
    ) {
      return axiosError.message;
    }
  }

  if (
    error instanceof Error &&
    error.message
  ) {
    return error.message;
  }

  return fallbackMessage;
}

export async function previewBiwengerLineup(
  request:
    BiwengerLineupRequest,
  signal?: AbortSignal,
): Promise<
  BiwengerLineupPreviewResponse
> {
  const response =
    await apiClient.post<
      BiwengerLineupPreviewResponse
    >(
      "/biwenger-lineups/preview",
      request,
      createRequestConfig(signal),
    );

  return response.data;
}

export async function getCurrentBiwengerLineup(
  signal?: AbortSignal,
): Promise<
  BiwengerCurrentLineupResponse
> {
  const response =
    await apiClient.get<
      BiwengerCurrentLineupResponse
    >(
      "/biwenger-lineups/current",
      {
        ...createRequestConfig(
          signal,
        ),

        params: {
          _ts: Date.now(),
        },

        headers: {
          "Cache-Control":
            "no-cache, no-store, max-age=0",

          Pragma:
            "no-cache",
        },
      },
    );

  return response.data;
}

export async function saveBiwengerLineup(
  request:
    BiwengerLineupRequest,
  signal?: AbortSignal,
): Promise<
  BiwengerLineupSaveResponse
> {
  const response =
    await apiClient.post<
      BiwengerLineupSaveResponse
    >(
      "/biwenger-lineups/save",
      request,
      createRequestConfig(signal),
    );

  return response.data;
}