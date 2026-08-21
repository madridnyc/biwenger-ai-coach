interface Props {
  probability: number;
  size?: "sm" | "md";
  variant?: "circle" | "pill";
}

const SIZE_CLASSES = {
  circle: {
    sm: "h-9 w-9 text-[10px]",
    md: "h-11 w-11 text-xs",
  },
  pill: {
    sm: "h-8 min-w-[46px] px-2 text-[11px]",
    md: "h-9 min-w-[54px] px-2.5 text-xs",
  },
};

function normalizeProbability(
  probability: number,
): number | null {
  if (
    !Number.isFinite(probability) ||
    probability <= 0
  ) {
    return null;
  }

  const normalized =
    probability <= 1
      ? probability * 100
      : probability;

  return Math.max(
    0,
    Math.min(
      100,
      Math.round(normalized),
    ),
  );
}

function getProbabilityClasses(
  percentage: number | null,
): string {
  if (percentage === null) {
    return `
      border-slate-600
      bg-slate-700/90
      text-slate-300
    `;
  }

  if (percentage >= 90) {
    return `
      border-emerald-300
      bg-emerald-700/95
      text-emerald-50
    `;
  }

  if (percentage >= 75) {
    return `
      border-emerald-400
      bg-emerald-800/95
      text-emerald-50
    `;
  }

  if (percentage >= 50) {
    return `
      border-amber-400
      bg-amber-700/95
      text-amber-50
    `;
  }

  if (percentage >= 25) {
    return `
      border-orange-400
      bg-orange-700/95
      text-orange-50
    `;
  }

  return `
    border-red-400
    bg-red-800/95
    text-red-50
  `;
}

export function StartingProbability({
  probability,
  size = "sm",
  variant = "circle",
}: Props) {
  const percentage =
    normalizeProbability(
      probability,
    );

  const label =
    percentage === null
      ? "Probabilidad de titularidad no disponible"
      : `Probabilidad de titularidad: ${percentage} %`;

  const roundedClasses =
    variant === "pill"
      ? "rounded-full"
      : "rounded-full";

  const sizeClasses =
    SIZE_CLASSES[variant][size];

  return (
    <div
      title={label}
      aria-label={label}
      className={`
        ${sizeClasses}
        ${roundedClasses}
        ${getProbabilityClasses(
          percentage,
        )}
        inline-flex shrink-0
        items-center justify-center
        border-2
        font-black
        shadow-lg
      `}
    >
      {percentage === null
        ? "—"
        : `${percentage}%`}
    </div>
  );
}