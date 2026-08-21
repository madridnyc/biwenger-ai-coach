import { useState } from "react";
import {
  ArrowDown,
  ArrowRight,
  ArrowUp,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  CircleDollarSign,
  Medal,
  Sparkles,
  TrendingUp,
} from "lucide-react";

import type {
  TransferRecommendation,
} from "../types/transfers";

interface TransferRecommendationsProps {
  recommendations: TransferRecommendation[];
  combinationsEvaluated: number;
  viableCombinations: number;
  onSelectPlayer: (playerId: number) => void;
}

const MAX_VISIBLE_RECOMMENDATIONS = 5;

const POSITION_LABELS: Record<string, string> = {
  goalkeeper: "Portero",
  defender: "Defensa",
  midfielder: "Centrocampista",
  forward: "Delantero",
};

function formatCurrency(value: number): string {
  return new Intl.NumberFormat("es-ES", {
    style: "currency",
    currency: "EUR",
    maximumFractionDigits: 0,
  }).format(value);
}

function formatScore(value: number): string {
  return value.toLocaleString("es-ES", {
    minimumFractionDigits: 0,
    maximumFractionDigits: 2,
  });
}

function formatScoreChange(value: number): string {
  const prefix = value > 0 ? "+" : "";

  return `${prefix}${formatScore(value)}`;
}

function getImpactLabel(
  scoreChange: number,
): string {
  if (scoreChange >= 2) {
    return "Excelente";
  }

  if (scoreChange >= 1.5) {
    return "Muy recomendable";
  }

  if (scoreChange >= 1) {
    return "Interesante";
  }

  if (scoreChange > 0) {
    return "Mejora moderada";
  }

  return "Sin mejora";
}

function getImpactClasses(
  scoreChange: number,
): string {
  if (scoreChange >= 2) {
    return `
      border-emerald-300/30
      bg-emerald-400/15
      text-emerald-200
    `;
  }

  if (scoreChange >= 1.5) {
    return `
      border-sky-300/30
      bg-sky-400/15
      text-sky-200
    `;
  }

  if (scoreChange >= 1) {
    return `
      border-amber-300/30
      bg-amber-400/15
      text-amber-100
    `;
  }

  return `
    border-white/10
    bg-white/5
    text-slate-300
  `;
}

function RankingIcon({
  position,
}: {
  position: number;
}) {
  if (position === 1) {
    return (
      <Medal
        size={24}
        className="text-amber-300"
      />
    );
  }

  if (position === 2) {
    return (
      <Medal
        size={24}
        className="text-slate-300"
      />
    );
  }

  if (position === 3) {
    return (
      <Medal
        size={24}
        className="text-orange-300"
      />
    );
  }

  return (
    <span
      className="
        flex h-7 w-7 items-center
        justify-center rounded-full
        bg-white/5 text-sm
        font-bold text-slate-400
      "
    >
      {position}
    </span>
  );
}

function ImpactBar({
  scoreChange,
}: {
  scoreChange: number;
}) {
  const normalizedImpact = Math.max(
    0,
    Math.min(
      100,
      scoreChange / 3 * 100,
    ),
  );

  return (
    <div>
      <div
        className="
          mb-2 flex items-center
          justify-between gap-3
        "
      >
        <p className="text-xs text-slate-400">
          Impacto estimado
        </p>

        <p className="text-xs font-bold text-emerald-300">
          {getImpactLabel(scoreChange)}
        </p>
      </div>

      <div
        className="
          h-2 overflow-hidden
          rounded-full bg-slate-800
        "
      >
        <div
          className="
            h-full rounded-full
            bg-emerald-400
            transition-all duration-500
          "
          style={{
            width: `${normalizedImpact}%`,
          }}
        />
      </div>
    </div>
  );
}

