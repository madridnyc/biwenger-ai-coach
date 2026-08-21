import { useMemo, useState } from "react";

import {
  AlertTriangle,
  ArrowRightLeft,
  CheckCircle2,
  X,
} from "lucide-react";

import type {
  LineupPlayer,
} from "../types/coach";
import {
  PlayerAvatar,
} from "./PlayerAvatar";
import {
  StartingProbability,
} from "./StartingProbability";
import {
  TeamCrest,
} from "./TeamCrest";

interface Props {
  players: LineupPlayer[];
  substitutes: LineupPlayer[];
  formation: string | null;
  onSelectPlayer: (
    playerId: number,
  ) => void;
  onSwapPlayers: (
    starterPlayerId: number,
    substitutePlayerId: number,
  ) => void;
}

interface TacticalCoordinate {
  x: number;
  y: number;
}

interface PositionedPlayer {
  player: LineupPlayer;
  coordinate: TacticalCoordinate;
}

type TacticalPosition =
  | "goalkeeper"
  | "defender"
  | "midfielder"
  | "forward";

const POSITION_ORDER: Record<
  string,
  number
> = {
  goalkeeper: 0,
  defender: 1,
  midfielder: 2,
  forward: 3,
};

const TACTICAL_COORDINATES: Record<
  string,
  {
    goalkeeper: TacticalCoordinate[];
    defender: TacticalCoordinate[];
    midfielder: TacticalCoordinate[];
    forward: TacticalCoordinate[];
  }
> = {
  "4-4-2": {
    goalkeeper: [
      {
        x: 50,
        y: 90,
      },
    ],

    defender: [
      {
        x: 14,
        y: 67,
      },
      {
        x: 38,
        y: 70,
      },
      {
        x: 62,
        y: 70,
      },
      {
        x: 86,
        y: 67,
      },
    ],

    midfielder: [
      {
        x: 14,
        y: 45,
      },
      {
        x: 38,
        y: 49,
      },
      {
        x: 62,
        y: 49,
      },
      {
        x: 86,
        y: 45,
      },
    ],

    forward: [
      {
        x: 34,
        y: 22,
      },
      {
        x: 66,
        y: 22,
      },
    ],
  },

  "4-3-3": {
    goalkeeper: [
      {
        x: 50,
        y: 90,
      },
    ],

    defender: [
      {
        x: 14,
        y: 68,
      },
      {
        x: 38,
        y: 71,
      },
      {
        x: 62,
        y: 71,
      },
      {
        x: 86,
        y: 68,
      },
    ],

    midfielder: [
      {
        x: 27,
        y: 47,
      },
      {
        x: 50,
        y: 52,
      },
      {
        x: 73,
        y: 47,
      },
    ],

    forward: [
      {
        x: 18,
        y: 23,
      },
      {
        x: 50,
        y: 18,
      },
      {
        x: 82,
        y: 23,
      },
    ],
  },

  "4-2-3-1": {
    goalkeeper: [
      {
        x: 50,
        y: 90,
      },
    ],

    defender: [
      {
        x: 14,
        y: 69,
      },
      {
        x: 38,
        y: 72,
      },
      {
        x: 62,
        y: 72,
      },
      {
        x: 86,
        y: 69,
      },
    ],

    midfielder: [
      {
        x: 36,
        y: 56,
      },
      {
        x: 64,
        y: 56,
      },
      {
        x: 17,
        y: 37,
      },
      {
        x: 50,
        y: 34,
      },
      {
        x: 83,
        y: 37,
      },
    ],

    forward: [
      {
        x: 50,
        y: 17,
      },
    ],
  },

  "4-1-4-1": {
    goalkeeper: [
      {
        x: 50,
        y: 90,
      },
    ],

    defender: [
      {
        x: 14,
        y: 69,
      },
      {
        x: 38,
        y: 72,
      },
      {
        x: 62,
        y: 72,
      },
      {
        x: 86,
        y: 69,
      },
    ],

    midfielder: [
      {
        x: 50,
        y: 57,
      },
      {
        x: 14,
        y: 41,
      },
      {
        x: 38,
        y: 45,
      },
      {
        x: 62,
        y: 45,
      },
      {
        x: 86,
        y: 41,
      },
    ],

    forward: [
      {
        x: 50,
        y: 18,
      },
    ],
  },

  "3-5-2": {
    goalkeeper: [
      {
        x: 50,
        y: 90,
      },
    ],

    defender: [
      {
        x: 25,
        y: 69,
      },
      {
        x: 50,
        y: 73,
      },
      {
        x: 75,
        y: 69,
      },
    ],

    midfielder: [
      {
        x: 10,
        y: 44,
      },
      {
        x: 30,
        y: 49,
      },
      {
        x: 50,
        y: 55,
      },
      {
        x: 70,
        y: 49,
      },
      {
        x: 90,
        y: 44,
      },
    ],

    forward: [
      {
        x: 34,
        y: 21,
      },
      {
        x: 66,
        y: 21,
      },
    ],
  },

  "3-4-3": {
    goalkeeper: [
      {
        x: 50,
        y: 90,
      },
    ],

    defender: [
      {
        x: 25,
        y: 69,
      },
      {
        x: 50,
        y: 73,
      },
      {
        x: 75,
        y: 69,
      },
    ],

    midfielder: [
      {
        x: 14,
        y: 46,
      },
      {
        x: 39,
        y: 51,
      },
      {
        x: 61,
        y: 51,
      },
      {
        x: 86,
        y: 46,
      },
    ],

    forward: [
      {
        x: 18,
        y: 23,
      },
      {
        x: 50,
        y: 18,
      },
      {
        x: 82,
        y: 23,
      },
    ],
  },

  "5-3-2": {
    goalkeeper: [
      {
        x: 50,
        y: 90,
      },
    ],

    defender: [
      {
        x: 9,
        y: 67,
      },
      {
        x: 29,
        y: 71,
      },
      {
        x: 50,
        y: 74,
      },
      {
        x: 71,
        y: 71,
      },
      {
        x: 91,
        y: 67,
      },
    ],

    midfielder: [
      {
        x: 27,
        y: 47,
      },
      {
        x: 50,
        y: 52,
      },
      {
        x: 73,
        y: 47,
      },
    ],

    forward: [
      {
        x: 34,
        y: 21,
      },
      {
        x: 66,
        y: 21,
      },
    ],
  },

  "5-4-1": {
    goalkeeper: [
      {
        x: 50,
        y: 90,
      },
    ],

    defender: [
      {
        x: 9,
        y: 67,
      },
      {
        x: 29,
        y: 71,
      },
      {
        x: 50,
        y: 74,
      },
      {
        x: 71,
        y: 71,
      },
      {
        x: 91,
        y: 67,
      },
    ],

    midfielder: [
      {
        x: 14,
        y: 43,
      },
      {
        x: 38,
        y: 47,
      },
      {
        x: 62,
        y: 47,
      },
      {
        x: 86,
        y: 43,
      },
    ],

    forward: [
      {
        x: 50,
        y: 18,
      },
    ],
  },
};

