import {
  useEffect,
  useRef,
  useState,
} from "react";

import {
  Bot,
  ChevronRight,
  LoaderCircle,
  Maximize2,
  MessageCircle,
  Minimize2,
  Send,
  Sparkles,
  UserRound,
  X,
} from "lucide-react";

import { useAICoach } from "../hooks/useAICoach";

import type {
  AICoachSuggestion,
  ChatMessage,
} from "../types/aiCoach";

interface AICoachChatProps {
  leagueMemberId: number;

  onSelectPlayer: (
    playerId: number,
  ) => void;
}

const INITIAL_SUGGESTIONS: AICoachSuggestion[] = [
  {
    label: "Plan del día",
    message: "¿Qué debería hacer hoy?",
  },
  {
    label: "Once recomendado",
    message: "¿Cuál es mi once recomendado?",
  },
  {
    label: "Mejor fichaje",
    message: "¿Cuál es el mejor fichaje?",
  },
  {
    label: "Riesgos",
    message: "¿Qué riesgos tiene mi plantilla?",
  },
];

function createMessageId(): string {
  if (
    typeof crypto !== "undefined"
    && typeof crypto.randomUUID === "function"
  ) {
    return crypto.randomUUID();
  }

  return `${Date.now()}-${Math.random()}`;
}

function createWelcomeMessage(): ChatMessage {
  return {
    id: createMessageId(),
    role: "assistant",
    content:
      "Hola. Ya estoy preparado para analizar tu plantilla, "
      + "el once, el capitán, el goleador, el mercado, "
      + "las ventas y los principales riesgos.",
    createdAt: new Date().toISOString(),
    suggestions: INITIAL_SUGGESTIONS,
  };
}

function formatConfidence(
  confidence: number | undefined,
): string | null {
  if (confidence === undefined) {
    return null;
  }

  return `${Math.round(
    confidence * 100,
  )} %`;
}

function AssistantMessage({
  message,
  onSelectPlayer,
  onSuggestion,
}: {
  message: ChatMessage;

  onSelectPlayer: (
    playerId: number,
  ) => void;

  onSuggestion: (
    suggestion: AICoachSuggestion,
  ) => void;
}) {
  const confidenceLabel =
    formatConfidence(
      message.confidence,
    );

  return (
    <div className="flex items-start gap-3">
      <div
        className="
          mt-1 flex h-8 w-8 shrink-0
          items-center justify-center
          rounded-xl
          bg-emerald-400/10
          text-emerald-300
        "
      >
        <Bot size={17} />
      </div>

      <div className="min-w-0 flex-1">
        <div
          className={`
            rounded-2xl rounded-tl-md
            border p-4
            ${
              message.isError
                ? `
                  border-red-400/20
                  bg-red-500/10
                  text-red-100
                `
                : `
                  border-white/10
                  bg-white/5
                  text-slate-100
                `
            }
          `}
        >
          <p className="whitespace-pre-wrap text-sm leading-6">
            {message.content}
          </p>

          {message.intent
            || confidenceLabel ? (
            <div
              className="
                mt-4 flex flex-wrap
                items-center gap-2
              "
            >
              {message.intent ? (
                <span
                  className="
                    rounded-full
                    bg-sky-400/10
                    px-2.5 py-1
                    text-xs
                    text-sky-300
                  "
                >
                  {message.intent}
                </span>
              ) : null}

              {confidenceLabel ? (
                <span
                  className="
                    rounded-full
                    bg-emerald-400/10
                    px-2.5 py-1
                    text-xs
                    text-emerald-300
                  "
                >
                  Confianza{" "}
                  {confidenceLabel}
                </span>
              ) : null}
            </div>
          ) : null}

          {message.warnings?.length ? (
            <div className="mt-4 space-y-2">
              {message.warnings.map(
                (warning) => (
                  <div
                    key={warning}
                    className="
                      rounded-xl
                      border
                      border-amber-400/20
                      bg-amber-400/10
                      px-3 py-2
                      text-xs
                      text-amber-100
                    "
                  >
                    {warning}
                  </div>
                ),
              )}
            </div>
          ) : null}

          {message.relatedPlayers?.length ? (
            <div className="mt-4">
              <p
                className="
                  mb-2 text-xs
                  font-semibold uppercase
                  tracking-wide
                  text-slate-500
                "
              >
                Jugadores relacionados
              </p>

              <div className="flex flex-wrap gap-2">
                {message.relatedPlayers.map(
                  (player) => (
                    <button
                      key={
                        player.player_id
                      }
                      type="button"
                      onClick={() => {
                        onSelectPlayer(
                          player.player_id,
                        );
                      }}
                      className="
                        inline-flex
                        items-center gap-1
                        rounded-xl
                        border
                        border-emerald-400/20
                        bg-emerald-400/10
                        px-3 py-2
                        text-xs
                        font-semibold
                        text-emerald-300
                        transition
                        hover:bg-emerald-400/20
                      "
                    >
                      {
                        player.player_name
                      }

                      <ChevronRight
                        size={14}
                      />
                    </button>
                  ),
                )}
              </div>
            </div>
          ) : null}
        </div>

        {message.suggestions?.length ? (
          <div className="mt-3 flex flex-wrap gap-2">
            {message.suggestions.map(
              (suggestion) => (
                <button
                  key={`${message.id}-${suggestion.message}`}
                  type="button"
                  onClick={() => {
                    onSuggestion(
                      suggestion,
                    );
                  }}
                  className="
                    rounded-xl
                    border border-white/10
                    bg-slate-900/80
                    px-3 py-2
                    text-left
                    text-xs
                    text-slate-300
                    transition
                    hover:border-emerald-400/30
                    hover:text-emerald-300
                  "
                >
                  {
                    suggestion.label
                  }
                </button>
              ),
            )}
          </div>
        ) : null}
      </div>
    </div>
  );
}

