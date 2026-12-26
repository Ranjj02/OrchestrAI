import { useState } from "react";
import { Button, ErrorNote, inputClass } from "@/components/bits";
import { toast } from "@/hooks/use-toast";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";

export default function SignIn() {
  const { setUser } = useAuth();
  const [creating, setCreating] = useState(false);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<unknown>(null);
  const [busy, setBusy] = useState(false);

  const submit = async (event: React.FormEvent) => {
    event.preventDefault();
    // Shown on the page, because the browser's own hint disappears by itself
    const form = event.currentTarget as HTMLFormElement;
    if (!form.querySelector<HTMLInputElement>("input[type=email]")?.validity.valid) {
      return setError(new Error("Enter a valid email address, such as name@example.com."));
    }
    if (!password) return setError(new Error("Enter your password."));
    if (creating && password.length < 10) {
      return setError(new Error(`The password needs at least 10 characters. Yours has ${password.length}.`));
    }
    setBusy(true);
    setError(null);
    try {
      if (creating) {
        const user = await api.register(email, password);
        if (user.imported_reports) {
          toast({
            title: "Account created",
            description: `Your ${user.imported_reports} earlier reports were added to it.`,
          });
        }
        setUser(user);
      } else {
        setUser(await api.login(email, password));
      }
    } catch (e) {
      setError(e);
      setBusy(false);
    }
  };

  return (
    <main className="grid min-h-screen place-items-center bg-forest p-5 text-pine">
      <form onSubmit={submit} noValidate className="w-full max-w-md rounded-3xl bg-white p-8 md:p-10">
        <strong className="text-xl font-extrabold tracking-tight text-forest">OrchestrAI</strong>
        <h1 className="mt-5 text-3xl font-bold tracking-tight">{creating ? "Create your account" : "Sign in"}</h1>
        <p className="mt-2 text-soft">Ask a business question and get an answer with sources you can check.</p>
        <label className="mt-7 block font-semibold">
          Email
          <input className={`${inputClass} mt-1.5 font-normal`} type="email" autoComplete="email" required
            value={email} onChange={(e) => setEmail(e.target.value)} />
        </label>
        <label className="mt-4 block font-semibold">
          Password
          <input className={`${inputClass} mt-1.5 font-normal`} type="password" required
            autoComplete={creating ? "new-password" : "current-password"}
            value={password} onChange={(e) => setPassword(e.target.value)} />
        </label>
        {creating && <p className="mt-1.5 text-sm text-soft">At least 10 characters</p>}
        <div className="mt-4"><ErrorNote error={error} /></div>
        <Button type="submit" kind="primary" busy={busy} className="mt-4 h-12 w-full text-base">
          {creating ? "Create account" : "Sign in"}
        </Button>
        <button type="button" onClick={() => { setCreating(!creating); setError(null); }}
          className="mt-5 w-full rounded text-center font-semibold text-forest underline underline-offset-4 focus-visible:outline focus-visible:outline-2 focus-visible:outline-forest">
          {creating ? "I already have an account" : "Create an account"}
        </button>
      </form>
    </main>
  );
}