function normalizeFormation(
  formation: string | null,
): string {
  if (!formation) {
    return "";
  }

  return formation
    .trim()
    .replaceAll(" ", "")
    .replaceAll("–", "-")
    .replaceAll("—", "-");
}

function sortPlayers(
  players: LineupPlayer[],
): LineupPlayer[] {
  return [...players].sort(
    (
      firstPlayer,
      secondPlayer,
    ) => {
      if (
        firstPlayer.score !==
        secondPlayer.score
      ) {
        return (
          secondPlayer.score -
          firstPlayer.score
        );
      }

      if (
        firstPlayer.starting_probability !==
        secondPlayer.starting_probability
      ) {
        return (
          secondPlayer.starting_probability -
          firstPlayer.starting_probability
        );
      }

      if (
        firstPlayer.expected_minutes !==
        secondPlayer.expected_minutes
      ) {
        return (
          secondPlayer.expected_minutes -
          firstPlayer.expected_minutes
        );
      }

      return firstPlayer.player_name.localeCompare(
        secondPlayer.player_name,
        "es",
      );
    },
  );
}

function groupPlayersByPosition(
  players: LineupPlayer[],
) {
  const orderedPlayers = [
    ...players,
  ].sort(
    (
      firstPlayer,
      secondPlayer,
    ) => {
      const firstPosition =
        POSITION_ORDER[
          firstPlayer.position
        ] ?? 99;

      const secondPosition =
        POSITION_ORDER[
          secondPlayer.position
        ] ?? 99;

      if (
        firstPosition !==
        secondPosition
      ) {
        return (
          firstPosition -
          secondPosition
        );
      }

      return (
        secondPlayer.score -
        firstPlayer.score
      );
    },
  );

  return {
    goalkeeper: sortPlayers(
      orderedPlayers.filter(
        (player) =>
          player.position ===
          "goalkeeper",
      ),
    ),

    defender: sortPlayers(
      orderedPlayers.filter(
        (player) =>
          player.position ===
          "defender",
      ),
    ),

    midfielder: sortPlayers(
      orderedPlayers.filter(
        (player) =>
          player.position ===
          "midfielder",
      ),
    ),

    forward: sortPlayers(
      orderedPlayers.filter(
        (player) =>
          player.position ===
          "forward",
      ),
    ),
  };
}

