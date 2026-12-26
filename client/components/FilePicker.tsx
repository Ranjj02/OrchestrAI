import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { FileText, Upload } from "lucide-react";
import { useRef } from "react";
import { chipClass, chipOn } from "@/components/AppShell";
import { Button, ErrorNote } from "@/components/bits";
import { api } from "@/lib/api";
import { cn } from "@/lib/utils";

export const useFiles = () => useQuery({ queryKey: ["files"], queryFn: api.files });

export function UploadButton({ onUploaded }: { onUploaded?: (id: string) => void }) {
  const input = useRef<HTMLInputElement>(null);
  const queries = useQueryClient();
  const upload = useMutation({
    mutationFn: api.addFile,
    onSuccess: async (file) => {
      await queries.invalidateQueries({ queryKey: ["files"] });
      onUploaded?.(file.id);
    },
  });
  return (
    <div className="space-y-3">
      <input ref={input} type="file" className="hidden" aria-label="Choose a file" accept=".pdf,.xlsx,.csv,.txt,.md"
        onChange={(e) => {
          const file = e.target.files?.[0];
          e.target.value = ""; // so that the same file can be chosen again
          if (file) upload.mutate(file);
        }} />
      <Button busy={upload.isPending} onClick={() => input.current?.click()}><Upload size={16} /> Upload a file</Button>
      <ErrorNote error={upload.error} />
    </div>
  );
}

export const FILE_NOTE =
  "PDF, Excel, CSV or text, up to 10 MB. Their text is sent to Gemini. On Gemini's free plan Google may use it to improve its products, so do not add private files.";

/** Choose which files the agents should read for one question. */
export function FilePicker({ chosen, onChange }: { chosen: string[]; onChange: (ids: string[]) => void }) {
  const files = useFiles();
  return (
    <div className="mt-4 space-y-3 border-t border-line pt-4">
      <ErrorNote error={files.error} />
      {!!files.data?.length && (
        <div className="flex flex-wrap gap-2">
          {files.data.map((f) => {
            const on = chosen.includes(f.id);
            return (
              <button key={f.id} type="button" aria-pressed={on} disabled={!on && chosen.length >= 5}
                onClick={() => onChange(on ? chosen.filter((id) => id !== f.id) : [...chosen, f.id])}
                className={cn(chipClass, "inline-flex max-w-full items-center gap-2 disabled:opacity-50", on && chipOn)}>
                <FileText size={16} className="shrink-0" /> <span className="truncate">{f.name}</span>
              </button>
            );
          })}
        </div>
      )}
      <UploadButton onUploaded={(id) => onChange([...chosen, id].slice(-5))} />
      <p className="text-sm text-soft">{FILE_NOTE}</p>
    </div>
  );
}