function PlayerComparison({
  label,
  playerName,
  position,
  score,
  price,
  type,
  onClick,
}: {
  label: string;
  playerName: string;
  position: string;
  score: number;
  price: number;
  type: "sell" | "buy";
  onClick: () => void;
}) {
  const isBuy = type === "buy";

  return (
    <button
      type="button"
      onClick={onClick}
      className={`
        rounded-2xl border p-4
        text-left transition
        ${
          isBuy
            ? `
              border-emerald-400/20
              bg-emerald-400/10
              hover:border-emerald-300/40
              hover:bg-emerald-400/15
            `
            : `
              border-red-400/20
              bg-red-500/10
              hover:border-red-300/40
              hover:bg-red-500/15
            `
        }
      `}
    >
      <div
        className="
          mb-3 flex items-center
          justify-between gap-3
        "
      >
        <p
          className={`
            text-xs font-bold
            uppercase tracking-wide
            ${
              isBuy
                ? "text-emerald-300"
                : "text-red-300"
            }
          `}
        >
          {label}
        </p>

        {isBuy ? (
          <ArrowUp
            size={17}
            className="text-emerald-300"
          />
        ) : (
          <ArrowDown
            size={17}
            className="text-red-300"
          />
        )}
      </div>

      <p className="text-lg font-black text-white">
        {playerName}
      </p>

      <p className="mt-1 text-sm text-slate-400">
        {POSITION_LABELS[position] ??
          position}
      </p>

      <div
        className="
          mt-4 grid grid-cols-2
          gap-3 text-sm
        "
      >
        <div>
          <p className="text-xs text-slate-500">
            Score
          </p>

          <p className="mt-1 font-bold text-white">
            {score}/100
          </p>
        </div>

        <div>
          <p className="text-xs text-slate-500">
            Precio
          </p>

          <p className="mt-1 font-bold text-white">
            {formatCurrency(price)}
          </p>
        </div>
      </div>
    </button>
  );
}

