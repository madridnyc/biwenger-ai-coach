import type {
  ReactNode,
} from "react";

import {
  AlertTriangle,
  ArrowRight,
  ArrowRightLeft,
  Clock3,
  Crosshair,
  Shield,
  Sparkles,
  Target,
  TrendingDown,
  TrendingUp,
  UserRoundCheck,
  X,
} from "lucide-react";

import {
  usePlayerDetails,
} from "../hooks/usePlayerDetails";

import type {
  PlayerHistory,
  PlayerPriceHistoryPoint,
  PlayerTransferHistoryItem,
} from "../types/coach";

interface PlayerDetailsModalProps {
  playerId: number | null;
  onClose: () => void;
}

interface NormalizedPricePoint {
  capturedAt: string;
  timestamp: number;
  price: number;
  priceIncrement: number;
}

interface ChartPoint {
  x: number;
  y: number;
  price: number;
  date: Date;
  timestamp: number;
}

interface TransferMarker {
  transfer: PlayerTransferHistoryItem;
  x: number;
  y: number;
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

const TRANSFER_TYPE_LABELS: Record<
  string,
  string
> = {
  purchase: "Compra",
  sale: "Venta",
  buy: "Compra",
  sell: "Venta",
  market: "Mercado",
  swap: "Intercambio",
};

const CHART_WIDTH = 1000;
const CHART_HEIGHT = 330;

const CHART_LEFT = 94;
const CHART_RIGHT = 970;
const CHART_TOP = 34;
const CHART_BOTTOM = 265;

function normalizePercentage(
  value: number,
): number {
  if (!Number.isFinite(value)) {
    return 0;
  }

  const normalized =
    value <= 1
      ? value * 100
      : value;

  return Math.max(
    0,
    Math.min(
      100,
      Math.round(normalized),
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

function formatComponentScore(
  score: number,
): string {
  if (score > 0) {
    return `+${score}`;
  }

  return `${score}`;
}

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

function formatCompactCurrency(
  value: number,
): string {
  return new Intl.NumberFormat(
    "es-ES",
    {
      notation: "compact",
      style: "currency",
      currency: "EUR",
      maximumFractionDigits: 1,
    },
  ).format(value);
}

function formatDateTime(
  value: string,
): string {
  const date = new Date(value);

  if (
    Number.isNaN(
      date.getTime(),
    )
  ) {
    return "Fecha no disponible";
  }

  return new Intl.DateTimeFormat(
    "es-ES",
    {
      day: "2-digit",
      month: "short",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    },
  ).format(date);
}

function formatShortDate(
  date: Date,
): string {
  return new Intl.DateTimeFormat(
    "es-ES",
    {
      day: "2-digit",
      month: "short",
    },
  ).format(date);
}

function getTransferTypeLabel(
  transferType: string,
): string {
  return (
    TRANSFER_TYPE_LABELS[
      transferType
    ] ??
    transferType
      .replaceAll("_", " ")
      .replace(
        /^./,
        (character) =>
          character.toUpperCase(),
      )
  );
}

function RatingCard({
  label,
  value,
}: {
  label: string;
  value: number;
}) {
  const normalizedValue =
    Math.max(
      0,
      Math.min(
        100,
        Math.round(value),
      ),
    );

  return (
    <div
      className="
        rounded-2xl
        border border-white/10
        bg-white/5
        p-4
      "
    >
      <p
        className="
          text-sm
          text-slate-400
        "
      >
        {label}
      </p>

      <div
        className="
          mt-2
          flex items-end
          gap-2
        "
      >
        <p
          className="
            text-2xl
            font-black
            text-white
          "
        >
          {normalizedValue}
        </p>

        <p
          className="
            pb-1
            text-sm
            text-slate-500
          "
        >
          /100
        </p>
      </div>

      <div
        className="
          mt-3
          h-2
          overflow-hidden
          rounded-full
          bg-slate-800
        "
      >
        <div
          className="
            h-full
            rounded-full
            bg-emerald-400
          "
          style={{
            width:
              `${normalizedValue}%`,
          }}
        />
      </div>
    </div>
  );
}

function MetricCard({
  icon,
  label,
  value,
  valueClassName = "",
}: {
  icon: ReactNode;
  label: string;
  value: string | number;
  valueClassName?: string;
}) {
  return (
    <div
      className="
        rounded-2xl
        border border-white/10
        bg-white/5
        p-4
      "
    >
      <div
        className="
          mb-3
          text-emerald-300
        "
      >
        {icon}
      </div>

      <p
        className="
          text-sm
          text-slate-400
        "
      >
        {label}
      </p>

      <p
        className={`
          mt-1
          text-xl
          font-bold
          text-white
          ${valueClassName}
        `}
      >
        {value}
      </p>
    </div>
  );
}

function getLocalDayKey(
  value: string,
): string | null {
  const date = new Date(value);

  if (
    Number.isNaN(
      date.getTime(),
    )
  ) {
    return null;
  }

  const year =
    date.getFullYear();

  const month =
    String(
      date.getMonth() + 1,
    ).padStart(
      2,
      "0",
    );

  const day =
    String(
      date.getDate(),
    ).padStart(
      2,
      "0",
    );

  return `${year}-${month}-${day}`;
}

function normalizePriceHistory(
  priceHistory:
    PlayerPriceHistoryPoint[],
): NormalizedPricePoint[] {
  const orderedPoints = [
    ...priceHistory,
  ]
    .filter(
      (point) => {
        const timestamp =
          new Date(
            point.captured_at,
          ).getTime();

        return (
          Number.isFinite(
            point.price,
          ) &&
          point.price >= 0 &&
          !Number.isNaN(
            timestamp,
          )
        );
      },
    )
    .sort(
      (
        firstPoint,
        secondPoint,
      ) =>
        new Date(
          firstPoint.captured_at,
        ).getTime() -
        new Date(
          secondPoint.captured_at,
        ).getTime(),
    );

  const latestPointByDay =
    new Map<
      string,
      PlayerPriceHistoryPoint
    >();

  for (const point of orderedPoints) {
    const dayKey =
      getLocalDayKey(
        point.captured_at,
      );

    if (!dayKey) {
      continue;
    }

    latestPointByDay.set(
      dayKey,
      point,
    );
  }

  return Array.from(
    latestPointByDay.values(),
  )
    .map(
      (point) => ({
        capturedAt:
          point.captured_at,

        timestamp:
          new Date(
            point.captured_at,
          ).getTime(),

        price:
          point.price,

        priceIncrement:
          point.price_increment,
      }),
    )
    .sort(
      (
        firstPoint,
        secondPoint,
      ) =>
        firstPoint.timestamp -
        secondPoint.timestamp,
    );
}

function buildChartPoints(
  history:
    NormalizedPricePoint[],
  maximumValue: number,
): ChartPoint[] {
  if (!history.length) {
    return [];
  }

  const firstTimestamp =
    history[0].timestamp;

  const lastTimestamp =
    history[
      history.length - 1
    ].timestamp;

  const timeRange =
    lastTimestamp -
    firstTimestamp;

  return history.map(
    (
      point,
      index,
    ) => {
      const ratioX =
        history.length === 1
          ? 0.5
          : timeRange > 0
            ? (
                point.timestamp -
                firstTimestamp
              ) / timeRange
            : index /
              (
                history.length -
                1
              );

      const ratioY =
        maximumValue > 0
          ? point.price /
            maximumValue
          : 0;

      return {
        x:
          CHART_LEFT +
          ratioX *
            (
              CHART_RIGHT -
              CHART_LEFT
            ),

        y:
          CHART_BOTTOM -
          ratioY *
            (
              CHART_BOTTOM -
              CHART_TOP
            ),

        price:
          point.price,

        date:
          new Date(
            point.capturedAt,
          ),

        timestamp:
          point.timestamp,
      };
    },
  );
}

function buildPath(
  points: ChartPoint[],
): string {
  return points
    .map(
      (
        point,
        index,
      ) =>
        `${
          index === 0
            ? "M"
            : "L"
        } ${point.x} ${point.y}`,
    )
    .join(" ");
}

function getNearestChartPoint(
  transferTimestamp: number,
  points: ChartPoint[],
): ChartPoint | null {
  if (!points.length) {
    return null;
  }

  return points.reduce(
    (
      nearest,
      point,
    ) => {
      const nearestDistance =
        Math.abs(
          nearest.timestamp -
            transferTimestamp,
        );

      const currentDistance =
        Math.abs(
          point.timestamp -
            transferTimestamp,
        );

      return currentDistance <
        nearestDistance
        ? point
        : nearest;
    },
  );
}

function getTransferXPosition(
  transferTimestamp: number,
  points: ChartPoint[],
): number | null {
  if (!points.length) {
    return null;
  }

  const firstTimestamp =
    points[0].timestamp;

  const lastTimestamp =
    points[
      points.length - 1
    ].timestamp;

  const timeRange =
    lastTimestamp -
    firstTimestamp;

  if (timeRange <= 0) {
    return (
      CHART_LEFT +
      (
        CHART_RIGHT -
        CHART_LEFT
      ) / 2
    );
  }

  const clampedTimestamp =
    Math.max(
      firstTimestamp,
      Math.min(
        lastTimestamp,
        transferTimestamp,
      ),
    );

  const ratio =
    (
      clampedTimestamp -
      firstTimestamp
    ) / timeRange;

  return (
    CHART_LEFT +
    ratio *
      (
        CHART_RIGHT -
        CHART_LEFT
      )
  );
}

function PriceHistoryChart({
  history,
}: {
  history: PlayerHistory;
}) {
  const normalizedHistory =
    normalizePriceHistory(
      history.price_history,
    );

  if (!normalizedHistory.length) {
    return (
      <div
        className="
          flex min-h-[280px]
          items-center
          justify-center
          rounded-2xl
          border
          border-dashed
          border-white/10
          bg-white/[0.03]
          p-6
          text-center
          text-sm
          text-slate-400
        "
      >
        Todavía no hay registros
        suficientes para mostrar la
        evolución del precio.
      </div>
    );
  }

  const prices =
    normalizedHistory.map(
      (point) =>
        point.price,
    );

  const rawMaximum =
    Math.max(
      ...prices,
      1,
    );

  const maximumValue =
    Math.ceil(
      (
        rawMaximum * 1.1
      ) / 100_000,
    ) * 100_000;

  const chartPoints =
    buildChartPoints(
      normalizedHistory,
      maximumValue,
    );

  const chartPath =
    buildPath(
      chartPoints,
    );

  const transferMarkers:
    TransferMarker[] =
      history.transfers
        .map(
          (transfer) => {
            const transferTimestamp =
              new Date(
                transfer.executed_at,
              ).getTime();

            if (
              Number.isNaN(
                transferTimestamp,
              )
            ) {
              return null;
            }

            const nearestPoint =
              getNearestChartPoint(
                transferTimestamp,
                chartPoints,
              );

            const x =
              getTransferXPosition(
                transferTimestamp,
                chartPoints,
              );

            if (
              !nearestPoint ||
              x === null
            ) {
              return null;
            }

            return {
              transfer,
              x,
              y: nearestPoint.y,
            };
          },
        )
        .filter(
          (
            marker,
          ): marker is TransferMarker =>
            marker !== null,
        );

  const yTicks =
    Array.from(
      {
        length: 6,
      },
      (
        _,
        index,
      ) => {
        const ratio =
          index / 5;

        return {
          value:
            maximumValue *
            (
              1 - ratio
            ),

          y:
            CHART_TOP +
            (
              CHART_BOTTOM -
              CHART_TOP
            ) *
              ratio,
        };
      },
    );

  const xLabelIndexes =
    Array.from(
      new Set([
        0,
        Math.floor(
          (
            chartPoints.length -
            1
          ) * 0.25,
        ),
        Math.floor(
          (
            chartPoints.length -
            1
          ) * 0.5,
        ),
        Math.floor(
          (
            chartPoints.length -
            1
          ) * 0.75,
        ),
        chartPoints.length - 1,
      ]),
    );

  const firstPrice =
    normalizedHistory[0].price;

  const currentPrice =
    normalizedHistory[
      normalizedHistory.length - 1
    ].price;

  const totalChange =
    currentPrice -
    firstPrice;

  const totalChangePercentage =
    firstPrice > 0
      ? (
          totalChange /
          firstPrice
        ) * 100
      : 0;

  const trendIsPositive =
    totalChange >= 0;

  return (
    <div>
      <div
        className="
          mb-4
          flex flex-col
          gap-3
          sm:flex-row
          sm:items-center
          sm:justify-between
        "
      >
        <div
          className="
            flex flex-wrap
            items-center
            gap-4
            text-xs
            text-slate-400
          "
        >
          <span
            className="
              inline-flex
              items-center
              gap-2
            "
          >
            <span
              className="
                h-2.5
                w-2.5
                rounded-full
                bg-emerald-400
              "
            />

            Valor real
          </span>

          {transferMarkers.length >
          0 ? (
            <span
              className="
                inline-flex
                items-center
                gap-2
              "
            >
              <span
                className="
                  h-2.5
                  w-2.5
                  rounded-full
                  bg-amber-300
                "
              />

              Traspaso
            </span>
          ) : null}

          <span>
            {
              normalizedHistory.length
            }{" "}
            registros diarios
          </span>
        </div>

        <div
          className={`
            inline-flex
            w-fit
            items-center
            gap-2
            rounded-full
            border
            px-3
            py-1.5
            text-xs
            font-bold
            ${
              trendIsPositive
                ? `
                  border-emerald-300/25
                  bg-emerald-300/10
                  text-emerald-200
                `
                : `
                  border-red-300/25
                  bg-red-300/10
                  text-red-200
                `
            }
          `}
        >
          {trendIsPositive ? (
            <TrendingUp
              size={14}
            />
          ) : (
            <TrendingDown
              size={14}
            />
          )}

          {totalChange > 0
            ? "+"
            : ""}
          {totalChangePercentage.toFixed(
            1,
          )}
          %
        </div>
      </div>

      <div
        className="
          overflow-hidden
          rounded-2xl
          border
          border-white/10
          bg-[#04101d]
          p-3
        "
      >
        <svg
          viewBox={`0 0 ${CHART_WIDTH} ${CHART_HEIGHT}`}
          role="img"
          aria-label="Gráfico histórico del precio real del jugador"
          className="
            h-auto
            w-full
            overflow-visible
          "
        >
          <defs>
            <linearGradient
              id={`price-area-gradient-${history.player_id}`}
              x1="0"
              x2="0"
              y1="0"
              y2="1"
            >
              <stop
                offset="0%"
                stopColor="#34d399"
                stopOpacity="0.28"
              />

              <stop
                offset="100%"
                stopColor="#34d399"
                stopOpacity="0"
              />
            </linearGradient>
          </defs>

          {yTicks.map(
            (tick) => (
              <g
                key={
                  tick.y
                }
              >
                <line
                  x1={
                    CHART_LEFT
                  }
                  x2={
                    CHART_RIGHT
                  }
                  y1={tick.y}
                  y2={tick.y}
                  stroke="rgba(148,163,184,0.16)"
                  strokeWidth="1"
                />

                <text
                  x={
                    CHART_LEFT -
                    12
                  }
                  y={
                    tick.y + 5
                  }
                  textAnchor="end"
                  fill="#94a3b8"
                  fontSize="17"
                >
                  {formatCompactCurrency(
                    tick.value,
                  )}
                </text>
              </g>
            ),
          )}

          <line
            x1={
              CHART_LEFT
            }
            x2={
              CHART_LEFT
            }
            y1={
              CHART_TOP
            }
            y2={
              CHART_BOTTOM
            }
            stroke="rgba(148,163,184,0.25)"
            strokeWidth="1"
          />

          <line
            x1={
              CHART_LEFT
            }
            x2={
              CHART_RIGHT
            }
            y1={
              CHART_BOTTOM
            }
            y2={
              CHART_BOTTOM
            }
            stroke="rgba(148,163,184,0.25)"
            strokeWidth="1"
          />

          {chartPoints.length >
          1 ? (
            <path
              d={`
                ${chartPath}
                L ${
                  chartPoints[
                    chartPoints.length -
                    1
                  ].x
                } ${CHART_BOTTOM}
                L ${
                  chartPoints[0].x
                } ${CHART_BOTTOM}
                Z
              `}
              fill={`url(#price-area-gradient-${history.player_id})`}
            />
          ) : null}

          {chartPoints.length >
          1 ? (
            <path
              d={chartPath}
              fill="none"
              stroke="#34d399"
              strokeWidth="5"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          ) : null}

          {chartPoints.map(
            (
              point,
              index,
            ) => (
              <circle
                key={`
                  price-${point.timestamp}-${index}
                `}
                cx={point.x}
                cy={point.y}
                r={
                  chartPoints.length <=
                  20
                    ? 6
                    : 4
                }
                fill="#07111f"
                stroke="#34d399"
                strokeWidth="3"
              >
                <title>
                  {`${formatDateTime(
                    point.date.toISOString(),
                  )}: ${formatCurrency(
                    point.price,
                  )}`}
                </title>
              </circle>
            ),
          )}

          {transferMarkers.map(
            ({
              transfer,
              x,
              y,
            }) => (
              <g
                key={
                  transfer.id
                }
              >
                <line
                  x1={x}
                  x2={x}
                  y1={
                    CHART_TOP
                  }
                  y2={
                    CHART_BOTTOM
                  }
                  stroke="#fcd34d"
                  strokeWidth="2"
                  strokeDasharray="6 6"
                  opacity="0.65"
                />

                <circle
                  cx={x}
                  cy={y}
                  r="10"
                  fill="#fcd34d"
                  stroke="#07111f"
                  strokeWidth="4"
                >
                  <title>
                    {`${formatDateTime(
                      transfer.executed_at,
                    )}: ${
                      transfer.seller_name
                    } → ${
                      transfer.buyer_name
                    } por ${formatCurrency(
                      transfer.price,
                    )}`}
                  </title>
                </circle>
              </g>
            ),
          )}

          {xLabelIndexes.map(
            (index) => {
              const point =
                chartPoints[index];

              if (!point) {
                return null;
              }

              return (
                <text
                  key={`
                    date-${point.timestamp}-${index}
                  `}
                  x={point.x}
                  y="303"
                  textAnchor="middle"
                  fill="#94a3b8"
                  fontSize="17"
                >
                  {formatShortDate(
                    point.date,
                  )}
                </text>
              );
            },
          )}
        </svg>
      </div>

      <p
        className="
          mt-3
          text-xs
          leading-5
          text-slate-500
        "
      >
        Se muestra el último precio
        registrado de cada día. El eje
        vertical comienza en cero para
        representar la variación real y
        evitar que pequeñas subidas o
        bajadas parezcan mayores de lo
        que son.
      </p>
    </div>
  );
}

function PriceSummary({
  history,
}: {
  history: PlayerHistory;
}) {
  const normalizedHistory =
    normalizePriceHistory(
      history.price_history,
    );

  if (!normalizedHistory.length) {
    return null;
  }

  const prices =
    normalizedHistory.map(
      (point) =>
        point.price,
    );

  const initialPrice =
    prices[0];

  const currentPrice =
    prices[
      prices.length - 1
    ];

  const minimumPrice =
    Math.min(
      ...prices,
    );

  const maximumPrice =
    Math.max(
      ...prices,
    );

  const totalChange =
    currentPrice -
    initialPrice;

  const totalChangePercentage =
    initialPrice > 0
      ? (
          totalChange /
          initialPrice
        ) * 100
      : 0;

  const changeIsPositive =
    totalChange >= 0;

  const changePrefix =
    totalChange > 0
      ? "+"
      : "";

  return (
    <div
      className="
        mb-5
        grid gap-3
        sm:grid-cols-2
        xl:grid-cols-4
      "
    >
      <MetricCard
        icon={
          <TrendingUp
            size={21}
          />
        }
        label="Valor actual"
        value={formatCurrency(
          currentPrice,
        )}
      />

      <MetricCard
        icon={
          <TrendingDown
            size={21}
          />
        }
        label="Valor mínimo"
        value={formatCurrency(
          minimumPrice,
        )}
      />

      <MetricCard
        icon={
          <TrendingUp
            size={21}
          />
        }
        label="Valor máximo"
        value={formatCurrency(
          maximumPrice,
        )}
      />

      <MetricCard
        icon={
          changeIsPositive ? (
            <TrendingUp
              size={21}
            />
          ) : (
            <TrendingDown
              size={21}
            />
          )
        }
        label="Variación real"
        value={`${changePrefix}${formatCurrency(
          totalChange,
        )} (${changePrefix}${totalChangePercentage.toFixed(
          1,
        )} %)`}
        valueClassName={
          changeIsPositive
            ? "text-emerald-200"
            : "text-red-200"
        }
      />
    </div>
  );
}

function TransferHistory({
  transfers,
}: {
  transfers:
    PlayerTransferHistoryItem[];
}) {
  if (!transfers.length) {
    return (
      <div
        className="
          rounded-2xl
          border
          border-dashed
          border-white/10
          bg-white/[0.03]
          p-5
          text-sm
          text-slate-400
        "
      >
        No hay traspasos registrados
        para este jugador.
      </div>
    );
  }

  const orderedTransfers = [
    ...transfers,
  ].sort(
    (
      firstTransfer,
      secondTransfer,
    ) =>
      new Date(
        secondTransfer.executed_at,
      ).getTime() -
      new Date(
        firstTransfer.executed_at,
      ).getTime(),
  );

  return (
    <div className="space-y-3">
      {orderedTransfers.map(
        (transfer) => (
          <article
            key={transfer.id}
            className="
              rounded-2xl
              border
              border-white/10
              bg-white/5
              p-4
            "
          >
            <div
              className="
                flex flex-col
                gap-4
                sm:flex-row
                sm:items-center
                sm:justify-between
              "
            >
              <div
                className="
                  flex min-w-0
                  items-center
                  gap-3
                "
              >
                <div
                  className="
                    flex
                    h-10
                    w-10
                    shrink-0
                    items-center
                    justify-center
                    rounded-xl
                    border
                    border-amber-300/25
                    bg-amber-300/10
                    text-amber-200
                  "
                >
                  <ArrowRightLeft
                    size={19}
                  />
                </div>

                <div className="min-w-0">
                  <div
                    className="
                      flex flex-wrap
                      items-center
                      gap-2
                      font-semibold
                      text-white
                    "
                  >
                    <span>
                      {
                        transfer.seller_name
                      }
                    </span>

                    <ArrowRight
                      size={15}
                      className="
                        text-slate-500
                      "
                    />

                    <span>
                      {
                        transfer.buyer_name
                      }
                    </span>
                  </div>

                  <p
                    className="
                      mt-1
                      text-sm
                      text-slate-400
                    "
                  >
                    {formatDateTime(
                      transfer.executed_at,
                    )}
                  </p>
                </div>
              </div>

              <div
                className="
                  shrink-0
                  sm:text-right
                "
              >
                <p
                  className="
                    text-lg
                    font-black
                    text-amber-200
                  "
                >
                  {formatCurrency(
                    transfer.price,
                  )}
                </p>

                <p
                  className="
                    mt-1
                    text-xs
                    uppercase
                    tracking-wide
                    text-slate-500
                  "
                >
                  {getTransferTypeLabel(
                    transfer.transfer_type,
                  )}
                </p>
              </div>
            </div>
          </article>
        ),
      )}
    </div>
  );
}

export function PlayerDetailsModal({
  playerId,
  onClose,
}: PlayerDetailsModalProps) {
  const playerDetailsQuery =
    usePlayerDetails(
      playerId,
    );

  if (playerId === null) {
    return null;
  }

  const details =
    playerDetailsQuery.data;

  const prediction =
    details?.prediction;

  const role =
    details?.role;

  const history =
    details?.history;

  const warnings =
    prediction && role
      ? Array.from(
          new Set([
            ...prediction.warnings,
            ...role.warnings,
          ]),
        )
      : [];

  const reasons =
    prediction && role
      ? Array.from(
          new Set([
            ...prediction.reasons,
            ...role.reasons,
          ]),
        )
      : [];

  return (
    <div
      className="
        fixed inset-0 z-50
        flex items-center
        justify-center
        bg-slate-950/80
        p-4
        backdrop-blur-sm
      "
      onMouseDown={
        onClose
      }
    >
      <section
        role="dialog"
        aria-modal="true"
        aria-label="Perfil del jugador"
        className="
          max-h-[92vh]
          w-full
          max-w-5xl
          overflow-y-auto
          rounded-3xl
          border
          border-white/10
          bg-[#07111f]
          shadow-2xl
        "
        onMouseDown={(
          event,
        ) => {
          event.stopPropagation();
        }}
      >
        <header
          className="
            sticky top-0 z-10
            flex
            items-start
            justify-between
            gap-4
            border-b
            border-white/10
            bg-[#07111f]/95
            p-6
            backdrop-blur
          "
        >
          <div>
            <div
              className="
                mb-3
                inline-flex
                items-center
                gap-2
                rounded-full
                bg-emerald-400/10
                px-3
                py-1
                text-sm
                text-emerald-300
              "
            >
              <Sparkles
                size={15}
              />

              Perfil inteligente
            </div>

            <h2
              className="
                text-3xl
                font-black
                text-white
              "
            >
              {prediction
                ?.player_name ??
                role
                  ?.player_name ??
                history
                  ?.player_name ??
                "Cargando jugador..."}
            </h2>

            {role ? (
              <p
                className="
                  mt-1
                  text-slate-400
                "
              >
                {POSITION_LABELS[
                  role.position
                ] ??
                  role.position}

                {" · "}

                {
                  role
                    .primary_role_name
                }
              </p>
            ) : null}
          </div>

          <button
            type="button"
            onClick={
              onClose
            }
            aria-label="Cerrar ficha"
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
            <X size={22} />
          </button>
        </header>

        <div className="p-6">
          {playerDetailsQuery
            .isLoading ? (
            <div
              className="
                rounded-2xl
                border
                border-white/10
                bg-white/5
                p-5
                text-slate-300
              "
            >
              Cargando perfil del
              jugador...
            </div>
          ) : null}

          {playerDetailsQuery
            .isError ? (
            <div
              className="
                rounded-2xl
                border
                border-red-400/30
                bg-red-500/10
                p-5
                text-red-200
              "
            >
              No se pudo cargar la ficha
              del jugador.
            </div>
          ) : null}

          {prediction &&
          role &&
          history ? (
            <>
              <div
                className="
                  mb-6
                  grid gap-4
                  sm:grid-cols-2
                  xl:grid-cols-4
                "
              >
                <MetricCard
                  icon={
                    <Target
                      size={21}
                    />
                  }
                  label="Puntos esperados"
                  value={
                    prediction
                      .next_fixture_points
                  }
                />

                <MetricCard
                  icon={
                    <UserRoundCheck
                      size={21}
                    />
                  }
                  label="Probabilidad de titular"
                  value={formatPercentage(
                    prediction
                      .starting_probability,
                  )}
                />

                <MetricCard
                  icon={
                    <Clock3
                      size={21}
                    />
                  }
                  label="Minutos esperados"
                  value={
                    prediction
                      .expected_minutes
                  }
                />

                <MetricCard
                  icon={
                    <TrendingUp
                      size={21}
                    />
                  }
                  label="Confianza"
                  value={formatPercentage(
                    prediction.confidence,
                  )}
                />
              </div>

              <article
                className="
                  mb-6
                  rounded-3xl
                  border
                  border-white/10
                  bg-slate-950/60
                  p-5
                "
              >
                <div
                  className="
                    mb-5
                    flex flex-col
                    gap-2
                    sm:flex-row
                    sm:items-center
                    sm:justify-between
                  "
                >
                  <div>
                    <h3
                      className="
                        text-xl
                        font-bold
                        text-white
                      "
                    >
                      Histórico de precio
                    </h3>

                    <p
                      className="
                        mt-1
                        text-sm
                        text-slate-400
                      "
                    >
                      Evolución real del
                      valor del jugador,
                      agrupada por día.
                    </p>
                  </div>

                  <span
                    className="
                      w-fit
                      rounded-full
                      border
                      border-amber-300/20
                      bg-amber-300/10
                      px-3
                      py-1
                      text-xs
                      font-bold
                      text-amber-200
                    "
                  >
                    {
                      history
                        .transfers
                        .length
                    }{" "}
                    traspasos
                  </span>
                </div>

                <PriceSummary
                  history={history}
                />

                <PriceHistoryChart
                  history={history}
                />
              </article>

              <article
                className="
                  mb-6
                  rounded-3xl
                  border
                  border-white/10
                  bg-slate-950/60
                  p-5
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
                    className="
                      flex
                      h-10
                      w-10
                      items-center
                      justify-center
                      rounded-xl
                      border
                      border-amber-300/25
                      bg-amber-300/10
                      text-amber-200
                    "
                  >
                    <ArrowRightLeft
                      size={20}
                    />
                  </div>

                  <div>
                    <h3
                      className="
                        text-xl
                        font-bold
                        text-white
                      "
                    >
                      Historial de traspasos
                    </h3>

                    <p
                      className="
                        mt-1
                        text-sm
                        text-slate-400
                      "
                    >
                      Compras y ventas
                      registradas para este
                      jugador.
                    </p>
                  </div>
                </div>

                <TransferHistory
                  transfers={
                    history.transfers
                  }
                />
              </article>

              <div
                className="
                  mb-6
                  grid gap-4
                  sm:grid-cols-2
                  xl:grid-cols-4
                "
              >
                <RatingCard
                  label="Ataque"
                  value={
                    role.attack_rating
                  }
                />

                <RatingCard
                  label="Defensa"
                  value={
                    role.defense_rating
                  }
                />

                <RatingCard
                  label="Creación"
                  value={
                    role.creation_rating
                  }
                />

                <RatingCard
                  label="Fiabilidad"
                  value={
                    role
                      .reliability_rating
                  }
                />
              </div>

              <div
                className="
                  mb-6
                  grid gap-4
                  sm:grid-cols-2
                  lg:grid-cols-3
                "
              >
                <MetricCard
                  icon={
                    <Crosshair
                      size={21}
                    />
                  }
                  label="Probabilidad de gol"
                  value={formatPercentage(
                    role.goal_probability,
                  )}
                />

                <MetricCard
                  icon={
                    <Target
                      size={21}
                    />
                  }
                  label="Probabilidad de asistencia"
                  value={formatPercentage(
                    role.assist_probability,
                  )}
                />

                <MetricCard
                  icon={
                    <Shield
                      size={21}
                    />
                  }
                  label="Riesgo de rotación"
                  value={formatPercentage(
                    role.rotation_risk,
                  )}
                />
              </div>

              <div
                className="
                  grid gap-6
                  lg:grid-cols-2
                "
              >
                <article
                  className="
                    rounded-3xl
                    border
                    border-white/10
                    bg-slate-950/60
                    p-5
                  "
                >
                  <h3
                    className="
                      mb-4
                      text-lg
                      font-bold
                      text-white
                    "
                  >
                    Próximo partido
                  </h3>

                  <dl className="space-y-4">
                    <div
                      className="
                        flex
                        items-center
                        justify-between
                        gap-4
                      "
                    >
                      <dt
                        className="
                          text-slate-400
                        "
                      >
                        Rival
                      </dt>

                      <dd
                        className="
                          text-right
                          font-semibold
                          text-white
                        "
                      >
                        {prediction
                          .opponent_name ??
                          "No disponible"}
                      </dd>
                    </div>

                    <div
                      className="
                        flex
                        items-center
                        justify-between
                        gap-4
                      "
                    >
                      <dt
                        className="
                          text-slate-400
                        "
                      >
                        Condición
                      </dt>

                      <dd
                        className="
                          font-semibold
                          text-white
                        "
                      >
                        {prediction
                          .is_home ===
                        true
                          ? "Local"
                          : prediction
                                .is_home ===
                              false
                            ? "Visitante"
                            : "No disponible"}
                      </dd>
                    </div>

                    <div
                      className="
                        flex
                        items-center
                        justify-between
                        gap-4
                      "
                    >
                      <dt
                        className="
                          text-slate-400
                        "
                      >
                        Contexto
                      </dt>

                      <dd
                        className="
                          font-semibold
                          text-white
                        "
                      >
                        {prediction
                          .fixture_context_score ??
                          "—"}
                        /100
                      </dd>
                    </div>

                    <div
                      className="
                        flex
                        items-center
                        justify-between
                        gap-4
                      "
                    >
                      <dt
                        className="
                          text-slate-400
                        "
                      >
                        Ajuste del partido
                      </dt>

                      <dd
                        className="
                          font-semibold
                          text-white
                        "
                      >
                        {formatComponentScore(
                          prediction
                            .fixture_adjustment,
                        )}
                      </dd>
                    </div>
                  </dl>
                </article>

                <article
                  className="
                    rounded-3xl
                    border
                    border-white/10
                    bg-slate-950/60
                    p-5
                  "
                >
                  <h3
                    className="
                      mb-4
                      text-lg
                      font-bold
                      text-white
                    "
                  >
                    Perfil táctico
                  </h3>

                  <dl className="space-y-4">
                    <div>
                      <dt
                        className="
                          text-sm
                          text-slate-400
                        "
                      >
                        Rol principal
                      </dt>

                      <dd
                        className="
                          mt-1
                          font-semibold
                          text-white
                        "
                      >
                        {
                          role
                            .primary_role_name
                        }
                      </dd>
                    </div>

                    <div>
                      <dt
                        className="
                          text-sm
                          text-slate-400
                        "
                      >
                        Rol secundario
                      </dt>

                      <dd
                        className="
                          mt-1
                          font-semibold
                          text-white
                        "
                      >
                        {role
                          .secondary_role_name ??
                          "Sin rol secundario"}
                      </dd>
                    </div>

                    <div>
                      <dt
                        className="
                          text-sm
                          text-slate-400
                        "
                      >
                        Riesgo de tarjeta
                      </dt>

                      <dd
                        className="
                          mt-1
                          font-semibold
                          text-white
                        "
                      >
                        {formatPercentage(
                          role.card_risk,
                        )}
                      </dd>
                    </div>

                    {role
                      .clean_sheet_probability >
                    0 ? (
                      <div>
                        <dt
                          className="
                            text-sm
                            text-slate-400
                          "
                        >
                          Portería a cero
                        </dt>

                        <dd
                          className="
                            mt-1
                            font-semibold
                            text-white
                          "
                        >
                          {formatPercentage(
                            role
                              .clean_sheet_probability,
                          )}
                        </dd>
                      </div>
                    ) : null}
                  </dl>
                </article>
              </div>

              <article
                className="
                  mt-6
                  rounded-3xl
                  border
                  border-white/10
                  bg-slate-950/60
                  p-5
                "
              >
                <h3
                  className="
                    mb-4
                    text-lg
                    font-bold
                    text-white
                  "
                >
                  Análisis del entrenador
                </h3>

                {reasons.length > 0 ? (
                  <div className="space-y-3">
                    {reasons.map(
                      (
                        reason,
                        index,
                      ) => (
                        <div
                          key={`
                            ${reason}
                            -${index}
                          `}
                          className="
                            flex
                            gap-3
                            rounded-2xl
                            bg-white/5
                            p-3
                            text-sm
                            text-slate-300
                          "
                        >
                          <Sparkles
                            size={17}
                            className="
                              mt-0.5
                              shrink-0
                              text-emerald-300
                            "
                          />

                          <p>
                            {reason}
                          </p>
                        </div>
                      ),
                    )}
                  </div>
                ) : (
                  <p
                    className="
                      text-sm
                      text-slate-400
                    "
                  >
                    No hay explicaciones
                    adicionales disponibles.
                  </p>
                )}
              </article>

              {warnings.length > 0 ? (
                <article
                  className="
                    mt-6
                    rounded-3xl
                    border
                    border-amber-400/20
                    bg-amber-400/10
                    p-5
                  "
                >
                  <h3
                    className="
                      mb-4
                      flex
                      items-center
                      gap-2
                      text-lg
                      font-bold
                      text-amber-100
                    "
                  >
                    <AlertTriangle
                      size={20}
                    />

                    Advertencias
                  </h3>

                  <div className="space-y-2">
                    {warnings.map(
                      (warning) => (
                        <p
                          key={
                            warning
                          }
                          className="
                            text-sm
                            text-amber-100
                          "
                        >
                          {warning}
                        </p>
                      ),
                    )}
                  </div>
                </article>
              ) : null}
            </>
          ) : null}
        </div>
      </section>
    </div>
  );
}