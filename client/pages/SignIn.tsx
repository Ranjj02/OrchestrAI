import { Sparkles } from "lucide-react";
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
    <main className="grid min-h-screen place-items-center bg-[#0b0f14] p-5 text-[#edf1f8]">
      <form onSubmit={submit} noValidate className="w-full max-w-sm rounded border border-[#303743] bg-[#171c23] p-7">
        <div className="flex items-center gap-3">
          <span className="grid h-9 w-9 place-items-center rounded bg-[#b6c9ff] text-[#101722]"><Sparkles size={20} /></span>
          <strong className="text-lg tracking-tight">OrchestrAI</strong>
        </div>
        <h1 className="mt-6 text-2xl font-semibold tracking-tight">{creating ? "Create your account" : "Sign in"}</h1>
        <label className="mt-6 block text-xs text-[#aeb7c5]">
          Email
          <input className={`${inputClass} mt-1.5`} type="email" autoComplete="email" required
            value={email} onChange={(e) => setEmail(e.target.value)} />
        </label>
        <label className="mt-4 block text-xs text-[#aeb7c5]">
          Password
          <input className={`${inputClass} mt-1.5`} type="password" required
            autoComplete={creating ? "new-password" : "current-password"}
            value={password} onChange={(e) => setPassword(e.target.value)} />
        </label>
        {creating && <p className="mt-1.5 text-xs text-[#8c96a6]">At least 10 characters</p>}
        <div className="mt-4"><ErrorNote error={error} /></div>
        <Button type="submit" kind="primary" busy={busy} className="mt-4 h-11 w-full text-sm">
          {creating ? "Create account" : "Sign in"}
        </Button>
        <button type="button" onClick={() => { setCreating(!creating); setError(null); }}
          className="mt-5 w-full text-center text-xs text-[#b5c8ff] hover:underline">
          {creating ? "I already have an account" : "Create an account"}
        </button>
      </form>
    </main>
  );
}