function RecommendationRow({
  recommendation,
  rankingPosition,
  onSelectPlayer,
}: {
  recommendation: TransferRecommendation;
  rankingPosition: number;
  onSelectPlayer: (playerId: number) => void;
}) {
  const [expanded, setExpanded] =
    useState(false);

  const scoreDifference =
    recommendation.purchased_player.score -
    recommendation.sold_player.score;

  return (
    <article
      className="
        overflow-hidden rounded-3xl
        border border-white/10
        bg-slate-950/60
      "
    >
      <div
        className="
          flex flex-col gap-4 p-5
          lg:flex-row lg:items-center
        "
      >
        <div
          className="
            flex shrink-0 items-center
            gap-3 lg:w-16
          "
        >
          <RankingIcon
            position={rankingPosition}
          />
        </div>

        <div
          className="
            grid flex-1 gap-4
            md:grid-cols-[1fr_auto_1fr]
            md:items-center
          "
        >
          <button
            type="button"
            onClick={() => {
              onSelectPlayer(
                recommendation
                  .sold_player
                  .player_id,
              );
            }}
            className="
              min-w-0 text-left
              transition hover:opacity-80
            "
          >
            <p
              className="
                text-xs font-bold
                uppercase tracking-wide
                text-red-300
              "
            >
              Vender
            </p>

            <p
              className="
                mt-1 truncate text-lg
                font-black text-white
              "
            >
              {
                recommendation
                  .sold_player
                  .player_name
              }
            </p>

            <p className="mt-1 text-sm text-slate-400">
              {
                recommendation
                  .sold_player.score
              }/100 ·{" "}
              {formatCurrency(
                recommendation.sale_price,
              )}
            </p>
          </button>

          <ArrowRight
            size={24}
            className="
              rotate-90 text-emerald-300
              md:rotate-0
            "
          />

          <button
            type="button"
            onClick={() => {
              onSelectPlayer(
                recommendation
                  .purchased_player
                  .player_id,
              );
            }}
            className="
              min-w-0 text-left
              transition hover:opacity-80
            "
          >
            <p
              className="
                text-xs font-bold
                uppercase tracking-wide
                text-emerald-300
              "
            >
              Comprar
            </p>

            <p
              className="
                mt-1 truncate text-lg
                font-black text-white
              "
            >
              {
                recommendation
                  .purchased_player
                  .player_name
              }
            </p>

            <p className="mt-1 text-sm text-slate-400">
              {
                recommendation
                  .purchased_player.score
              }/100 ·{" "}
              {formatCurrency(
                recommendation.purchase_price,
              )}
            </p>
          </button>
        </div>

        <div
          className="
            flex shrink-0 flex-col
            items-start gap-3
            lg:w-56 lg:items-end
          "
        >
          <div
            className={`
              inline-flex items-center gap-2
              rounded-full border
              px-3 py-1 text-sm font-bold
              ${getImpactClasses(
                recommendation.score_change,
              )}
            `}
          >
            <TrendingUp size={16} />

            {formatScoreChange(
              recommendation.score_change,
            )}
          </div>

          <p className="text-sm text-slate-400">
            Saldo final:{" "}
            <span className="font-semibold text-white">
              {formatCurrency(
                recommendation
                  .balance_after_transfer,
              )}
            </span>
          </p>

          <button
            type="button"
            onClick={() => {
              setExpanded((current) => !current);
            }}
            className="
              inline-flex items-center gap-2
              text-sm font-semibold
              text-emerald-300 transition
              hover:text-emerald-200
            "
          >
            {expanded
              ? "Ocultar análisis"
              : "Ver análisis"}

            {expanded ? (
              <ChevronUp size={17} />
            ) : (
              <ChevronDown size={17} />
            )}
          </button>
        </div>
      </div>

      {expanded && (
        <div
          className="
            border-t border-white/10
            bg-black/10 p-5
          "
        >
          <div
            className="
              grid gap-5
              xl:grid-cols-[2fr_1fr]
            "
          >
            <div
              className="
                grid gap-4
                md:grid-cols-[1fr_auto_1fr]
                md:items-center
              "
            >
              <PlayerComparison
                label="Jugador saliente"
                playerName={
                  recommendation
                    .sold_player
                    .player_name
                }
                position={
                  recommendation
                    .sold_player.position
                }
                score={
                  recommendation
                    .sold_player.score
                }
                price={
                  recommendation.sale_price
                }
                type="sell"
                onClick={() => {
                  onSelectPlayer(
                    recommendation
                      .sold_player
                      .player_id,
                  );
                }}
              />

              <ArrowRight
                size={28}
                className="
                  mx-auto rotate-90
                  text-emerald-300
                  md:rotate-0
                "
              />

              <PlayerComparison
                label="Jugador entrante"
                playerName={
                  recommendation
                    .purchased_player
                    .player_name
                }
                position={
                  recommendation
                    .purchased_player.position
                }
                score={
                  recommendation
                    .purchased_player.score
                }
                price={
                  recommendation.purchase_price
                }
                type="buy"
                onClick={() => {
                  onSelectPlayer(
                    recommendation
                      .purchased_player
                      .player_id,
                  );
                }}
              />
            </div>

            <div
              className="
                rounded-2xl border
                border-white/10
                bg-white/5 p-4
              "
            >
              <ImpactBar
                scoreChange={
                  recommendation.score_change
                }
              />

              <dl className="mt-5 space-y-4">
                <div
                  className="
                    flex items-center
                    justify-between gap-4
                  "
                >
                  <dt className="text-sm text-slate-400">
                    Mejora del jugador
                  </dt>

                  <dd className="font-bold text-emerald-300">
                    +{scoreDifference}
                  </dd>
                </div>

                <div
                  className="
                    flex items-center
                    justify-between gap-4
                  "
                >
                  <dt className="text-sm text-slate-400">
                    Media actual
                  </dt>

                  <dd className="font-bold text-white">
                    {formatScore(
                      recommendation
                        .current_average_score,
                    )}
                  </dd>
                </div>

                <div
                  className="
                    flex items-center
                    justify-between gap-4
                  "
                >
                  <dt className="text-sm text-slate-400">
                    Media proyectada
                  </dt>

                  <dd className="font-bold text-emerald-300">
                    {formatScore(
                      recommendation
                        .projected_average_score,
                    )}
                  </dd>
                </div>

                <div
                  className="
                    flex items-center
                    justify-between gap-4
                  "
                >
                  <dt className="text-sm text-slate-400">
                    Saldo restante
                  </dt>

                  <dd className="font-bold text-white">
                    {formatCurrency(
                      recommendation
                        .balance_after_transfer,
                    )}
                  </dd>
                </div>
              </dl>
            </div>
          </div>

          <div
            className="
              mt-5 grid gap-3
              sm:grid-cols-2
            "
          >
            {recommendation.reasons.map(
              (reason) => (
                <div
                  key={reason}
                  className="
                    flex gap-3 rounded-2xl
                    border border-white/5
                    bg-white/5 p-3
                    text-sm text-slate-300
                  "
                >
                  <CheckCircle2
                    size={18}
                    className="
                      mt-0.5 shrink-0
                      text-emerald-300
                    "
                  />

                  <p>{reason}</p>
                </div>
              ),
            )}
          </div>
        </div>
      )}
    </article>
  );
}