function buildFallbackCoordinates(
  position: TacticalPosition,
  playerCount: number,
): TacticalCoordinate[] {
  if (playerCount <= 0) {
    return [];
  }

  const baseY: Record<
    TacticalPosition,
    number
  > = {
    goalkeeper: 90,
    defender: 69,
    midfielder: 47,
    forward: 21,
  };

  const lineWidth: Record<
    TacticalPosition,
    number
  > = {
    goalkeeper: 0,
    defender: 74,
    midfielder: 72,
    forward: 56,
  };

  if (playerCount === 1) {
    return [
      {
        x: 50,
        y: baseY[position],
      },
    ];
  }

  const width =
    lineWidth[position];

  const startX =
    50 - width / 2;

  const spacing =
    width /
    (playerCount - 1);

  return Array.from(
    {
      length: playerCount,
    },
    (
      _,
      index,
    ) => {
      const centerDistance =
        Math.abs(
          index -
            (playerCount - 1) / 2,
        );

      const verticalOffset =
        position === "defender" &&
        playerCount >= 3
          ? centerDistance * -2
          : 0;

      return {
        x:
          startX +
          spacing * index,

        y:
          baseY[position] +
          verticalOffset,
      };
    },
  );
}

function assignCoordinates(
  players: LineupPlayer[],
  formation: string | null,
): PositionedPlayer[] {
  const groups =
    groupPlayersByPosition(
      players,
    );

  const normalizedFormation =
    normalizeFormation(
      formation,
    );

  const tacticalPreset =
    TACTICAL_COORDINATES[
      normalizedFormation
    ];

  const positionNames: TacticalPosition[] = [
    "goalkeeper",
    "defender",
    "midfielder",
    "forward",
  ];

  const positionedPlayers: PositionedPlayer[] = [];

  for (const position of positionNames) {
    const positionPlayers =
      groups[position];

    const presetCoordinates =
      tacticalPreset?.[
        position
      ] ?? [];

    const coordinates =
      presetCoordinates.length ===
      positionPlayers.length
        ? presetCoordinates
        : buildFallbackCoordinates(
            position,
            positionPlayers.length,
          );

    positionPlayers.forEach(
      (
        player,
        index,
      ) => {
        const coordinate =
          coordinates[index];

        if (!coordinate) {
          return;
        }

        positionedPlayers.push({
          player,
          coordinate,
        });
      },
    );
  }

  return positionedPlayers;
}

function isDoubtful(
  player: LineupPlayer,
): boolean {
  const normalizedStatus =
    player.status
      ?.trim()
      .toLowerCase();

  return (
    player.availability_status ===
      "doubtful" ||
    normalizedStatus ===
      "doubt" ||
    normalizedStatus ===
      "doubtful" ||
    normalizedStatus ===
      "questionable" ||
    normalizedStatus ===
      "duda"
  );
}

