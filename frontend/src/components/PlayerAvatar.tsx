import {
  useMemo,
  useState,
} from "react";

interface Props {
  name: string;
  photoUrl: string | null;
  size?: "sm" | "md" | "lg";
}

const SIZE_CLASSES = {
  sm: "h-10 w-10 text-xs",
  md: "h-14 w-14 text-sm",
  lg: "h-20 w-20 text-lg",
};

function getInitials(
  name: string,
): string {
  const words = name
    .trim()
    .split(/\s+/)
    .filter(Boolean);

  if (!words.length) {
    return "?";
  }

  if (words.length === 1) {
    return words[0]
      .slice(0, 2)
      .toUpperCase();
  }

  return (
    words[0][0] +
    words[words.length - 1][0]
  ).toUpperCase();
}

export function PlayerAvatar({
  name,
  photoUrl,
  size = "md",
}: Props) {
  const [
    imageFailed,
    setImageFailed,
  ] = useState(false);

  const initials = useMemo(
    () => getInitials(name),
    [name],
  );

  const sizeClass =
    SIZE_CLASSES[size];

  if (
    !photoUrl ||
    imageFailed
  ) {
    return (
      <div
        title={`Sin fotografía disponible para ${name}`}
        className={`
          ${sizeClass}
          flex shrink-0
          items-center justify-center
          overflow-hidden
          rounded-2xl
          border border-white/10
          bg-gradient-to-br
          from-slate-700
          to-slate-900
          font-black
          text-slate-200
          shadow-lg
        `}
      >
        {initials}
      </div>
    );
  }

  return (
    <div
      className={`
        ${sizeClass}
        shrink-0 overflow-hidden
        rounded-2xl
        border border-white/10
        bg-slate-800
        shadow-lg
      `}
    >
      <img
        src={photoUrl}
        alt={`Foto de ${name}`}
        loading="lazy"
        onError={() => {
          setImageFailed(true);
        }}
        className="
          h-full w-full
          object-cover
          object-top
        "
      />
    </div>
  );
}