function UserMessage({
  message,
}: {
  message: ChatMessage;
}) {
  return (
    <div className="flex justify-end">
      <div
        className="
          flex max-w-[85%]
          items-start gap-3
        "
      >
        <div
          className="
            rounded-2xl
            rounded-tr-md
            bg-emerald-400
            px-4 py-3
            text-sm
            leading-6
            text-slate-950
          "
        >
          <p className="whitespace-pre-wrap">
            {message.content}
          </p>
        </div>

        <div
          className="
            mt-1 flex h-8 w-8
            shrink-0
            items-center
            justify-center
            rounded-xl
            bg-white/10
            text-slate-300
          "
        >
          <UserRound size={16} />
        </div>
      </div>
    </div>
  );
}

function ThinkingMessage() {
  return (
    <div className="flex items-start gap-3">
      <div
        className="
          mt-1 flex h-8 w-8
          shrink-0 items-center
          justify-center
          rounded-xl
          bg-emerald-400/10
          text-emerald-300
        "
      >
        <LoaderCircle
          size={17}
          className="animate-spin"
        />
      </div>

      <div
        className="
          rounded-2xl rounded-tl-md
          border border-white/10
          bg-white/5
          px-4 py-3
          text-sm
          text-slate-300
        "
      >
        Analizando plantilla y mercado...
      </div>
    </div>
  );
}

