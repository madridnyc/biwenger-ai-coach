interface Props {
  score: number;
  grade?: string | null;
  size?: "sm" | "md";
}

const SIZE_CLASSES = {
  sm: {
    container: "h-12 w-12",
    score: "text-base",
    grade: "text-[8px]",
  },
  md: {
    container: "h-16 w-16",
    score: "text-xl",
    grade: "text-[9px]",
  },
};

function getScoreClasses(
  score: number,
): string {
  if (score >= 35) {
    return `
      border-emerald-300
      bg-emerald-400/20
      text-emerald-200
    `;
  }

  if (score >= 30) {
    return `
      border-green-400
      bg-green-400/15
      text-green-200
    `;
  }

  if (score >= 25) {
    return `
      border-sky-400
      bg-sky-400/15
      text-sky-200
    `;
  }

  if (score >= 20) {
    return `
      border-amber-400
      bg-amber-400/15
      text-amber-200
    `;
  }

  return `
    border-red-400
    bg-red-400/15
    text-red-200
  `;
}

export function PlayerScoreBadge({
  score,
  grade,
  size = "md",
}: Props) {
  const sizes = SIZE_CLASSES[size];

  return (
    <div
      title={`${score} puntos Biwenger`}
      aria-label={`${score} puntos Biwenger`}
      className={`
        ${sizes.container}
        ${getScoreClasses(score)}
        relative flex shrink-0
        flex-col items-center
        justify-center
        rounded-full
        border-2
        shadow-lg
      `}
    >
      <span
        className={`
          ${sizes.score}
          font-black leading-none
        `}
      >
        {score}
      </span>

      {grade ? (
        <span
          className={`
            ${sizes.grade}
            mt-0.5 font-bold
            uppercase tracking-wider
            opacity-80
          `}
        >
          {grade}
        </span>
      ) : null}
    </div>
  );
}