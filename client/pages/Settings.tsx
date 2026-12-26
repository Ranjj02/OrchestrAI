import { useState } from "react";
import { AccountTabs, AppShell, PageHeading } from "@/components/AppShell";
import { Button, ErrorNote, inputClass, Panel } from "@/components/bits";
import { toast } from "@/hooks/use-toast";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";

export default function Settings() {
  const { user, setUser } = useAuth();
  const [current, setCurrent] = useState("");
  const [next, setNext] = useState("");
  const [error, setError] = useState<unknown>(null);
  const [busy, setBusy] = useState(false);

  const save = async (event: React.FormEvent) => {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await api.changePassword(current, next);
      setCurrent("");
      setNext("");
      toast({ title: "Password changed", description: "Other devices were signed out." });
    } catch (e) {
      setError(e);
    } finally {
      setBusy(false);
    }
  };

  return (
    <AppShell>
      <div className="mx-auto max-w-5xl">
      <PageHeading title="My business and account" />
      <AccountTabs />
      <div className="max-w-xl space-y-4">
        <Panel>
          <h2 className="text-lg font-bold">Account</h2>
          <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
            <span className="break-all">{user?.email}</span>
            <Button onClick={() => api.logout().then(() => setUser(null)).catch(setError)}>Sign out</Button>
          </div>
        </Panel>
        <Panel>
          <h2 className="text-lg font-bold">Change password</h2>
          <form onSubmit={save} className="mt-4 space-y-4 font-medium">
            <label className="block">Current password
              <input className={`${inputClass} mt-1.5`} type="password" autoComplete="current-password" required value={current} onChange={(e) => setCurrent(e.target.value)} />
            </label>
            <label className="block">New password, at least 10 characters
              <input className={`${inputClass} mt-1.5`} type="password" autoComplete="new-password" required minLength={10} value={next} onChange={(e) => setNext(e.target.value)} />
            </label>
            <ErrorNote error={error} />
            <Button type="submit" kind="primary" busy={busy}>Change password</Button>
          </form>
        </Panel>
      </div>
      </div>
    </AppShell>
  );
}