export function AICoachChat({
  leagueMemberId,
  onSelectPlayer,
}: AICoachChatProps) {
  const coach = useAICoach();

  const scrollContainerRef =
    useRef<HTMLDivElement | null>(
      null,
    );

  const textareaRef =
    useRef<HTMLTextAreaElement | null>(
      null,
    );

  const [
    opened,
    setOpened,
  ] = useState(false);

  const [
    expanded,
    setExpanded,
  ] = useState(false);

  const [
    input,
    setInput,
  ] = useState("");

  const [
    messages,
    setMessages,
  ] = useState<ChatMessage[]>(
    () => [
      createWelcomeMessage(),
    ],
  );

  useEffect(() => {
    if (!opened) {
      return;
    }

    const container =
      scrollContainerRef.current;

    if (!container) {
      return;
    }

    container.scrollTo({
      top: container.scrollHeight,
      behavior: "smooth",
    });
  }, [
    messages,
    coach.isPending,
    opened,
  ]);

  useEffect(() => {
    if (
      opened
      && textareaRef.current
    ) {
      textareaRef.current.focus();
    }
  }, [opened]);

  async function sendMessage(
    rawMessage?: string,
  ) {
    const question = (
      rawMessage ?? input
    ).trim();

    if (
      !question
      || coach.isPending
    ) {
      return;
    }

    const userMessage: ChatMessage = {
      id: createMessageId(),
      role: "user",
      content: question,
      createdAt:
        new Date().toISOString(),
    };

    setMessages((previous) => [
      ...previous,
      userMessage,
    ]);

    setInput("");

    try {
      const response =
        await coach.mutateAsync({
          leagueMemberId,
          message: question,
        });

      const assistantMessage: ChatMessage = {
        id: createMessageId(),
        role: "assistant",
        content:
          response.message,
        createdAt:
          response.generated_at,
        intent:
          response.intent,
        confidence:
          response.confidence,
        relatedPlayerIds:
          response.related_player_ids,
        relatedPlayers:
          response.related_players,
        suggestions:
          response.suggestions,
        warnings:
          response.warnings,
      };

      setMessages((previous) => [
        ...previous,
        assistantMessage,
      ]);
    } catch {
      const errorMessage: ChatMessage = {
        id: createMessageId(),
        role: "assistant",
        content:
          "No he podido completar el análisis. "
          + "Comprueba que FastAPI está iniciado "
          + "y vuelve a intentarlo.",
        createdAt:
          new Date().toISOString(),
        isError: true,
        suggestions:
          INITIAL_SUGGESTIONS,
      };

      setMessages((previous) => [
        ...previous,
        errorMessage,
      ]);
    }
  }

  function handleSuggestion(
    suggestion: AICoachSuggestion,
  ) {
    void sendMessage(
      suggestion.message,
    );
  }

  function handleKeyDown(
    event:
      React.KeyboardEvent<HTMLTextAreaElement>,
  ) {
    if (
      event.key === "Enter"
      && !event.shiftKey
    ) {
      event.preventDefault();

      void sendMessage();
    }
  }

  function resetConversation() {
    setMessages([
      createWelcomeMessage(),
    ]);

    setInput("");
  }

  return (
    <>
      {!opened ? (
        <button
          type="button"
          onClick={() => {
            setOpened(true);
          }}
          aria-label="Abrir AI Coach"
          className="
            fixed bottom-6 right-6
            z-50 inline-flex
            items-center gap-3
            rounded-full
            border
            border-emerald-300/30
            bg-emerald-400
            px-5 py-4
            font-bold
            text-slate-950
            shadow-2xl
            transition
            hover:scale-[1.03]
            hover:bg-emerald-300
          "
        >
          <MessageCircle size={22} />

          <span className="hidden sm:inline">
            AI Coach
          </span>
        </button>
      ) : (
        <section
          className={`
            fixed z-50 flex
            flex-col overflow-hidden
            border border-white/10
            bg-slate-950
            shadow-2xl
            transition-all
            ${
              expanded
                ? `
                  inset-4 rounded-3xl
                  sm:inset-8
                `
                : `
                  bottom-3 right-3
                  h-[calc(100vh-1.5rem)]
                  w-[calc(100vw-1.5rem)]
                  rounded-3xl
                  sm:bottom-6
                  sm:right-6
                  sm:h-[680px]
                  sm:w-[440px]
                `
            }
          `}
        >
          <header
            className="
              flex items-center
              justify-between gap-4
              border-b
              border-white/10
              bg-slate-950/95
              px-4 py-3
            "
          >
            <div
              className="
                flex min-w-0
                items-center gap-3
              "
            >
              <div
                className="
                  flex h-10 w-10
                  shrink-0 items-center
                  justify-center
                  rounded-2xl
                  bg-emerald-400/10
                  text-emerald-300
                "
              >
                <Sparkles size={20} />
              </div>

              <div className="min-w-0">
                <h2 className="font-black text-white">
                  AI Coach
                </h2>

                <p
                  className="
                    truncate text-xs
                    text-slate-400
                  "
                >
                  Analiza tu plantilla en tiempo real
                </p>
              </div>
            </div>

            <div className="flex items-center gap-1">
              <button
                type="button"
                onClick={() => {
                  setExpanded(
                    (current) => !current,
                  );
                }}
                aria-label={
                  expanded
                    ? "Reducir chat"
                    : "Ampliar chat"
                }
                className="
                  rounded-xl p-2
                  text-slate-400
                  transition
                  hover:bg-white/5
                  hover:text-white
                "
              >
                {expanded ? (
                  <Minimize2 size={19} />
                ) : (
                  <Maximize2 size={19} />
                )}
              </button>

              <button
                type="button"
                onClick={() => {
                  setOpened(false);
                }}
                aria-label="Cerrar AI Coach"
                className="
                  rounded-xl p-2
                  text-slate-400
                  transition
                  hover:bg-white/5
                  hover:text-white
                "
              >
                <X size={20} />
              </button>
            </div>
          </header>

          <div
            ref={scrollContainerRef}
            className="
              flex-1 space-y-5
              overflow-y-auto
              p-4 sm:p-5
            "
          >
            {messages.map(
              (message) => {
                if (
                  message.role === "user"
                ) {
                  return (
                    <UserMessage
                      key={
                        message.id
                      }
                      message={
                        message
                      }
                    />
                  );
                }

                return (
                  <AssistantMessage
                    key={
                      message.id
                    }
                    message={
                      message
                    }
                    onSelectPlayer={
                      onSelectPlayer
                    }
                    onSuggestion={
                      handleSuggestion
                    }
                  />
                );
              },
            )}

            {coach.isPending ? (
              <ThinkingMessage />
            ) : null}
          </div>

          <footer
            className="
              border-t
              border-white/10
              bg-slate-950/95
              p-4
            "
          >
            <div
              className="
                flex items-end gap-2
                rounded-2xl
                border border-white/10
                bg-white/5 p-2
                focus-within:
                border-emerald-400/40
              "
            >
              <textarea
                ref={textareaRef}
                value={input}
                rows={1}
                disabled={
                  coach.isPending
                }
                onChange={(event) => {
                  setInput(
                    event.target.value,
                  );
                }}
                onKeyDown={
                  handleKeyDown
                }
                placeholder="Pregunta al entrenador..."
                className="
                  max-h-32
                  min-h-11
                  flex-1 resize-none
                  bg-transparent
                  px-3 py-3
                  text-sm text-white
                  outline-none
                  placeholder:
                  text-slate-500
                  disabled:opacity-60
                "
              />

              <button
                type="button"
                onClick={() => {
                  void sendMessage();
                }}
                disabled={
                  !input.trim()
                  || coach.isPending
                }
                aria-label="Enviar pregunta"
                className="
                  flex h-11 w-11
                  shrink-0 items-center
                  justify-center
                  rounded-xl
                  bg-emerald-400
                  text-slate-950
                  transition
                  hover:bg-emerald-300
                  disabled:
                  cursor-not-allowed
                  disabled:opacity-40
                "
              >
                {coach.isPending ? (
                  <LoaderCircle
                    size={18}
                    className="animate-spin"
                  />
                ) : (
                  <Send size={18} />
                )}
              </button>
            </div>

            <div
              className="
                mt-2 flex
                items-center
                justify-between
                gap-4
              "
            >
              <p className="text-[11px] text-slate-600">
                Enter para enviar · Shift + Enter para nueva línea
              </p>

              {messages.length > 1 ? (
                <button
                  type="button"
                  onClick={
                    resetConversation
                  }
                  className="
                    text-[11px]
                    text-slate-500
                    transition
                    hover:text-slate-300
                  "
                >
                  Nueva conversación
                </button>
              ) : null}
            </div>
          </footer>
        </section>
      )}
    </>
  );
}