import {
  useState,
  type FormEvent,
} from "react";
import {
  useMutation,
  useQuery,
  useQueryClient,
} from "@tanstack/react-query";
import {
  Bot,
  CheckCircle2,
  Link2,
  PlugZap,
  Send,
  ShieldCheck,
} from "lucide-react";

import {
  connectBiwenger,
  disconnectIntegration,
  getApiErrorMessage,
  getIntegrations,
} from "../api/client";


interface IntegrationsPanelProps {
  onBiwengerConnected: () => Promise<void>;
  onBiwengerDisconnected: () => void;
}


const CONNECTOR_ICONS = {
  biwenger: ShieldCheck,
  openai: Bot,
  telegram: Send,
  laliga_fantasy: PlugZap,
};


export function IntegrationsPanel({
  onBiwengerConnected,
  onBiwengerDisconnected,
}: IntegrationsPanelProps) {
  const queryClient = useQueryClient();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [leagueId, setLeagueId] = useState("");
  const [showForm, setShowForm] = useState(false);
  const [message, setMessage] = useState<string | null>(null);

  const integrationsQuery = useQuery({
    queryKey: ["integrations"],
    queryFn: getIntegrations,
  });

  const biwenger = integrationsQuery.data?.find(
    (integration) => integration.provider === "biwenger",
  );

  const connectMutation = useMutation({
    mutationFn: async () =>
      connectBiwenger(
        email,
        password,
        leagueId ? Number(leagueId) : undefined,
      ),
    onSuccess: async (result) => {
      setPassword("");
      setShowForm(false);
      setMessage(result.message);
      await queryClient.invalidateQueries({
        queryKey: ["integrations"],
      });
      await onBiwengerConnected();
    },
  });

  const disconnectMutation = useMutation({
    mutationFn: () => disconnectIntegration("biwenger"),
    onSuccess: async () => {
      setMessage("Cuenta de Biwenger desconectada.");
      onBiwengerDisconnected();
      await queryClient.invalidateQueries({
        queryKey: ["integrations"],
      });
    },
  });

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setMessage(null);
    connectMutation.mutate();
  }

  const formVisible = showForm || biwenger?.connected !== true;

  return (
    <section className="mb-8 rounded-3xl border border-white/10 bg-slate-950/70 p-5 shadow-xl backdrop-blur sm:p-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
        <div>
          <div className="mb-2 flex items-center gap-2 text-sm font-bold text-emerald-300">
            <Link2 size={17} />
            Conexiones externas
          </div>
          <h2 className="text-xl font-black text-white">
            Biwenger operativo y conectores preparados
          </h2>
          <p className="mt-1 text-sm text-slate-400">
            Las credenciales de cada usuario se guardan cifradas y separadas.
          </p>
        </div>

        {biwenger?.connected ? (
          <div className="flex gap-2">
            <button
              type="button"
              onClick={() => setShowForm((value) => !value)}
              className="rounded-xl border border-white/10 px-3 py-2 text-sm font-bold text-slate-300 transition hover:bg-white/5 hover:text-white"
            >
              Reconectar
            </button>
            <button
              type="button"
              disabled={disconnectMutation.isPending}
              onClick={() => disconnectMutation.mutate()}
              className="rounded-xl border border-red-400/20 px-3 py-2 text-sm font-bold text-red-300 transition hover:bg-red-500/10 disabled:opacity-60"
            >
              Desconectar
            </button>
          </div>
        ) : null}
      </div>

      <div className="mt-5 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {integrationsQuery.data?.map((integration) => {
          const Icon = CONNECTOR_ICONS[integration.provider];
          const ready = integration.connected || integration.configured;
          return (
            <div
              key={integration.provider}
              title={integration.message}
              className="rounded-2xl border border-white/10 bg-white/5 p-3"
            >
              <div className="flex items-center justify-between gap-2">
                <div className="flex items-center gap-2 font-bold text-white">
                  <Icon size={17} />
                  {integration.display_name}
                </div>
                <span
                  className={`h-2.5 w-2.5 rounded-full ${
                    ready ? "bg-emerald-400" : "bg-amber-400"
                  }`}
                />
              </div>
              <p className="mt-2 text-xs leading-5 text-slate-400">
                {integration.connected
                  ? "Conectado"
                  : integration.operational
                    ? "Disponible"
                    : "Preparado"}
              </p>
            </div>
          );
        })}
      </div>

      {formVisible ? (
        <form
          onSubmit={handleSubmit}
          className="mt-5 grid gap-3 rounded-2xl border border-emerald-400/15 bg-emerald-400/5 p-4 md:grid-cols-[1fr_1fr_0.6fr_auto] md:items-end"
        >
          <label className="block">
            <span className="mb-1.5 block text-xs font-bold uppercase tracking-wide text-slate-400">
              Correo de Biwenger
            </span>
            <input
              type="email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              required
              autoComplete="email"
              className="w-full rounded-xl border border-white/10 bg-slate-950/70 px-3 py-2.5 text-sm text-white outline-none focus:border-emerald-400/50"
            />
          </label>
          <label className="block">
            <span className="mb-1.5 block text-xs font-bold uppercase tracking-wide text-slate-400">
              Contraseña de Biwenger
            </span>
            <input
              type="password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              required
              autoComplete="current-password"
              className="w-full rounded-xl border border-white/10 bg-slate-950/70 px-3 py-2.5 text-sm text-white outline-none focus:border-emerald-400/50"
            />
          </label>
          <label className="block">
            <span className="mb-1.5 block text-xs font-bold uppercase tracking-wide text-slate-400">
              ID de liga (opcional)
            </span>
            <input
              type="number"
              min={1}
              value={leagueId}
              onChange={(event) => setLeagueId(event.target.value)}
              className="w-full rounded-xl border border-white/10 bg-slate-950/70 px-3 py-2.5 text-sm text-white outline-none focus:border-emerald-400/50"
            />
          </label>
          <button
            type="submit"
            disabled={connectMutation.isPending}
            className="inline-flex items-center justify-center gap-2 rounded-xl bg-emerald-400 px-4 py-2.5 text-sm font-black text-slate-950 transition hover:bg-emerald-300 disabled:opacity-60"
          >
            <CheckCircle2 size={17} />
            {connectMutation.isPending ? "Validando..." : "Conectar"}
          </button>
        </form>
      ) : null}

      {connectMutation.isError ? (
        <div className="mt-4 rounded-xl border border-red-400/20 bg-red-500/10 p-3 text-sm text-red-200">
          {getApiErrorMessage(
            connectMutation.error,
            "No se pudo conectar Biwenger.",
          )}
        </div>
      ) : null}

      {message ? (
        <div className="mt-4 rounded-xl border border-emerald-400/20 bg-emerald-400/10 p-3 text-sm text-emerald-200">
          {message}
        </div>
      ) : null}
    </section>
  );
}