function PitchPlayer({
  player,
  coordinate,
  onSelect,
  onRequestSwap,
  canBeReplaced,
}: {
  player: LineupPlayer;
  coordinate: TacticalCoordinate;
  onSelect: (
    playerId: number,
  ) => void;
  onRequestSwap: (
    player: LineupPlayer,
  ) => void;
  canBeReplaced: boolean;
}) {
  const doubtful =
    isDoubtful(player);

  return (
    <div
      className="
        group
        absolute
        z-20
        w-[88px]
        -translate-x-1/2
        -translate-y-1/2
        rounded-2xl
        text-center
        transition
        duration-200
        hover:z-40
        hover:-translate-y-[53%]
        focus-within:z-40
        sm:w-[96px]
        lg:w-[104px]
      "
      style={{
        left: `${coordinate.x}%`,
        top: `${coordinate.y}%`,
      }}
    >
      <button
        type="button"
        onClick={() => {
          onSelect(
            player.player_id,
          );
        }}
        title={`Ver análisis de ${player.player_name}`}
        className="
          w-full
          rounded-2xl
          border
          border-white/10
          bg-slate-950/90
          px-2.5
          pb-2.5
          pt-3
          text-center
          shadow-xl
          backdrop-blur
          transition
          group-hover:border-emerald-300/50
          group-hover:bg-slate-950
          focus:outline-none
          focus-visible:ring-2
          focus-visible:ring-emerald-200
        "
      >
        <div
          className="
            absolute
            -right-3
            -top-3
            z-30
          "
        >
          <StartingProbability
            probability={
              player.starting_probability
            }
            size="sm"
            variant="pill"
          />
        </div>

        <div
          className="
            relative
            mx-auto
            w-fit
          "
        >
          <div
            className="
              rounded-full
              border-[3px]
              border-emerald-300
              bg-slate-900
              p-0.5
              shadow-lg
            "
          >
            <PlayerAvatar
              name={
                player.player_name
              }
              photoUrl={
                player.photo_url
              }
              size="sm"
            />
          </div>

          <div
            className="
              absolute
              -bottom-1
              -left-3
              z-30
              flex
              h-7
              w-7
              items-center
              justify-center
              rounded-full
              border-2
              border-slate-950
              bg-white
              p-1
              shadow-lg
            "
          >
            <TeamCrest
              teamName={
                player.team_name
              }
              logoUrl={
                player.team_logo_url
              }
            />
          </div>
        </div>

        <p
          className="
            mt-2
            w-full
            truncate
            text-xs
            font-black
            text-white
            sm:text-sm
          "
        >
          {player.player_name}
        </p>

        <p
          className="
            mt-1
            w-full
            truncate
            text-[11px]
            font-medium
            text-slate-300
            sm:text-xs
          "
        >
          {player.team_name ??
            "Sin equipo"}
        </p>

        {doubtful ? (
          <span
            title={
              player.status_info ??
              "Jugador en duda"
            }
            className="
              mt-2
              inline-flex
              items-center
              gap-1
              rounded-full
              border
              border-amber-300/30
              bg-amber-400/15
              px-2
              py-0.5
              text-[10px]
              font-bold
              text-amber-200
            "
          >
            <AlertTriangle
              size={11}
            />

            Duda
          </span>
        ) : (
          <span
            className="
              mt-2
              inline-flex
              items-center
              gap-1
              rounded-full
              border
              border-emerald-300/20
              bg-emerald-400/10
              px-2
              py-0.5
              text-[10px]
              font-bold
              text-emerald-200
            "
          >
            <CheckCircle2
              size={11}
            />

            Disponible
          </span>
        )}
      </button>

      {canBeReplaced ? (
        <button
          type="button"
          onClick={(event) => {
            event.stopPropagation();
            onRequestSwap(player);
          }}
          title={`Sustituir a ${player.player_name}`}
          className="
            absolute
            -bottom-3
            left-1/2
            z-40
            inline-flex
            -translate-x-1/2
            items-center
            gap-1
            rounded-full
            border
            border-sky-300/30
            bg-slate-950/95
            px-2.5
            py-1
            text-[10px]
            font-bold
            text-sky-200
            opacity-0
            shadow-lg
            transition
            hover:bg-sky-400/15
            focus:opacity-100
            group-hover:opacity-100
          "
        >
          <ArrowRightLeft
            size={11}
          />

          Sustituir
        </button>
      ) : null}
    </div>
  );
}

