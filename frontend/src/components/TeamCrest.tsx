import {
  Shield,
} from "lucide-react";
import {
  useMemo,
  useState,
} from "react";

interface Props {
  teamName: string | null;
  logoUrl: string | null;
  size?: "sm" | "md";
}

const SIZE_CLASSES = {
  sm: "h-6 w-6",
  md: "h-8 w-8",
};

function getTeamInitials(
  teamName: string | null,
): string {
  if (!teamName) {
    return "";
  }

  const words = teamName
    .trim()
    .split(/\s+/)
    .filter(Boolean);

  if (!words.length) {
    return "";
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

export function TeamCrest({
  teamName,
  logoUrl,
  size = "sm",
}: Props) {
  const [
    imageFailed,
    setImageFailed,
  ] = useState(false);

  const initials = useMemo(
    () => getTeamInitials(
      teamName,
    ),
    [teamName],
  );

  const sizeClass =
    SIZE_CLASSES[size];

  if (
    logoUrl &&
    !imageFailed
  ) {
    return (
      <img
        src={logoUrl}
        alt={
          teamName
            ? `Escudo de ${teamName}`
            : "Escudo del equipo"
        }
        loading="lazy"
        onError={() => {
          setImageFailed(true);
        }}
        className={`
          ${sizeClass}
          shrink-0 object-contain
        `}
      />
    );
  }

  return (
    <div
      title={
        teamName ??
        "Equipo sin identificar"
      }
      className={`
        ${sizeClass}
        relative flex shrink-0
        items-center justify-center
        text-slate-400
      `}
    >
      <Shield
        className="
          h-full w-full
          stroke-[1.5]
        "
      />

      {initials ? (
        <span
          className="
            absolute
            text-[7px]
            font-black
            leading-none
            text-slate-300
          "
        >
          {initials}
        </span>
      ) : null}
    </div>
  );
}