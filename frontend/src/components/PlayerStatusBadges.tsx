import {
  AlertTriangle,
  ArrowDown,
  ArrowUp,
  Ban,
  CircleHelp,
  Crown,
  HeartPulse,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import type {
  ComponentType,
} from "react";

import type {
  PlayerStatusBadge,
  PlayerStatusLevel,
} from "../types/coach";

interface Props {
  badges: PlayerStatusBadge[];
  compact?: boolean;
}

const LEVEL_CLASSES: Record<
  PlayerStatusLevel,
  string
> = {
  positive: `
    border-emerald-400/20
    bg-emerald-400/10
    text-emerald-300
  `,
  warning: `
    border-amber-400/20
    bg-amber-400/10
    text-amber-200
  `,
  danger: `
    border-red-400/20
    bg-red-400/10
    text-red-200
  `,
  neutral: `
    border-slate-400/20
    bg-slate-400/10
    text-slate-300
  `,
  info: `
    border-sky-400/20
    bg-sky-400/10
    text-sky-300
  `,
};

const ICONS: Record<
  string,
  ComponentType<{
    size?: number;
    className?: string;
  }>
> = {
  recommended_starter:
    ShieldCheck,
  very_likely_starter:
    ShieldCheck,
  probable_starter:
    ShieldCheck,
  rotation_risk:
    AlertTriangle,
  probable_substitute:
    CircleHelp,
  injured:
    HeartPulse,
  doubtful:
    CircleHelp,
  suspended:
    Ban,
  unavailable:
    Ban,
  captain:
    Crown,
  rising_value:
    ArrowUp,
  falling_value:
    ArrowDown,
  recommended:
    Sparkles,
};

export function PlayerStatusBadges({
  badges,
  compact = false,
}: Props) {
  if (!badges.length) {
    return null;
  }

  return (
    <div
      className="
        flex flex-wrap gap-1.5
      "
    >
      {badges.map(
        (
          badge,
          index,
        ) => {
          const Icon =
            ICONS[badge.code] ??
            CircleHelp;

          return (
            <span
              key={`${badge.code}-${index}`}
              title={
                badge.tooltip ??
                badge.label
              }
              className={`
                inline-flex
                items-center gap-1
                rounded-full border
                font-semibold
                ${LEVEL_CLASSES[
                  badge.level
                ]}
                ${
                  compact
                    ? "px-2 py-0.5 text-[10px]"
                    : "px-2.5 py-1 text-xs"
                }
              `}
            >
              <Icon
                size={
                  compact
                    ? 11
                    : 13
                }
              />

              {badge.label}
            </span>
          );
        },
      )}
    </div>
  );
}