function PitchMarkings() {
  return (
    <div
      aria-hidden="true"
      className="
        pointer-events-none
        absolute
        inset-0
        text-white
      "
    >
      <div
        className="
          absolute
          inset-4
          rounded-2xl
          border-2
          border-current
          opacity-40
        "
      />

      <div
        className="
          absolute
          left-4
          right-4
          top-1/2
          h-px
          -translate-y-1/2
          bg-current
          opacity-40
        "
      />

      <div
        className="
          absolute
          left-1/2
          top-1/2
          aspect-square
          w-[24%]
          -translate-x-1/2
          -translate-y-1/2
          rounded-full
          border-2
          border-current
          opacity-40
        "
      />

      <div
        className="
          absolute
          left-1/2
          top-1/2
          h-3
          w-3
          -translate-x-1/2
          -translate-y-1/2
          rounded-full
          bg-current
          opacity-50
        "
      />

      <div
        className="
          absolute
          left-1/2
          top-4
          h-[15%]
          w-[58%]
          -translate-x-1/2
          border-x-2
          border-b-2
          border-current
          opacity-40
        "
      />

      <div
        className="
          absolute
          bottom-4
          left-1/2
          h-[15%]
          w-[58%]
          -translate-x-1/2
          border-x-2
          border-t-2
          border-current
          opacity-40
        "
      />

      <div
        className="
          absolute
          left-1/2
          top-4
          h-[6%]
          w-[26%]
          -translate-x-1/2
          border-x-2
          border-b-2
          border-current
          opacity-40
        "
      />

      <div
        className="
          absolute
          bottom-4
          left-1/2
          h-[6%]
          w-[26%]
          -translate-x-1/2
          border-x-2
          border-t-2
          border-current
          opacity-40
        "
      />

      <div
        className="
          absolute
          left-1/2
          top-[13%]
          h-2.5
          w-2.5
          -translate-x-1/2
          rounded-full
          bg-current
          opacity-50
        "
      />

      <div
        className="
          absolute
          bottom-[13%]
          left-1/2
          h-2.5
          w-2.5
          -translate-x-1/2
          rounded-full
          bg-current
          opacity-50
        "
      />

      <div
        className="
          absolute
          -top-1
          left-1/2
          h-5
          w-[19%]
          -translate-x-1/2
          rounded-b-lg
          border-2
          border-current
          opacity-50
        "
      />

      <div
        className="
          absolute
          -bottom-1
          left-1/2
          h-5
          w-[19%]
          -translate-x-1/2
          rounded-t-lg
          border-2
          border-current
          opacity-50
        "
      />
    </div>
  );
}

