import {
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import {
  AlertCircle,
  ArrowRightLeft,
  CheckCircle2,
  List,
  LogOut,
  MapPin,
  RefreshCw,
  Shield,
  Sparkles,
  Star,
  Target,
  RotateCcw,
  Trophy,
  Undo2,
  UploadCloud,
  Users,
  Wallet,
} from "lucide-react";

import {
  getCurrentBiwengerLineup,
  previewBiwengerLineup,
  saveBiwengerLineup,
  type BiwengerCurrentLineupResponse,
  type BiwengerLineupRequest,
  type CurrentUser,
} from "./api/client";

import { AICoachChat } from "./components/AICoachChat";
import { FootballPitchLineup } from "./components/FootballPitchLineup";
import { IntegrationsPanel } from "./components/IntegrationsPanel";
import { PlayerDetailsModal } from "./components/PlayerDetailsModal";
import { PlayerIdentity } from "./components/PlayerIdentity";
import { ProactiveCoachBrief } from "./components/ProactiveCoachBrief";
import { TransferRecommendations } from "./components/TransferRecommendations";
import { useCoachPlan } from "./hooks/useCoachPlan";
import { useSync } from "./hooks/useSync";
import { useTransferOptimizations } from "./hooks/useTransferOptimizations";
import type {
  CaptainCandidate,
  GoalscorerCandidate,
  LineupPlayer,
} from "./types/coach";

const LEAGUE_MEMBER_STORAGE_KEY =
  "biwenger-ai-coach:league-member-id";

function getLeagueMemberStorageKey(
  userId: number,
): string {
  return `${LEAGUE_MEMBER_STORAGE_KEY}:${userId}`;
}

function getInitialLeagueMemberId(
  currentUser: CurrentUser,
): number {
  const storedValue =
    window.localStorage.getItem(
      getLeagueMemberStorageKey(
        currentUser.id,
      ),
    );
  const storedId = Number(storedValue);

  return Number.isInteger(storedId) &&
    storedId > 0
    ? storedId
    : currentUser
        .league_memberships[0]
        ?.id ?? 0;
}

const POSITION_LABELS: Record<string, string> = {
  goalkeeper: "Portero",
  defender: "Defensa",
  midfielder: "Centrocampista",
  forward: "Delantero",
};

type FeaturedPlayer =
  | CaptainCandidate
  | GoalscorerCandidate;

type WarningSeverity =
  | "critical"
  | "warning"
  | "info";

interface WarningDisplayData {
  severity: WarningSeverity;
  title: string;
  message: string;
}

interface WarningStyles {
  container: string;
  badge: string;
  icon: string;
  label: string;
}

interface LineupSnapshot {
  startingLineup: LineupPlayer[];
  bench: LineupPlayer[];
}


type BiwengerSaveStatus =
  | "idle"
  | "validating"
  | "saving"
  | "success"
  | "error";

function formatCurrency(
  value: number,
): string {
  return new Intl.NumberFormat(
    "es-ES",
    {
      style: "currency",
      currency: "EUR",
      maximumFractionDigits: 0,
    },
  ).format(value);
}

function normalizePercentage(
  value: number,
): number {
  if (!Number.isFinite(value)) {
    return 0;
  }

  const normalizedValue =
    value <= 1
      ? value * 100
      : value;

  return Math.max(
    0,
    Math.min(
      100,
      Math.round(normalizedValue),
    ),
  );
}

function formatPercentage(
  value: number,
): string {
  return `${normalizePercentage(
    value,
  )} %`;
}

function getPositionLabel(
  position: string,
): string {
  return (
    POSITION_LABELS[position] ??
    position
  );
}

function getFixtureLabel(
  player: FeaturedPlayer,
): string {
  if (!player.opponent_name) {
    return "Próximo rival no disponible";
  }

  if (player.is_home === true) {
    return `Local contra ${player.opponent_name}`;
  }

  if (player.is_home === false) {
    return `Visitante contra ${player.opponent_name}`;
  }

  return `Contra ${player.opponent_name}`;
}

function getInitials(
  name: string,
): string {
  return name
    .split(" ")
    .filter(Boolean)
    .slice(0, 2)
    .map(
      (part) =>
        part[0]?.toUpperCase(),
    )
    .join("");
}

function normalizePlayerName(
  value: string,
): string {
  return value
    .normalize("NFD")
    .replace(
      /[\u0300-\u036f]/g,
      "",
    )
    .trim()
    .toLowerCase();
}

function getWarningDisplayData(
  warning: string,
): WarningDisplayData {
  const normalizedWarning =
    warning
      .trim()
      .toLowerCase();

  if (
    normalizedWarning.includes(
      "sin equipo asignado",
    )
  ) {
    const playerName =
      warning
        .split(
          " aparece sin equipo",
        )[0]
        ?.trim() ||
      "Jugador";

    return {
      severity: "critical",
      title:
        `${playerName} no tiene equipo`,
      message:
        "Los datos de calendario, rival y probabilidad de jugar pueden no ser fiables. Conviene sincronizar los datos o sustituirlo.",
    };
  }

  if (
    normalizedWarning.includes(
      "formación viable",
    ) ||
    normalizedWarning.includes(
      "alineación incompleta",
    ) ||
    normalizedWarning.includes(
      "solo hay",
    ) &&
      normalizedWarning.includes(
        "jugador",
      ) ||
    normalizedWarning.includes(
      "saldo negativo",
    )
  ) {
    return {
      severity: "critical",
      title: "Acción necesaria",
      message: warning,
    };
  }

  if (
    normalizedWarning.includes(
      "lesionado",
    ) ||
    normalizedWarning.includes(
      "sancionado",
    ) ||
    normalizedWarning.includes(
      "en duda",
    ) ||
    normalizedWarning.includes(
      "rotación",
    ) ||
    normalizedWarning.includes(
      "capitán",
    ) ||
    normalizedWarning.includes(
      "titularidad",
    )
  ) {
    return {
      severity: "warning",
      title: "Revisa la alineación",
      message: warning,
    };
  }

  return {
    severity: "info",
    title: "Información",
    message: warning,
  };
}

function getWarningStyles(
  severity: WarningSeverity,
): WarningStyles {
  if (severity === "critical") {
    return {
      container:
        "border-red-400/25 bg-red-500/10",
      badge:
        "border-red-400/25 bg-red-400/10 text-red-200",
      icon: "!",
      label: "Crítico",
    };
  }

  if (severity === "warning") {
    return {
      container:
        "border-amber-400/25 bg-amber-400/10",
      badge:
        "border-amber-400/25 bg-amber-400/10 text-amber-200",
      icon: "!",
      label: "Atención",
    };
  }

  return {
    container:
      "border-sky-400/25 bg-sky-400/10",
    badge:
      "border-sky-400/25 bg-sky-400/10 text-sky-200",
    icon: "i",
    label: "Información",
  };
}

function hasMissingTeam(
  player: LineupPlayer,
): boolean {
  const normalizedTeamName =
    player.team_name
      ?.trim()
      .toLowerCase() ?? "";

  return [
    "",
    "-",
    "none",
    "null",
    "unknown",
    "desconocido",
    "sin equipo",
    "sin club",
    "libre",
    "agente libre",
    "free agent",
    "no disponible",
    "equipo no disponible",
    "club no disponible",
  ].includes(
    normalizedTeamName,
  );
}


function buildBiwengerReserveSlots(
  currentLineup: BiwengerCurrentLineupResponse,
  startingLineup: LineupPlayer[],
  bench: LineupPlayer[],
): Array<number | null> {
  const currentSlots = [
    ...currentLineup.reserve_player_ids,
  ];

  if (currentSlots.length === 0) {
    return bench
      .slice(0, 4)
      .map(
        (player) =>
          player.player_id,
      );
  }

  const localBenchIds = new Set(
    bench.map(
      (player) =>
        player.player_id,
    ),
  );

  const currentReserveIds = new Set(
    currentSlots.filter(
      (
        playerId,
      ): playerId is number =>
        playerId !== null,
    ),
  );

  const newBenchPlayers =
    bench.filter(
      (player) =>
        !currentReserveIds.has(
          player.player_id,
        ),
    );

  const usedNewPlayerIds =
    new Set<number>();

  const slots = currentSlots.map(
    (currentPlayerId) => {
      if (
        currentPlayerId === null ||
        localBenchIds.has(
          currentPlayerId,
        )
      ) {
        return currentPlayerId;
      }

      const promotedPlayer =
        startingLineup.find(
          (player) =>
            player.player_id ===
            currentPlayerId,
        );

      const replacement =
        newBenchPlayers.find(
          (player) =>
            !usedNewPlayerIds.has(
              player.player_id,
            ) &&
            (
              !promotedPlayer ||
              player.position ===
                promotedPlayer.position
            ),
        ) ??
        newBenchPlayers.find(
          (player) =>
            !usedNewPlayerIds.has(
              player.player_id,
            ),
        );

      if (!replacement) {
        return null;
      }

      usedNewPlayerIds.add(
        replacement.player_id,
      );

      return replacement.player_id;
    },
  );

  for (const player of newBenchPlayers) {
    if (
      usedNewPlayerIds.has(
        player.player_id,
      )
    ) {
      continue;
    }

    const emptySlotIndex =
      slots.findIndex(
        (playerId) =>
          playerId === null,
      );

    if (emptySlotIndex >= 0) {
      slots[emptySlotIndex] =
        player.player_id;
    } else if (slots.length < 4) {
      slots.push(
        player.player_id,
      );
    }

    usedNewPlayerIds.add(
      player.player_id,
    );
  }

  return slots.slice(0, 4);
}

function getRequestErrorMessage(
  error: unknown,
): string {
  if (
    typeof error === "object" &&
    error !== null &&
    "response" in error
  ) {
    const response = (
      error as {
        response?: {
          data?: {
            detail?: unknown;
          };
        };
      }
    ).response;

    const detail =
      response?.data?.detail;

    if (typeof detail === "string") {
      return detail;
    }

    if (Array.isArray(detail)) {
      return detail
        .map((entry) => {
          if (
            typeof entry === "object" &&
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
  }

  if (
    error instanceof Error &&
    error.message
  ) {
    return error.message;
  }

  return (
    "No se pudo guardar la alineación en Biwenger."
  );
}

function FeaturedPlayerImage({
  player,
  accent,
}: {
  player: FeaturedPlayer;
  accent: "amber" | "red";
}) {
  const accentClasses =
    accent === "amber"
      ? "border-amber-300/30 bg-amber-300/10 text-amber-100"
      : "border-red-300/30 bg-red-300/10 text-red-100";

  if (player.photo_url) {
    return (
      <div
        className={`
          h-24 w-24
          shrink-0
          overflow-hidden
          rounded-2xl
          border
          ${accentClasses}
        `}
      >
        <img
          src={player.photo_url}
          alt={player.player_name}
          className="
            h-full w-full
            object-cover
            object-top
          "
        />
      </div>
    );
  }

  return (
    <div
      className={`
        flex h-24 w-24
        shrink-0
        items-center
        justify-center
        rounded-2xl
        border
        text-2xl
        font-black
        ${accentClasses}
      `}
    >
      {getInitials(
        player.player_name,
      )}
    </div>
  );
}

function FeaturedPlayerCard({
  title,
  player,
  icon,
  accent,
  onSelect,
}: {
  title: string;
  player: FeaturedPlayer | null;
  icon: ReactNode;
  accent: "amber" | "red";
  onSelect: (
    playerId: number,
  ) => void;
}) {
  const accentClasses =
    accent === "amber"
      ? {
          icon: "text-amber-300",
          border:
            "hover:border-amber-300/40",
          background:
            "hover:bg-amber-300/5",
          badge:
            "border-amber-300/20 bg-amber-300/10 text-amber-100",
          reason:
            "border-amber-300/15 bg-amber-300/5 text-amber-50",
        }
      : {
          icon: "text-red-300",
          border:
            "hover:border-red-300/40",
          background:
            "hover:bg-red-300/5",
          badge:
            "border-red-300/20 bg-red-300/10 text-red-100",
          reason:
            "border-red-300/15 bg-red-300/5 text-red-50",
        };

  return (
    <article
      className="
        rounded-3xl
        border border-white/10
        bg-slate-950/60
        p-6
      "
    >
      <div
        className="
          mb-5
          flex items-center
          gap-3
        "
      >
        <div
          className={
            accentClasses.icon
          }
        >
          {icon}
        </div>

        <h2
          className="
            text-xl
            font-bold
            text-white
          "
        >
          {title}
        </h2>
      </div>

      {player ? (
        <button
          type="button"
          onClick={() => {
            onSelect(
              player.player_id,
            );
          }}
          title={`Ver análisis de ${player.player_name}`}
          className={`
            w-full
            rounded-2xl
            border border-white/10
            bg-white/5
            p-4
            text-left
            transition
            hover:-translate-y-0.5
            focus:outline-none
            focus:ring-2
            focus:ring-emerald-300
            ${accentClasses.border}
            ${accentClasses.background}
          `}
        >
          <div
            className="
              flex flex-col
              gap-4
              sm:flex-row
            "
          >
            <FeaturedPlayerImage
              player={player}
              accent={accent}
            />

            <div
              className="
                min-w-0
                flex-1
              "
            >
              <div
                className="
                  flex flex-col
                  gap-3
                  sm:flex-row
                  sm:items-start
                  sm:justify-between
                "
              >
                <div
                  className="
                    min-w-0
                  "
                >
                  <h3
                    className="
                      truncate
                      text-2xl
                      font-black
                      text-white
                    "
                  >
                    {
                      player.player_name
                    }
                  </h3>

                  <div
                    className="
                      mt-2
                      flex
                      flex-wrap
                      items-center
                      gap-2
                      text-sm
                      text-slate-400
                    "
                  >
                    {player
                      .team_logo_url ? (
                      <img
                        src={
                          player
                            .team_logo_url
                        }
                        alt=""
                        className="
                          h-5 w-5
                          object-contain
                        "
                      />
                    ) : null}

                    <span>
                      {player
                        .team_name ??
                        "Equipo no disponible"}
                    </span>

                    <span>·</span>

                    <span>
                      {getPositionLabel(
                        player.position,
                      )}
                    </span>
                  </div>
                </div>

                <span
                  className={`
                    w-fit
                    shrink-0
                    rounded-full
                    border
                    px-3 py-1
                    text-xs
                    font-bold
                    ${accentClasses.badge}
                  `}
                >
                  {formatPercentage(
                    player
                      .starting_probability,
                  )}{" "}
                  titular
                </span>
              </div>

              <div
                className="
                  mt-4
                  grid gap-3
                  sm:grid-cols-2
                "
              >
                <div
                  className="
                    rounded-xl
                    border
                    border-white/10
                    bg-slate-950/50
                    p-3
                  "
                >
                  <p
                    className="
                      text-xs
                      text-slate-400
                    "
                  >
                    Puntos previstos
                  </p>

                  <p
                    className="
                      mt-1
                      text-xl
                      font-black
                      text-white
                    "
                  >
                    {
                      player
                        .next_fixture_points
                    }
                  </p>
                </div>

                <div
                  className="
                    rounded-xl
                    border
                    border-white/10
                    bg-slate-950/50
                    p-3
                  "
                >
                  <p
                    className="
                      text-xs
                      text-slate-400
                    "
                  >
                    Confianza
                  </p>

                  <p
                    className="
                      mt-1
                      text-xl
                      font-black
                      text-white
                    "
                  >
                    {formatPercentage(
                      player
                        .prediction_confidence,
                    )}
                  </p>
                </div>
              </div>

              <div
                className="
                  mt-3
                  flex
                  items-center
                  gap-2
                  text-sm
                  text-slate-300
                "
              >
                <MapPin
                  size={16}
                  className="
                    shrink-0
                    text-slate-500
                  "
                />

                <span>
                  {getFixtureLabel(
                    player,
                  )}
                </span>
              </div>

              {player.reasons
                .length > 0 ? (
                <div
                  className={`
                    mt-4
                    rounded-xl
                    border
                    px-3 py-3
                    text-sm
                    leading-6
                    ${accentClasses.reason}
                  `}
                >
                  {player.reasons[0]}
                </div>
              ) : null}
            </div>
          </div>
        </button>
      ) : (
        <p
          className="
            text-slate-400
          "
        >
          Sin recomendación disponible.
        </p>
      )}
    </article>
  );
}

function PlayerRow({
  player,
  onSelect,
}: {
  player: LineupPlayer;
  onSelect: (
    playerId: number,
  ) => void;
}) {
  return (
    <button
      type="button"
      onClick={() => {
        onSelect(
          player.player_id,
        );
      }}
      title={`Ver análisis de ${player.player_name}`}
      className="
        flex w-full
        items-start
        justify-between
        gap-4
        rounded-2xl
        border border-white/10
        bg-white/5
        px-4 py-4
        text-left
        transition
        hover:-translate-y-0.5
        hover:border-emerald-400/30
        hover:bg-emerald-400/5
        focus:outline-none
        focus:ring-2
        focus:ring-emerald-300
      "
    >
      <div
        className="
          min-w-0
          flex-1
        "
      >
        <PlayerIdentity
          player={player}
        />
      </div>
    </button>
  );
}

function BenchPlayerRow({
  player,
  onSelect,
}: {
  player: LineupPlayer;
  onSelect: (
    playerId: number,
  ) => void;
}) {
  return (
    <button
      type="button"
      onClick={() => {
        onSelect(
          player.player_id,
        );
      }}
      title={`Ver análisis de ${player.player_name}`}
      className="
        flex w-full
        items-start
        justify-between
        gap-4
        rounded-2xl
        border border-white/10
        bg-white/5
        px-4 py-4
        text-left
        transition
        hover:-translate-y-0.5
        hover:border-sky-400/30
        hover:bg-sky-400/5
        focus:outline-none
        focus:ring-2
        focus:ring-sky-300
      "
    >
      <div
        className="
          min-w-0
          flex-1
        "
      >
        <PlayerIdentity
          player={player}
        />
      </div>
    </button>
  );
}

interface AppProps {
  currentUser: CurrentUser;
  onLogout: () => void;
}

function App({
  currentUser,
  onLogout,
}: AppProps) {
  const [
    leagueMemberId,
    setLeagueMemberId,
  ] = useState(() =>
    getInitialLeagueMemberId(
      currentUser,
    ),
  );

  const [
    balance,
    setBalance,
  ] = useState<
    number | null
  >(
    null,
  );

  const [
    selectedPlayerId,
    setSelectedPlayerId,
  ] = useState<
    number | null
  >(
    null,
  );

  const [
    lineupView,
    setLineupView,
  ] = useState<
    "pitch" | "list"
  >(
    "pitch",
  );

  const [
    localStartingLineup,
    setLocalStartingLineup,
  ] = useState<LineupPlayer[]>([]);

  const [
    localBench,
    setLocalBench,
  ] = useState<LineupPlayer[]>([]);

  const [
    lineupHistory,
    setLineupHistory,
  ] = useState<LineupSnapshot[]>([]);

  const [
    hasLocalChanges,
    setHasLocalChanges,
  ] = useState(false);

  const [
    biwengerSaveStatus,
    setBiwengerSaveStatus,
  ] = useState<BiwengerSaveStatus>(
    "idle",
  );

  const [
    biwengerSaveMessage,
    setBiwengerSaveMessage,
  ] = useState<string | null>(
    null,
  );

  const syncMutation =
    useSync();

  const coachPlanQuery =
    useCoachPlan(
      leagueMemberId,
    );

  const transferQuery =
    useTransferOptimizations(
      leagueMemberId,
    );

  const plan =
    coachPlanQuery.data?.plan;

  /*
   * The lineup is an editable local draft. When React Query supplies a new
   * server plan, all draft-related state must be reset as one operation.
   */
  /* eslint-disable react-hooks/set-state-in-effect */
  useEffect(() => {
    if (!plan) {
      setLocalStartingLineup([]);
      setLocalBench([]);
      setLineupHistory([]);
      setHasLocalChanges(false);
      setBiwengerSaveStatus("idle");
      setBiwengerSaveMessage(null);
      return;
    }

    setLocalStartingLineup(
      plan.starting_lineup,
    );
    setLocalBench(
      plan.bench,
    );
    setLineupHistory([]);
    setHasLocalChanges(false);
    setBiwengerSaveStatus("idle");
    setBiwengerSaveMessage(null);
  }, [plan]);
  /* eslint-enable react-hooks/set-state-in-effect */

  const displayedWarnings = useMemo(() => {
    const baseWarnings =
      plan?.warnings ?? [];

    const filteredWarnings =
      baseWarnings.filter(
        (warning) => {
          if (
            !warning
              .toLowerCase()
              .includes(
                "sin equipo asignado",
              )
          ) {
            return true;
          }

          const playerName =
            warning
              .split(
                " aparece sin equipo",
              )[0]
              ?.trim();

          if (!playerName) {
            return false;
          }

          return localStartingLineup.some(
            (player) =>
              normalizePlayerName(
                player.player_name,
              ) ===
                normalizePlayerName(
                  playerName,
                ) &&
              hasMissingTeam(player),
          );
        },
      );

    const generatedWarnings =
      localStartingLineup
        .filter(hasMissingTeam)
        .map(
          (player) =>
            `${player.player_name} aparece sin equipo asignado en el once titular. Sus datos de rival, calendario y probabilidad de jugar pueden no ser fiables.`,
        );

    return Array.from(
      new Set([
        ...filteredWarnings,
        ...generatedWarnings,
      ]),
    );
  }, [
    localStartingLineup,
    plan?.warnings,
  ]);

  function handleSwapPlayers(
    starterPlayerId: number,
    substitutePlayerId: number,
  ) {
    const starter =
      localStartingLineup.find(
        (player) =>
          player.player_id ===
          starterPlayerId,
      );

    const substitute =
      localBench.find(
        (player) =>
          player.player_id ===
          substitutePlayerId,
      );

    if (
      !starter ||
      !substitute ||
      starter.position !==
        substitute.position
    ) {
      return;
    }

    setLineupHistory(
      (currentHistory) => [
        ...currentHistory,
        {
          startingLineup:
            localStartingLineup,
          bench: localBench,
        },
      ],
    );

    setLocalStartingLineup(
      (currentLineup) =>
        currentLineup.map(
          (player) =>
            player.player_id ===
            starterPlayerId
              ? substitute
              : player,
        ),
    );

    setLocalBench(
      (currentBench) =>
        currentBench.map(
          (player) =>
            player.player_id ===
            substitutePlayerId
              ? starter
              : player,
        ),
    );

    setHasLocalChanges(true);
    setBiwengerSaveStatus("idle");
    setBiwengerSaveMessage(null);
  }

  function handleUndoLastSwap() {
    const previousSnapshot =
      lineupHistory[
        lineupHistory.length - 1
      ];

    if (!previousSnapshot) {
      return;
    }

    setLocalStartingLineup(
      previousSnapshot.startingLineup,
    );
    setLocalBench(
      previousSnapshot.bench,
    );
    setLineupHistory(
      (currentHistory) =>
        currentHistory.slice(0, -1),
    );
    setHasLocalChanges(
      lineupHistory.length > 1,
    );
    setBiwengerSaveStatus("idle");
    setBiwengerSaveMessage(null);
  }

  function handleResetLocalLineup() {
    if (!plan) {
      return;
    }

    setLocalStartingLineup(
      plan.starting_lineup,
    );
    setLocalBench(
      plan.bench,
    );
    setLineupHistory([]);
    setHasLocalChanges(false);
    setBiwengerSaveStatus("idle");
    setBiwengerSaveMessage(null);
  }

  async function handleSaveToBiwenger() {
    if (
      !plan ||
      !hasLocalChanges ||
      localStartingLineup.length !== 11
    ) {
      return;
    }

    setBiwengerSaveStatus(
      "validating",
    );
    setBiwengerSaveMessage(
      "Validando la alineación antes de enviarla...",
    );

    try {
      const currentLineup =
        await getCurrentBiwengerLineup(
          leagueMemberId,
        );

      const reservePlayerIds =
        buildBiwengerReserveSlots(
          currentLineup,
          localStartingLineup,
          localBench,
        );

      const starterPlayerIds =
        localStartingLineup.map(
          (player) =>
            player.player_id,
        );

      const recommendedCaptainId =
        plan.captain?.player_id ??
        null;

      const captainPlayerId =
        recommendedCaptainId !== null &&
        starterPlayerIds.includes(
          recommendedCaptainId,
        )
          ? recommendedCaptainId
          : starterPlayerIds[0] ??
            null;

      const recommendedStrikerId =
        plan.goalscorer?.player_id ??
        null;

      const strikerPlayerId =
        recommendedStrikerId !== null &&
        starterPlayerIds.includes(
          recommendedStrikerId,
        )
          ? recommendedStrikerId
          : localStartingLineup.find(
              (player) =>
                player.position ===
                "forward",
            )?.player_id ??
            null;

      const request: BiwengerLineupRequest = {
        league_member_id:
          leagueMemberId,
        formation:
          plan.formation as
            BiwengerLineupRequest["formation"],
        starter_player_ids:
          starterPlayerIds,
        reserve_player_ids:
          reservePlayerIds,
        captain_player_id:
          captainPlayerId,
        striker_player_id:
          strikerPlayerId,
      };

      await previewBiwengerLineup(
        request,
      );

      const confirmed =
        window.confirm(
          "La alineación ha sido validada. ¿Quieres guardarla ahora en Biwenger?",
        );

      if (!confirmed) {
        setBiwengerSaveStatus(
          "idle",
        );
        setBiwengerSaveMessage(
          "Guardado cancelado. Los cambios siguen pendientes.",
        );
        return;
      }

      setBiwengerSaveStatus(
        "saving",
      );
      setBiwengerSaveMessage(
        "Guardando y verificando la alineación en Biwenger...",
      );

      const result =
        await saveBiwengerLineup(
          request,
        );

      if (!result.verified) {
        throw new Error(
          result.message,
        );
      }

      setBiwengerSaveStatus(
        "success",
      );
      setBiwengerSaveMessage(
        result.message,
      );
      setHasLocalChanges(false);
      setLineupHistory([]);
    } catch (error) {
      setBiwengerSaveStatus(
        "error",
      );
      setBiwengerSaveMessage(
        getRequestErrorMessage(
          error,
        ),
      );
    }
  }

  async function handleSync() {
    try {
      const result =
        await syncMutation.mutateAsync();

      setLeagueMemberId(
        result.league_member_id,
      );
      window.localStorage.setItem(
        getLeagueMemberStorageKey(
          currentUser.id,
        ),
        String(
          result.league_member_id,
        ),
      );

      setBalance(
        result.balance,
      );
    } catch {
      // El error se muestra mediante
      // syncMutation.isError.
    }
  }

  function handleBiwengerDisconnected() {
    setLeagueMemberId(0);
    setBalance(null);
    window.localStorage.removeItem(
      getLeagueMemberStorageKey(
        currentUser.id,
      ),
    );
  }

  const isLoading =
    coachPlanQuery.isLoading ||
    syncMutation.isPending;

  const isSavingBiwenger =
    biwengerSaveStatus ===
      "validating" ||
    biwengerSaveStatus ===
      "saving";

  return (
    <main
      className="
        min-h-screen
        px-4 py-6
        sm:px-6
        lg:px-8
      "
    >
      <div
        className="
          mx-auto
          max-w-7xl
        "
      >
        <header
          className="
            mb-8
            flex flex-col
            gap-5
            rounded-3xl
            border border-white/10
            bg-slate-950/70
            p-6
            shadow-2xl
            backdrop-blur
            md:flex-row
            md:items-center
            md:justify-between
          "
        >
          <div>
            <div
              className="
                mb-2
                inline-flex
                items-center
                gap-2
                rounded-full
                border
                border-emerald-400/20
                bg-emerald-400/10
                px-3 py-1
                text-sm
                text-emerald-300
              "
            >
              <Sparkles
                size={16}
              />

              Entrenador inteligente
            </div>

            <h1
              className="
                text-3xl
                font-black
                tracking-tight
                text-white
                sm:text-4xl
              "
            >
              Biwenger AI Coach
            </h1>

            <p
              className="
                mt-2
                text-slate-400
              "
            >
              Sincroniza tu liga y recibe
              un plan diario con once,
              capitán, goleador y
              recomendaciones de fichajes.
            </p>
          </div>

          <div className="flex flex-col gap-2 sm:flex-row md:flex-col md:items-end lg:flex-row">
            <div className="mr-1 text-right text-xs text-slate-400">
              <div className="font-bold text-slate-200">
                {currentUser.username}
              </div>
              {currentUser.email}
            </div>
            <button
              type="button"
              onClick={handleSync}
              disabled={
                syncMutation.isPending
              }
              className="inline-flex items-center justify-center gap-2 rounded-2xl bg-emerald-400 px-5 py-3 font-bold text-slate-950 transition hover:bg-emerald-300 disabled:cursor-not-allowed disabled:opacity-60"
            >
              <RefreshCw
                size={18}
                className={
                  syncMutation.isPending
                    ? "animate-spin"
                    : ""
                }
              />

              {syncMutation.isPending
                ? "Actualizando..."
                : "Actualizar datos"}
            </button>
            <button
              type="button"
              onClick={onLogout}
              title="Cerrar sesión"
              className="inline-flex items-center justify-center gap-2 rounded-2xl border border-white/10 px-4 py-3 font-bold text-slate-300 transition hover:bg-white/5 hover:text-white"
            >
              <LogOut size={18} />
              Salir
            </button>
          </div>
        </header>

        <IntegrationsPanel
          onBiwengerConnected={
            handleSync
          }
          onBiwengerDisconnected={
            handleBiwengerDisconnected
          }
        />

        {leagueMemberId > 0 ? <div
          className="
            mb-8
          "
        >
          <ProactiveCoachBrief
            leagueMemberId={
              leagueMemberId
            }
            onSelectPlayer={
              setSelectedPlayerId
            }
          />
        </div> : null}

        {syncMutation.isError ? (
          <div
            className="
              mb-6
              rounded-2xl
              border
              border-red-400/30
              bg-red-500/10
              p-4
              text-red-200
            "
          >
            No se pudo sincronizar
            Biwenger. Comprueba que el
            backend está iniciado y que
            las credenciales son
            correctas.
          </div>
        ) : null}

        {coachPlanQuery.isError ? (
          <div
            className="
              mb-6
              rounded-2xl
              border
              border-amber-400/30
              bg-amber-500/10
              p-4
              text-amber-100
            "
          >
            No se pudo cargar el plan
            diario.
          </div>
        ) : null}

        {isLoading ? (
          <div
            className="
              mb-6
              rounded-2xl
              border
              border-white/10
              bg-white/5
              p-4
              text-slate-300
            "
          >
            Cargando información...
          </div>
        ) : null}

        <section
          className="
            mb-8
            grid gap-4
            sm:grid-cols-2
            xl:grid-cols-4
          "
        >
          <article
            className="
              rounded-3xl
              border
              border-white/10
              bg-white/5
              p-5
            "
          >
            <Wallet
              className="
                mb-4
                text-emerald-300
              "
            />

            <p
              className="
                text-sm
                text-slate-400
              "
            >
              Saldo disponible
            </p>

            <p
              className="
                mt-1
                text-2xl
                font-black
                text-white
              "
            >
              {balance !== null
                ? formatCurrency(
                    balance,
                  )
                : "Pendiente de sincronizar"}
            </p>
          </article>

          <article
            className="
              rounded-3xl
              border
              border-white/10
              bg-white/5
              p-5
            "
          >
            <Shield
              className="
                mb-4
                text-sky-300
              "
            />

            <p
              className="
                text-sm
                text-slate-400
              "
            >
              Formación
            </p>

            <p
              className="
                mt-1
                text-2xl
                font-black
                text-white
              "
            >
              {plan?.formation ??
                "—"}
            </p>
          </article>

          <article
            className="
              rounded-3xl
              border
              border-white/10
              bg-white/5
              p-5
            "
          >
            <Trophy
              className="
                mb-4
                text-amber-300
              "
            />

            <p
              className="
                text-sm
                text-slate-400
              "
            >
              Puntos esperados
            </p>

            <p
              className="
                mt-1
                text-2xl
                font-black
                text-white
              "
            >
              {plan
                ?.expected_points ??
                "—"}
            </p>
          </article>

          <article
            className="
              rounded-3xl
              border
              border-white/10
              bg-white/5
              p-5
            "
          >
            <Star
              className="
                mb-4
                text-violet-300
              "
            />

            <p
              className="
                text-sm
                text-slate-400
              "
            >
              Confianza
            </p>

            <p
              className="
                mt-1
                text-2xl
                font-black
                text-white
              "
            >
              {plan
                ? formatPercentage(
                    plan.confidence,
                  )
                : "—"}
            </p>
          </article>
        </section>

        <section
          className="
            mb-8
            grid gap-6
            xl:grid-cols-2
          "
        >
          <FeaturedPlayerCard
            title="Capitán recomendado"
            player={
              plan?.captain ??
              null
            }
            icon={
              <Star
                size={24}
              />
            }
            accent="amber"
            onSelect={
              setSelectedPlayerId
            }
          />

          <FeaturedPlayerCard
            title="Goleador recomendado"
            player={
              plan?.goalscorer ??
              null
            }
            icon={
              <Target
                size={24}
              />
            }
            accent="red"
            onSelect={
              setSelectedPlayerId
            }
          />
        </section>

        <section
          className="
            grid gap-6
            lg:grid-cols-[2fr_1fr]
          "
        >
          <article
            className="
              rounded-3xl
              border
              border-white/10
              bg-slate-950/60
              p-6
            "
          >
            <div
              className="
                mb-5
                flex flex-col
                gap-4
                sm:flex-row
                sm:items-center
                sm:justify-between
              "
            >
              <div>
                <h2
                  className="
                    text-xl
                    font-bold
                    text-white
                  "
                >
                  Once recomendado
                </h2>

                <p
                  className="
                    text-sm
                    text-slate-400
                  "
                >
                  {localStartingLineup.length === 11
                    ? "Alineación completa"
                    : "Alineación incompleta"}
                </p>
              </div>

              <div
                className="
                  flex
                  flex-wrap
                  items-center
                  gap-2
                "
              >
                {hasLocalChanges ? (
                  <>
                    <span
                      className="
                        inline-flex
                        items-center
                        gap-1.5
                        rounded-full
                        border
                        border-amber-300/25
                        bg-amber-300/10
                        px-3 py-1
                        text-xs
                        font-bold
                        text-amber-200
                      "
                    >
                      <ArrowRightLeft
                        size={14}
                      />

                      Alineación modificada
                    </span>


                    <button
                      type="button"
                      onClick={
                        handleSaveToBiwenger
                      }
                      disabled={
                        isSavingBiwenger ||
                        localStartingLineup.length !==
                          11
                      }
                      className="
                        inline-flex
                        items-center
                        gap-1.5
                        rounded-full
                        bg-emerald-400
                        px-3 py-1.5
                        text-xs
                        font-black
                        text-slate-950
                        transition
                        hover:bg-emerald-300
                        disabled:cursor-not-allowed
                        disabled:opacity-50
                      "
                    >
                      <UploadCloud
                        size={14}
                        className={
                          isSavingBiwenger
                            ? "animate-pulse"
                            : ""
                        }
                      />

                      {biwengerSaveStatus ===
                      "validating"
                        ? "Validando..."
                        : biwengerSaveStatus ===
                            "saving"
                          ? "Guardando..."
                          : "Guardar en Biwenger"}
                    </button>

                    <button
                      type="button"
                      onClick={
                        handleUndoLastSwap
                      }
                      disabled={
                        lineupHistory.length === 0
                      }
                      className="
                        inline-flex
                        items-center
                        gap-1.5
                        rounded-full
                        border
                        border-white/10
                        bg-white/5
                        px-3 py-1.5
                        text-xs
                        font-bold
                        text-slate-200
                        transition
                        hover:bg-white/10
                        disabled:cursor-not-allowed
                        disabled:opacity-40
                      "
                    >
                      <Undo2
                        size={14}
                      />

                      Deshacer
                    </button>

                    <button
                      type="button"
                      onClick={
                        handleResetLocalLineup
                      }
                      className="
                        inline-flex
                        items-center
                        gap-1.5
                        rounded-full
                        border
                        border-white/10
                        bg-white/5
                        px-3 py-1.5
                        text-xs
                        font-bold
                        text-slate-200
                        transition
                        hover:bg-white/10
                      "
                    >
                      <RotateCcw
                        size={14}
                      />

                      Restablecer
                    </button>
                  </>
                ) : null}

                <span
                  className="
                    rounded-full
                    bg-emerald-400/10
                    px-3 py-1
                    text-sm
                    text-emerald-300
                  "
                >
                  {plan?.formation ??
                    "—"}
                </span>

                <div
                  className="
                    inline-flex
                    rounded-full
                    border
                    border-white/10
                    bg-white/5
                    p-1
                  "
                >
                  <button
                    type="button"
                    onClick={() => {
                      setLineupView(
                        "pitch",
                      );
                    }}
                    className={`
                      inline-flex
                      items-center
                      gap-2
                      rounded-full
                      px-3 py-1.5
                      text-sm
                      font-bold
                      transition
                      ${
                        lineupView ===
                        "pitch"
                          ? `
                            bg-emerald-400
                            text-slate-950
                          `
                          : `
                            text-slate-300
                            hover:bg-white/10
                          `
                      }
                    `}
                  >
                    <Shield
                      size={15}
                    />

                    Campo
                  </button>

                  <button
                    type="button"
                    onClick={() => {
                      setLineupView(
                        "list",
                      );
                    }}
                    className={`
                      inline-flex
                      items-center
                      gap-2
                      rounded-full
                      px-3 py-1.5
                      text-sm
                      font-bold
                      transition
                      ${
                        lineupView ===
                        "list"
                          ? `
                            bg-emerald-400
                            text-slate-950
                          `
                          : `
                            text-slate-300
                            hover:bg-white/10
                          `
                      }
                    `}
                  >
                    <List
                      size={15}
                    />

                    Lista
                  </button>
                </div>
              </div>
            </div>

            {lineupView ===
            "pitch" ? (
              <FootballPitchLineup
                players={
                  localStartingLineup
                }
                substitutes={
                  localBench
                }
                formation={
                  plan?.formation ??
                  null
                }
                onSelectPlayer={
                  setSelectedPlayerId
                }
                onSwapPlayers={
                  handleSwapPlayers
                }
              />
            ) : (
              <div
                className="
                  grid gap-3
                  md:grid-cols-2
                "
              >
                {localStartingLineup.map(
                    (player) => (
                      <PlayerRow
                        key={
                          player
                            .squad_player_id
                        }
                        player={
                          player
                        }
                        onSelect={
                          setSelectedPlayerId
                        }
                      />
                    ),
                  )}
              </div>
            )}

            <div
              className="
                mt-5
                rounded-2xl
                border
                border-white/10
                bg-white/5
                px-4 py-3
                text-xs
                leading-6
                text-slate-400
              "
            >
              El porcentaje mostrado
              indica la probabilidad
              estimada de que cada
              jugador sea titular,
              calculada a partir de su
              rendimiento, estado físico,
              disponibilidad y contexto
              del próximo partido.
            </div>

            {hasLocalChanges ? (
              <div
                className="
                  mt-4
                  rounded-2xl
                  border
                  border-amber-300/20
                  bg-amber-300/10
                  px-4 py-3
                  text-sm
                  leading-6
                  text-amber-100
                "
              >
                Estos cambios solo están aplicados en la aplicación. Pulsa <strong>Guardar en Biwenger</strong> para enviarlos.
              </div>
            ) : null}

            {biwengerSaveMessage ? (
              <div
                className={`
                  mt-4
                  flex
                  items-start
                  gap-3
                  rounded-2xl
                  border
                  px-4 py-3
                  text-sm
                  leading-6
                  ${
                    biwengerSaveStatus ===
                    "success"
                      ? `
                        border-emerald-300/25
                        bg-emerald-300/10
                        text-emerald-100
                      `
                      : biwengerSaveStatus ===
                          "error"
                        ? `
                          border-red-300/25
                          bg-red-300/10
                          text-red-100
                        `
                        : `
                          border-sky-300/25
                          bg-sky-300/10
                          text-sky-100
                        `
                  }
                `}
              >
                {biwengerSaveStatus ===
                "success" ? (
                  <CheckCircle2
                    size={20}
                    className="
                      mt-0.5
                      shrink-0
                    "
                  />
                ) : biwengerSaveStatus ===
                    "error" ? (
                  <AlertCircle
                    size={20}
                    className="
                      mt-0.5
                      shrink-0
                    "
                  />
                ) : (
                  <UploadCloud
                    size={20}
                    className="
                      mt-0.5
                      shrink-0
                      animate-pulse
                    "
                  />
                )}

                <span>
                  {biwengerSaveMessage}
                </span>
              </div>
            ) : null}

            <section
              className="
                mt-6
                border-t
                border-white/10
                pt-6
              "
            >
              <div
                className="
                  mb-4
                  flex flex-col
                  gap-2
                  sm:flex-row
                  sm:items-center
                  sm:justify-between
                "
              >
                <div>
                  <div
                    className="
                      flex
                      items-center
                      gap-2
                    "
                  >
                    <Users
                      size={20}
                      className="
                        text-sky-300
                      "
                    />

                    <h3
                      className="
                        text-lg
                        font-bold
                        text-white
                      "
                    >
                      Banquillo recomendado
                    </h3>
                  </div>

                  <p
                    className="
                      mt-1
                      text-sm
                      text-slate-400
                    "
                  >
                    Alternativas ordenadas
                    por puntuación,
                    titularidad y
                    disponibilidad.
                  </p>
                </div>

                <span
                  className="
                    w-fit
                    rounded-full
                    border
                    border-sky-300/20
                    bg-sky-300/10
                    px-3 py-1
                    text-xs
                    font-bold
                    text-sky-200
                  "
                >
                  {localBench.length}{" "}
                  jugadores
                </span>
              </div>

              {localBench.length ? (
                <div
                  className="
                    grid gap-3
                    md:grid-cols-2
                  "
                >
                  {localBench.map(
                    (player) => (
                      <BenchPlayerRow
                        key={
                          player
                            .squad_player_id
                        }
                        player={
                          player
                        }
                        onSelect={
                          setSelectedPlayerId
                        }
                      />
                    ),
                  )}
                </div>
              ) : (
                <div
                  className="
                    rounded-2xl
                    border
                    border-white/10
                    bg-white/5
                    p-4
                    text-sm
                    text-slate-400
                  "
                >
                  No hay jugadores
                  disponibles para el
                  banquillo.
                </div>
              )}
            </section>
          </article>

          <article
            className="
              rounded-3xl
              border
              border-white/10
              bg-slate-950/60
              p-6
              xl:sticky
              xl:top-6
              xl:self-start
            "
          >
            <div
              className="
                mb-5
                flex
                items-center
                justify-between
                gap-3
              "
            >
              <div>
                <h2
                  className="
                    text-xl
                    font-bold
                    text-white
                  "
                >
                  Avisos
                </h2>

                <p
                  className="
                    mt-1
                    text-sm
                    text-slate-500
                  "
                >
                  Incidencias que pueden
                  afectar al once
                  recomendado.
                </p>
              </div>

              {displayedWarnings.length ? (
                <span
                  className="
                    inline-flex
                    min-w-8
                    items-center
                    justify-center
                    rounded-full
                    border
                    border-amber-400/25
                    bg-amber-400/10
                    px-2.5 py-1
                    text-xs
                    font-bold
                    text-amber-200
                  "
                >
                  {
                    displayedWarnings.length
                  }
                </span>
              ) : (
                <span
                  className="
                    inline-flex
                    items-center
                    rounded-full
                    border
                    border-emerald-400/25
                    bg-emerald-400/10
                    px-2.5 py-1
                    text-xs
                    font-bold
                    text-emerald-200
                  "
                >
                  Todo correcto
                </span>
              )}
            </div>

            {displayedWarnings.length ? (
                <div
                  className="
                    space-y-3
                  "
                >
                  {displayedWarnings.map(
                    (warning) => {
                      const warningData =
                        getWarningDisplayData(
                          warning,
                        );

                      const warningStyles =
                        getWarningStyles(
                          warningData.severity,
                        );

                      return (
                        <article
                          key={
                            warning
                          }
                          className={`
                            rounded-2xl
                            border
                            p-4
                            ${warningStyles.container}
                          `}
                        >
                          <div
                            className="
                              flex
                              items-start
                              gap-3
                            "
                          >
                            <div
                              className={`
                                flex
                                h-8 w-8
                                shrink-0
                                items-center
                                justify-center
                                rounded-full
                                border
                                text-sm
                                font-black
                                ${warningStyles.badge}
                              `}
                              aria-hidden="true"
                            >
                              {
                                warningStyles.icon
                              }
                            </div>

                            <div
                              className="
                                min-w-0
                                flex-1
                              "
                            >
                              <div
                                className="
                                  flex
                                  flex-wrap
                                  items-center
                                  justify-between
                                  gap-2
                                "
                              >
                                <h3
                                  className="
                                    font-bold
                                    text-white
                                  "
                                >
                                  {
                                    warningData.title
                                  }
                                </h3>

                                <span
                                  className={`
                                    rounded-full
                                    border
                                    px-2
                                    py-0.5
                                    text-[10px]
                                    font-bold
                                    uppercase
                                    tracking-wide
                                    ${warningStyles.badge}
                                  `}
                                >
                                  {
                                    warningStyles.label
                                  }
                                </span>
                              </div>

                              <p
                                className="
                                  mt-2
                                  text-sm
                                  leading-6
                                  text-slate-300
                                "
                              >
                                {
                                  warningData.message
                                }
                              </p>
                            </div>
                          </div>
                        </article>
                      );
                    },
                  )}
                </div>
              ) : (
                <div
                  className="
                    rounded-2xl
                    border
                    border-emerald-400/20
                    bg-emerald-400/10
                    p-4
                  "
                >
                  <div
                    className="
                      flex
                      items-start
                      gap-3
                    "
                  >
                    <div
                      className="
                        flex
                        h-8 w-8
                        shrink-0
                        items-center
                        justify-center
                        rounded-full
                        border
                        border-emerald-400/25
                        bg-emerald-400/10
                        text-sm
                        font-black
                        text-emerald-200
                      "
                      aria-hidden="true"
                    >
                      ✓
                    </div>

                    <div>
                      <p
                        className="
                          font-bold
                          text-emerald-100
                        "
                      >
                        No hay incidencias
                        importantes
                      </p>

                      <p
                        className="
                          mt-1
                          text-sm
                          leading-6
                          text-emerald-100/70
                        "
                      >
                        El once recomendado
                        no presenta problemas
                        que requieran
                        atención.
                      </p>
                    </div>
                  </div>
                </div>
              )}
          </article>
        </section>

        {transferQuery.isLoading ? (
          <div
            className="
              mt-8
              rounded-3xl
              border
              border-white/10
              bg-white/5
              p-5
              text-slate-300
            "
          >
            Analizando el mercado...
          </div>
        ) : null}

        {transferQuery.isError ? (
          <div
            className="
              mt-8
              rounded-3xl
              border
              border-red-400/30
              bg-red-500/10
              p-5
              text-red-200
            "
          >
            No se pudieron cargar las
            recomendaciones de fichajes.
          </div>
        ) : null}

        {transferQuery.data ? (
          <TransferRecommendations
            recommendations={
              transferQuery.data
                .recommendations
            }
            combinationsEvaluated={
              transferQuery.data
                .combinations_evaluated
            }
            viableCombinations={
              transferQuery.data
                .viable_combinations
            }
            onSelectPlayer={
              setSelectedPlayerId
            }
          />
        ) : null}
      </div>

      <PlayerDetailsModal
        playerId={
          selectedPlayerId
        }
        onClose={() => {
          setSelectedPlayerId(
            null,
          );
        }}
      />

      {leagueMemberId > 0 ? <AICoachChat
        leagueMemberId={
          leagueMemberId
        }
        onSelectPlayer={
          setSelectedPlayerId
        }
      /> : null}
    </main>
  );
}

export default App;
