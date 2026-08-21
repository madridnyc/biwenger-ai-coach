import {
  AlertTriangle,
  BrainCircuit,
  ChevronRight,
  ShieldCheck,
  Sparkles,
  TrendingUp,
} from "lucide-react";

import { useState } from "react";

import { useProactiveCoach } from "../hooks/useProactiveCoach";

interface Props {
  leagueMemberId: number;
  onSelectPlayer: (
    playerId: number,
  ) => void;
}

function priorityColor(
  priority: string,
) {
  switch (
    priority.toLowerCase()
  ) {
    case "critical":
      return "bg-red-500";

    case "high":
      return "bg-orange-500";

    case "medium":
      return "bg-yellow-500";

    default:
      return "bg-emerald-500";
  }
}

export function ProactiveCoachBrief({
  leagueMemberId,
  onSelectPlayer,
}: Props) {
  const {
    data,
    isLoading,
    isError,
  } =
    useProactiveCoach(
      leagueMemberId,
    );

  const [
    expanded,
    setExpanded,
  ] = useState(false);

  if (isLoading) {
    return (
      <section
        className="
          rounded-3xl
          border border-white/10
          bg-slate-900
          p-6
        "
      >
        Cargando AI Coach...
      </section>
    );
  }

  if (
    isError ||
    !data
  ) {
    return (
      <section
        className="
          rounded-3xl
          border border-red-500/30
          bg-red-500/10
          p-6
        "
      >
        No se pudo cargar el resumen del entrenador.
      </section>
    );
  }

  return (
    <section
      className="
        rounded-3xl
        border border-emerald-500/20
        bg-gradient-to-br
        from-slate-900
        to-slate-950
        p-6
      "
    >
      <div className="flex items-center gap-3">

        <div
          className="
            rounded-2xl
            bg-emerald-500/15
            p-3
          "
        >
          <BrainCircuit
            className="
              h-7
              w-7
              text-emerald-400
            "
          />
        </div>

        <div>

          <p
            className="
              text-xs
              uppercase
              tracking-[0.25em]
              text-emerald-400
            "
          >
            AI Coach
          </p>

          <h2
            className="
              text-2xl
              font-black
              text-white
            "
          >
            Plan del día
          </h2>

        </div>

      </div>

      <div className="mt-6">

        <h3
          className="
            text-xl
            font-bold
            text-white
          "
        >
          {data.headline}
        </h3>

        <p
          className="
            mt-3
            leading-7
            text-slate-300
          "
        >
          {data.summary}
        </p>

      </div>

      {data.primary_action && (

        <div
          className="
            mt-6
            rounded-2xl
            border border-white/10
            bg-white/5
            p-5
          "
        >

          <div
            className="
              flex
              items-center
              justify-between
            "
          >

            <div>

              <h3
                className="
                  text-lg
                  font-bold
                  text-white
                "
              >
                {data.primary_action.title}
              </h3>

              <p
                className="
                  mt-2
                  text-slate-300
                "
              >
                {
                  data.primary_action
                    .recommendation
                }
              </p>

            </div>

            <span
              className={`
                rounded-full
                px-3
                py-1
                text-xs
                font-bold
                text-white
                ${priorityColor(
                  data.primary_action
                    .priority,
                )}
              `}
            >
              {
                data.primary_action
                  .priority
              }
            </span>

          </div>

          <div
            className="
              mt-5
              grid
              gap-4
              md:grid-cols-3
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
                <ShieldCheck
                  size={18}
                />
                Confianza
              </div>

              <p
                className="
                  mt-2
                  text-2xl
                  font-black
                  text-emerald-400
                "
              >
                {Math.round(
                  data
                    .primary_action
                    .confidence *
                    100,
                )}
                %
              </p>

            </div>

            <div>

              <div
                className="
                  flex
                  items-center
                  gap-2
                "
              >
                <TrendingUp
                  size={18}
                />
                Impacto
              </div>

              <p
                className="
                  mt-2
                  text-2xl
                  font-black
                  text-emerald-400
                "
              >
                +
                {
                  data
                    .primary_action
                    .expected_impact
                }
              </p>

            </div>

            <div>

              <div
                className="
                  flex
                  items-center
                  gap-2
                "
              >
                <Sparkles
                  size={18}
                />
                Herramientas
              </div>

              <p
                className="
                  mt-2
                  text-sm
                  text-slate-300
                "
              >
                {data.tools_used.join(
                  ", ",
                )}
              </p>

            </div>

          </div>

          <button
            className="
              mt-6
              flex
              items-center
              gap-2
              text-emerald-400
            "
            onClick={() =>
              setExpanded(
                !expanded,
              )
            }
          >
            <ChevronRight
              size={18}
            />

            {expanded
              ? "Ocultar acciones"
              : "Ver todas las acciones"}
          </button>

          {expanded && (

            <div className="mt-5 space-y-4">

              {data.actions.map(
                (
                  action,
                  index,
                ) => (

                  <div
                    key={index}
                    className="
                      rounded-2xl
                      border
                      border-white/10
                      p-4
                    "
                  >

                    <h4
                      className="
                        font-bold
                        text-white
                      "
                    >
                      {
                        action.title
                      }
                    </h4>

                    <p
                      className="
                        mt-2
                        text-slate-300
                      "
                    >
                      {
                        action.explanation
                      }
                    </p>

                    <div
                      className="
                        mt-4
                        flex
                        flex-wrap
                        gap-2
                      "
                    >

                      {action.player_ids.map(
                        (
                          playerId,
                        ) => (

                          <button
                            key={
                              playerId
                            }
                            onClick={() =>
                              onSelectPlayer(
                                playerId,
                              )
                            }
                            className="
                              rounded-full
                              bg-emerald-500/20
                              px-3
                              py-1
                              text-xs
                              text-emerald-300
                            "
                          >
                            Jugador #
                            {
                              playerId
                            }
                          </button>

                        ),
                      )}

                    </div>

                  </div>

                ),
              )}

            </div>

          )}

        </div>

      )}

      {data.warnings.length >
        0 && (

        <div
          className="
            mt-6
            rounded-2xl
            border
            border-yellow-500/30
            bg-yellow-500/10
            p-4
          "
        >

          <div
            className="
              mb-3
              flex
              items-center
              gap-2
            "
          >
            <AlertTriangle
              size={18}
            />
            Advertencias
          </div>

          {data.warnings.map(
            (
              warning,
            ) => (

              <p
                key={warning}
                className="
                  mt-2
                  text-sm
                "
              >
                {warning}
              </p>

            ),
          )}

        </div>

      )}

    </section>
  );
}