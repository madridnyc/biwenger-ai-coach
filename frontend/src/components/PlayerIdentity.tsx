import {
  ArrowDown,
  ArrowUp,
  Minus,
} from "lucide-react";

import type {
  LineupPlayer,
} from "../types/coach";
import {
  PlayerAvatar,
} from "./PlayerAvatar";
import {
  PlayerStatusBadges,
} from "./PlayerStatusBadges";
import {
  StartingProbability,
} from "./StartingProbability";
import {
  TeamCrest,
} from "./TeamCrest";

interface Props {
  player: LineupPlayer;
  compact?: boolean;
}

const POSITION_LABELS: Record<
  string,
  string
> = {
  goalkeeper: "Portero",
  defender: "Defensa",
  midfielder: "Centrocampista",
  forward: "Delantero",
};

function formatPriceChange(
  value: number,
): string {
  return new Intl.NumberFormat(
    "es-ES",
    {
      style: "currency",
      currency: "EUR",
      maximumFractionDigits: 0,
      signDisplay: "always",
    },
  ).format(value);
}

export function PlayerIdentity({
  player,
  compact = false,
}: Props) {
  const positionLabel =
    POSITION_LABELS[
      player.position
    ] ?? player.position;

  const PriceIcon =
    player.price_increment > 0
      ? ArrowUp
      : player.price_increment < 0
        ? ArrowDown
        : Minus;

  const priceClass =
    player.price_increment > 0
      ? "text-emerald-300"
      : player.price_increment < 0
        ? "text-red-300"
        : "text-slate-500";

  return (
    <div
      className="
        flex min-w-0
        items-center gap-3
      "
    >
      <div className="relative shrink-0">
        <PlayerAvatar
          name={player.player_name}
          photoUrl={
            player.photo_url
          }
          size={
            compact
              ? "sm"
              : "md"
          }
        />

        <div
          className="
            absolute
            -bottom-1 -left-1
            rounded-full
            border border-white/15
            bg-slate-950
            p-0.5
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

      <div className="min-w-0 flex-1">
        <div
          className="
            flex min-w-0
            items-start
            justify-between
            gap-3
          "
        >
          <div className="min-w-0">
            <p
              className="
                truncate
                font-black
                text-white
              "
            >
              {player.player_name}
            </p>

            <p
              className="
                mt-1 truncate
                text-xs
                text-slate-400
              "
            >
              {player.team_name ??
                "Equipo sin identificar"}
              {" · "}
              {positionLabel}
            </p>
          </div>

          <StartingProbability
            probability={
              player.starting_probability
            }
            size="sm"
          />
        </div>

        {!compact ? (
          <>
            <div
              className={`
                mt-1.5
                inline-flex
                items-center gap-1
                text-xs
                ${priceClass}
              `}
              title="Variación diaria del valor de mercado"
            >
              <PriceIcon
                size={13}
              />

              {formatPriceChange(
                player.price_increment,
              )}
            </div>

            <div className="mt-2">
              <PlayerStatusBadges
                badges={
                  player.status_badges
                }
                compact
              />
            </div>
          </>
        ) : null}
      </div>
    </div>
  );
}