export function FootballPitchLineup({
  players,
  substitutes,
  formation,
  onSelectPlayer,
  onSwapPlayers,
}: Props) {
  const [
    playerToReplace,
    setPlayerToReplace,
  ] = useState<LineupPlayer | null>(
    null,
  );

  const positionedPlayers =
    assignCoordinates(
      players,
      formation,
    );

  const compatibleSubstitutes = useMemo(
    () => {
      if (!playerToReplace) {
        return [];
      }

      return sortPlayers(
        substitutes.filter(
          (substitute) =>
            substitute.position ===
            playerToReplace.position,
        ),
      );
    }, [
      playerToReplace,
      substitutes,
    ],
  );

  function handleConfirmSwap(
    substitutePlayerId: number,
  ) {
    if (!playerToReplace) {
      return;
    }

    onSwapPlayers(
      playerToReplace.player_id,
      substitutePlayerId,
    );
    setPlayerToReplace(null);
  }

  if (!players.length) {
    return (
      <div
        className="
          mx-auto
          flex
          min-h-[520px]
          w-full
          max-w-[720px]
          items-center
          justify-center
          rounded-3xl
          border
          border-white/10
          bg-white/5
          text-slate-400
        "
      >
        No hay una alineación disponible.
      </div>
    );
  }

  return (
    <div
      className="
        mx-auto
        w-full
        max-w-[760px]
        overflow-x-auto
        rounded-3xl
        border
        border-emerald-200/40
        bg-slate-950/40
        p-4
      "
    >
      <div
        className="
          relative
          mx-auto
          aspect-[2/3]
          w-full
          min-w-[560px]
          overflow-hidden
          rounded-[24px]
          border-2
          border-emerald-300/45
          bg-emerald-900
          shadow-2xl
        "
        style={{
          backgroundImage: `
            repeating-linear-gradient(
              0deg,
              rgba(255, 255, 255, 0.035) 0px,
              rgba(255, 255, 255, 0.035) 78px,
              rgba(0, 0, 0, 0.04) 78px,
              rgba(0, 0, 0, 0.04) 156px
            ),
            repeating-linear-gradient(
              90deg,
              rgba(255, 255, 255, 0.015) 0px,
              rgba(255, 255, 255, 0.015) 78px,
              rgba(0, 0, 0, 0.02) 78px,
              rgba(0, 0, 0, 0.02) 156px
            ),
            radial-gradient(
              circle at center,
              rgba(16, 185, 129, 0.16),
              rgba(6, 95, 70, 0.94) 54%,
              rgba(2, 44, 34, 1) 100%
            )
          `,
        }}
      >
        <PitchMarkings />

        <div
          className="
            absolute
            left-4
            top-4
            z-30
          "
        >
          <span
            className="
              rounded-full
              border
              border-white/15
              bg-slate-950/85
              px-3
              py-1
              text-xs
              font-black
              text-white
              shadow-lg
              backdrop-blur
            "
          >
            Once recomendado
          </span>
        </div>

        <div
          className="
            absolute
            right-4
            top-4
            z-30
          "
        >
          <span
            className="
              rounded-full
              border
              border-emerald-200/25
              bg-emerald-950/85
              px-3
              py-1
              text-xs
              font-black
              text-emerald-100
              shadow-lg
              backdrop-blur
            "
          >
            {formation ?? "—"}
          </span>
        </div>

        {positionedPlayers.map(
          ({
            player,
            coordinate,
          }) => (
            <PitchPlayer
              key={
                player.squad_player_id
              }
              player={player}
              coordinate={
                coordinate
              }
              onSelect={
                onSelectPlayer
              }
              onRequestSwap={
                setPlayerToReplace
              }
              canBeReplaced={
                substitutes.some(
                  (substitute) =>
                    substitute.position ===
                    player.position,
                )
              }
            />
          ),
        )}


        {playerToReplace ? (
          <div
            className="
              absolute
              inset-0
              z-50
              flex
              items-center
              justify-center
              bg-slate-950/75
              p-5
              backdrop-blur-sm
            "
            onMouseDown={() => {
              setPlayerToReplace(null);
            }}
          >
            <section
              role="dialog"
              aria-modal="true"
              aria-label={`Sustituir a ${playerToReplace.player_name}`}
              className="
                max-h-[78%]
                w-full
                max-w-md
                overflow-y-auto
                rounded-3xl
                border
                border-white/10
                bg-slate-950
                p-5
                shadow-2xl
              "
              onMouseDown={(event) => {
                event.stopPropagation();
              }}
            >
              <div
                className="
                  mb-4
                  flex
                  items-start
                  justify-between
                  gap-4
                "
              >
                <div>
                  <p
                    className="
                      text-xs
                      font-bold
                      uppercase
                      tracking-wide
                      text-sky-300
                    "
                  >
                    Sustitución local
                  </p>

                  <h3
                    className="
                      mt-1
                      text-xl
                      font-black
                      text-white
                    "
                  >
                    Sustituir a {playerToReplace.player_name}
                  </h3>

                  <p
                    className="
                      mt-1
                      text-sm
                      text-slate-400
                    "
                  >
                    Solo se muestran suplentes de la misma posición.
                  </p>
                </div>

                <button
                  type="button"
                  onClick={() => {
                    setPlayerToReplace(null);
                  }}
                  aria-label="Cerrar sustitución"
                  className="
                    rounded-xl
                    border
                    border-white/10
                    bg-white/5
                    p-2
                    text-slate-300
                    transition
                    hover:bg-white/10
                    hover:text-white
                  "
                >
                  <X size={18} />
                </button>
              </div>

              {compatibleSubstitutes.length ? (
                <div className="space-y-3">
                  {compatibleSubstitutes.map(
                    (substitute) => (
                      <button
                        key={
                          substitute.squad_player_id
                        }
                        type="button"
                        onClick={() => {
                          handleConfirmSwap(
                            substitute.player_id,
                          );
                        }}
                        className="
                          flex
                          w-full
                          items-center
                          gap-3
                          rounded-2xl
                          border
                          border-white/10
                          bg-white/5
                          p-3
                          text-left
                          transition
                          hover:border-sky-300/35
                          hover:bg-sky-300/10
                        "
                      >
                        <PlayerAvatar
                          name={
                            substitute.player_name
                          }
                          photoUrl={
                            substitute.photo_url
                          }
                          size="sm"
                        />

                        <div
                          className="
                            min-w-0
                            flex-1
                          "
                        >
                          <p
                            className="
                              truncate
                              font-bold
                              text-white
                            "
                          >
                            {substitute.player_name}
                          </p>

                          <p
                            className="
                              mt-1
                              truncate
                              text-xs
                              text-slate-400
                            "
                          >
                            {substitute.team_name ?? "Sin equipo"}
                          </p>
                        </div>

                        <div className="text-right">
                          <StartingProbability
                            probability={
                              substitute.starting_probability
                            }
                            size="sm"
                            variant="pill"
                          />

                          <p
                            className="
                              mt-1
                              text-[10px]
                              text-slate-500
                            "
                          >
                            Puntuación {Math.round(substitute.score)}
                          </p>
                        </div>
                      </button>
                    ),
                  )}
                </div>
              ) : (
                <div
                  className="
                    rounded-2xl
                    border
                    border-dashed
                    border-white/10
                    bg-white/[0.03]
                    p-4
                    text-sm
                    text-slate-400
                  "
                >
                  No hay suplentes compatibles para esta posición.
                </div>
              )}
            </section>
          </div>
        ) : null}
      </div>
    </div>
  );
}