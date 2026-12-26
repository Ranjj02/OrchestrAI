import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { AccountTabs, AppShell, PageHeading } from "@/components/AppShell";
import { Button, ErrorNote, inputClass, Panel } from "@/components/bits";
import { toast } from "@/hooks/use-toast";
import { api, BusinessProfile } from "@/lib/api";

const FIELDS: [keyof BusinessProfile, string, string][] = [
  ["name", "Business name", "Ana's Bakery"],
  ["industry", "What you do", "Bakery and café"],
  ["location", "Where you are", "Indore, India"],
  ["size", "Size", "1 shop, 6 people"],
  ["budget", "Budget for new projects", "₹20 lakh"],
];

export default function Business() {
  const queries = useQueryClient();
  const stored = useQuery({ queryKey: ["profile"], queryFn: api.profile });
  const [form, setForm] = useState<BusinessProfile | null>(null);
  useEffect(() => { if (stored.data) setForm((now) => now ?? stored.data); }, [stored.data]);
  const save = useMutation({
    mutationFn: api.saveProfile,
    onSuccess: (profile) => {
      queries.setQueryData(["profile"], profile);
      setForm(profile);
      toast({ title: "Saved", description: "New reports will use these details." });
    },
  });
  return (
    <AppShell>
      <div className="mx-auto max-w-5xl">
        <PageHeading title="My business and account" />
        <AccountTabs />
        <div className="max-w-xl">
          <ErrorNote error={stored.error} />
          {form && (
            <Panel>
              <h2 className="text-lg font-bold">Your business</h2>
              <p className="mt-1 text-soft">
                Used when you ask about "we" or "our", so that the advice fits you. Everything is optional, and it is sent to Gemini with your question.
              </p>
              <form className="mt-5 space-y-4" onSubmit={(e) => { e.preventDefault(); save.mutate(form); }}>
                {FIELDS.map(([key, label, example]) => (
                  <label key={key} className="block font-semibold">
                    {label}
                    <input className={`${inputClass} mt-1.5 font-normal`} maxLength={100} placeholder={`For example: ${example}`}
                      value={form[key]} onChange={(e) => setForm({ ...form, [key]: e.target.value })} />
                  </label>
                ))}
                <label className="block font-semibold">
                  What you want to achieve
                  <textarea className={`${inputClass} mt-1.5 font-normal`} rows={3} maxLength={500} placeholder="For example: open a second shop within a year"
                    value={form.goals} onChange={(e) => setForm({ ...form, goals: e.target.value })} />
                </label>
                <ErrorNote error={save.error} />
                <Button type="submit" kind="primary" busy={save.isPending}>Save</Button>
              </form>
            </Panel>
          )}
        </div>
      </div>
    </AppShell>
  );
}
