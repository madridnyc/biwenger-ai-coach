import {
  useState,
  type FormEvent,
} from "react";
import {
  LockKeyhole,
  Sparkles,
  UserPlus,
} from "lucide-react";

import {
  getApiErrorMessage,
  login,
  register,
} from "../api/client";


interface AuthScreenProps {
  onAuthenticated: (token: string) => void;
}


export function AuthScreen({
  onAuthenticated,
}: AuthScreenProps) {
  const [mode, setMode] = useState<
    "login" | "register"
  >("login");
  const [username, setUsername] =
    useState("");
  const [email, setEmail] =
    useState("");
  const [password, setPassword] =
    useState("");
  const [isSubmitting, setIsSubmitting] =
    useState(false);
  const [errorMessage, setErrorMessage] =
    useState<string | null>(null);

  async function handleSubmit(
    event: FormEvent<HTMLFormElement>,
  ) {
    event.preventDefault();
    setIsSubmitting(true);
    setErrorMessage(null);

    try {
      if (mode === "register") {
        await register(
          username,
          email,
          password,
        );
      }
      const token = await login(
        email,
        password,
      );
      onAuthenticated(token);
    } catch (error) {
      setErrorMessage(
        getApiErrorMessage(
          error,
          "No se pudo completar el acceso.",
        ),
      );
    } finally {
      setIsSubmitting(false);
    }
  }

  function changeMode(
    nextMode: "login" | "register",
  ) {
    setMode(nextMode);
    setErrorMessage(null);
  }

  return (
    <main className="min-h-screen px-4 py-10 sm:px-6">
      <div className="mx-auto grid min-h-[calc(100vh-5rem)] max-w-6xl items-center gap-10 lg:grid-cols-[1.1fr_0.9fr]">
        <section className="hidden lg:block">
          <div className="mb-5 inline-flex items-center gap-2 rounded-full border border-emerald-400/20 bg-emerald-400/10 px-4 py-2 text-sm font-semibold text-emerald-300">
            <Sparkles size={17} />
            Entrenador inteligente multiusuario
          </div>
          <h1 className="max-w-2xl text-5xl font-black tracking-tight text-white xl:text-6xl">
            Convierte los datos de tu liga en decisiones mejores.
          </h1>
          <p className="mt-6 max-w-xl text-lg leading-8 text-slate-300">
            Conecta Biwenger, analiza tu plantilla y recibe un plan diario con once, capitán, goleador y movimientos de mercado.
          </p>
        </section>

        <section className="rounded-3xl border border-white/10 bg-slate-950/80 p-6 shadow-2xl backdrop-blur sm:p-9">
          <div className="mb-8">
            <div className="mb-4 inline-flex h-12 w-12 items-center justify-center rounded-2xl bg-emerald-400 text-slate-950">
              {mode === "login" ? (
                <LockKeyhole size={23} />
              ) : (
                <UserPlus size={23} />
              )}
            </div>
            <h2 className="text-3xl font-black text-white">
              {mode === "login"
                ? "Accede a tu entrenador"
                : "Crea tu cuenta"}
            </h2>
            <p className="mt-2 text-slate-400">
              Cada usuario mantiene sus ligas y conexiones separadas.
            </p>
          </div>

          <div className="mb-6 grid grid-cols-2 rounded-2xl bg-white/5 p-1">
            <button
              type="button"
              onClick={() => changeMode("login")}
              className={`rounded-xl px-4 py-2.5 text-sm font-bold transition ${
                mode === "login"
                  ? "bg-white text-slate-950"
                  : "text-slate-400 hover:text-white"
              }`}
            >
              Iniciar sesión
            </button>
            <button
              type="button"
              onClick={() => changeMode("register")}
              className={`rounded-xl px-4 py-2.5 text-sm font-bold transition ${
                mode === "register"
                  ? "bg-white text-slate-950"
                  : "text-slate-400 hover:text-white"
              }`}
            >
              Registrarse
            </button>
          </div>

          <form onSubmit={handleSubmit} className="space-y-5">
            {mode === "register" ? (
              <label className="block">
                <span className="mb-2 block text-sm font-semibold text-slate-300">
                  Nombre de usuario
                </span>
                <input
                  value={username}
                  onChange={(event) => setUsername(event.target.value)}
                  minLength={3}
                  maxLength={100}
                  required
                  autoComplete="username"
                  className="w-full rounded-2xl border border-white/10 bg-white/5 px-4 py-3 text-white outline-none transition placeholder:text-slate-600 focus:border-emerald-400/60 focus:ring-2 focus:ring-emerald-400/10"
                  placeholder="Tu nombre"
                />
              </label>
            ) : null}

            <label className="block">
              <span className="mb-2 block text-sm font-semibold text-slate-300">
                Correo electrónico
              </span>
              <input
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                type="email"
                required
                autoComplete="email"
                className="w-full rounded-2xl border border-white/10 bg-white/5 px-4 py-3 text-white outline-none transition placeholder:text-slate-600 focus:border-emerald-400/60 focus:ring-2 focus:ring-emerald-400/10"
                placeholder="tu@email.com"
              />
            </label>

            <label className="block">
              <span className="mb-2 block text-sm font-semibold text-slate-300">
                Contraseña
              </span>
              <input
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                type="password"
                minLength={8}
                maxLength={128}
                required
                autoComplete={
                  mode === "login"
                    ? "current-password"
                    : "new-password"
                }
                className="w-full rounded-2xl border border-white/10 bg-white/5 px-4 py-3 text-white outline-none transition placeholder:text-slate-600 focus:border-emerald-400/60 focus:ring-2 focus:ring-emerald-400/10"
                placeholder="Mínimo 8 caracteres"
              />
            </label>

            {errorMessage ? (
              <div className="rounded-2xl border border-red-400/30 bg-red-500/10 p-4 text-sm text-red-200">
                {errorMessage}
              </div>
            ) : null}

            <button
              type="submit"
              disabled={isSubmitting}
              className="inline-flex w-full items-center justify-center rounded-2xl bg-emerald-400 px-5 py-3.5 font-black text-slate-950 transition hover:bg-emerald-300 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {isSubmitting
                ? "Procesando..."
                : mode === "login"
                  ? "Entrar"
                  : "Crear cuenta y entrar"}
            </button>
          </form>
        </section>
      </div>
    </main>
  );
}