export function TransferRecommendations({
  recommendations,
  combinationsEvaluated,
  viableCombinations,
  onSelectPlayer,
}: TransferRecommendationsProps) {
  const [showAll, setShowAll] =
    useState(false);

  const visibleRecommendations =
    showAll
      ? recommendations
      : recommendations.slice(
          0,
          MAX_VISIBLE_RECOMMENDATIONS,
        );

  return (
    <section className="mt-8">
      <div
        className="
          mb-5 flex flex-col gap-4
          lg:flex-row lg:items-end
          lg:justify-between
        "
      >
        <div>
          <div
            className="
              mb-2 inline-flex
              items-center gap-2
              rounded-full
              bg-emerald-400/10
              px-3 py-1 text-sm
              text-emerald-300
            "
          >
            <Sparkles size={16} />
            Mercado inteligente
          </div>

          <h2 className="text-2xl font-black text-white">
            Top fichajes recomendados
          </h2>

          <p className="mt-1 text-sm text-slate-400">
            Operaciones que mejoran la plantilla
            y mantienen un saldo viable.
          </p>
        </div>

        <div
          className="
            flex flex-wrap gap-3
            text-sm
          "
        >
          <div
            className="
              inline-flex items-center gap-2
              rounded-full border
              border-white/10
              bg-white/5 px-3 py-2
              text-slate-300
            "
          >
            <CircleDollarSign size={16} />

            {combinationsEvaluated} analizadas
          </div>

          <div
            className="
              inline-flex items-center gap-2
              rounded-full border
              border-emerald-400/20
              bg-emerald-400/10
              px-3 py-2
              text-emerald-300
            "
          >
            <CheckCircle2 size={16} />

            {viableCombinations} viables
          </div>
        </div>
      </div>

      {visibleRecommendations.length > 0 ? (
        <div className="space-y-4">
          {visibleRecommendations.map(
            (recommendation, index) => (
              <RecommendationRow
                key={`${recommendation.sold_player.player_id}-${recommendation.purchased_player.player_id}`}
                recommendation={
                  recommendation
                }
                rankingPosition={
                  index + 1
                }
                onSelectPlayer={
                  onSelectPlayer
                }
              />
            ),
          )}
        </div>
      ) : (
        <div
          className="
            rounded-3xl border
            border-white/10
            bg-white/5 p-6
            text-slate-400
          "
        >
          No hay operaciones recomendadas.
        </div>
      )}

      {recommendations.length >
        MAX_VISIBLE_RECOMMENDATIONS && (
        <div className="mt-5 text-center">
          <button
            type="button"
            onClick={() => {
              setShowAll(
                (current) => !current,
              );
            }}
            className="
              inline-flex items-center
              gap-2 rounded-2xl
              border border-white/10
              bg-white/5 px-5 py-3
              font-semibold text-white
              transition
              hover:border-emerald-400/30
              hover:bg-emerald-400/10
            "
          >
            {showAll
              ? "Mostrar solo el Top 5"
              : `Ver las ${recommendations.length} recomendaciones`}

            {showAll ? (
              <ChevronUp size={18} />
            ) : (
              <ChevronDown size={18} />
            )}
          </button>
        </div>
      )}
    </section>
  );
}