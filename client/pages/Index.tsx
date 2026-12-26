import { Paperclip } from "lucide-react";
import { useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { AppShell } from "@/components/AppShell";
import { Button, ErrorNote } from "@/components/bits";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { FilePicker } from "@/components/FilePicker";
import { api } from "@/lib/api";

const EXAMPLES = [
  "Should Starbucks expand into Tier-2 cities in India?",
  "Indore, Jaipur or Kochi: which city is best for a new café?",
  "Is the electric scooter market in India still growing?",
];

export default function Home() {
  const navigate = useNavigate();
  const queries = useQueryClient();
  const box = useRef<HTMLTextAreaElement>(null);
  const [query, setQuery] = useState("");
  const [reviewPlan, setReviewPlan] = useState(false);
  const [useProfile, setUseProfile] = useState(true);
  const [fileIds, setFileIds] = useState<string[]>([]);
  const [showFiles, setShowFiles] = useState(false);
  const profile = useQuery({ queryKey: ["profile"], queryFn: api.profile });
  const hasProfile = Object.values(profile.data ?? {}).some(Boolean);
  const [error, setError] = useState<unknown>(null);
  const [busy, setBusy] = useState(false);
  // The same key for a repeated click, so that it cannot start two jobs
  const key = useRef(Math.random().toString(36).slice(2) + Date.now());

  const submit = async (event: React.FormEvent) => {
    event.preventDefault();
    if (busy) return;
    if (query.trim().length < 5) {
      setError("Type your question first.");
      box.current?.focus();
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const job = await api.start({
        query: query.trim(), review_plan: reviewPlan, use_profile: useProfile, file_ids: fileIds,
      }, key.current);
      queries.invalidateQueries({ queryKey: ["jobs"] });
      navigate(`/reports/${job.id}`);
    } catch (e) {
      setError(e);
      setBusy(false);
    }
  };

  return (
    <AppShell>
      <div className="mx-auto max-w-2xl md:pt-[9vh]">
        <h1 className="text-3xl font-bold tracking-tight md:text-[40px] md:leading-tight">What are you trying to decide?</h1>
        <p className="mt-2 text-lg text-soft">Ask a business question. You get a clear answer and can check where each fact comes from.</p>
        <form onSubmit={submit} className="mt-7 rounded-[20px] border-2 border-forest bg-white p-5">
          <textarea ref={box} value={query} onChange={(e) => setQuery(e.target.value)} maxLength={500} rows={3}
            aria-label="Your question" placeholder="Type your question here"
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
                e.preventDefault();
                e.currentTarget.form?.requestSubmit();
              }
            }}
            className="block w-full resize-none bg-transparent text-lg outline-none placeholder:text-soft" />
          <div className="mt-3 flex flex-wrap items-center justify-between gap-4">
            <button type="button" aria-expanded={showFiles} onClick={() => setShowFiles(!showFiles)}
              className="flex items-center gap-2 rounded text-[15px] font-semibold text-forest hover:underline focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-forest">
              <Paperclip size={18} /> {fileIds.length ? `${fileIds.length} file${fileIds.length > 1 ? "s" : ""} added` : "Add your own files"}
            </button>
            <Button type="submit" kind="primary" busy={busy} className="h-12 px-6 text-base">Start research</Button>
          </div>
          {showFiles && <FilePicker chosen={fileIds} onChange={setFileIds} />}
        </form>
        <div className="mt-4 flex flex-wrap gap-x-7 gap-y-3 text-[15px] text-soft">
          <Check checked={reviewPlan} onChange={setReviewPlan}>Show me the plan first</Check>
          {hasProfile
            ? <Check checked={useProfile} onChange={setUseProfile}>Use my business details</Check>
            : profile.data && <Link to="/business" className="font-semibold text-forest underline underline-offset-4">Add your business details for better advice</Link>}
        </div>
        <div className="mt-4"><ErrorNote error={error} /></div>
        <h2 className="mt-8 font-semibold text-soft">Or start with an example</h2>
        <ul className="mt-1 divide-y divide-line">
          {EXAMPLES.map((example) => (
            <li key={example}>
              <button type="button" onClick={() => { setQuery(example); setError(null); box.current?.focus(); }}
                className="w-full rounded py-3.5 text-left font-medium hover:text-forest hover:underline focus-visible:outline focus-visible:outline-2 focus-visible:outline-forest">
                {example}
              </button>
            </li>
          ))}
        </ul>
      </div>
    </AppShell>
  );
}

function Check({ checked, onChange, children }: { checked: boolean; onChange: (on: boolean) => void; children: React.ReactNode }) {
  return (
    <label className="flex cursor-pointer items-center gap-2.5">
      <input type="checkbox" checked={checked} onChange={(e) => onChange(e.target.checked)} className="h-5 w-5 accent-forest" />
      {children}
    </label>
  );
}
