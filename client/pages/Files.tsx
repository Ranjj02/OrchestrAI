import { useMutation, useQueryClient } from "@tanstack/react-query";
import { FileText, Trash2 } from "lucide-react";
import { AccountTabs, AppShell, PageHeading } from "@/components/AppShell";
import { ErrorNote } from "@/components/bits";
import { FILE_NOTE, UploadButton, useFiles } from "@/components/FilePicker";
import { api } from "@/lib/api";
import { shortDate } from "@/lib/format";

export default function Files() {
  const files = useFiles();
  const queries = useQueryClient();
  const remove = useMutation({
    mutationFn: api.removeFile,
    onSettled: () => queries.invalidateQueries({ queryKey: ["files"] }),
  });
  return (
    <AppShell>
      <div className="mx-auto max-w-5xl">
        <PageHeading title="My business and account" />
        <AccountTabs />
        <div className="max-w-xl space-y-5">
          <p>Add your own numbers or documents. Choose them when you ask a question, and the report cites them like any other source.</p>
          <UploadButton />
          <ErrorNote error={files.error ?? remove.error} />
          {!!files.data?.length && (
            <ul className="divide-y divide-line rounded-2xl border border-line bg-white px-5">
              {files.data.map((f) => (
                <li key={f.id} className="flex items-center gap-3 py-3.5">
                  <FileText size={20} className="shrink-0 text-forest" />
                  <div className="min-w-0 flex-1">
                    <p className="truncate font-semibold">{f.name}</p>
                    <p className="text-sm text-soft">{Math.max(1, Math.round(f.size / 1000)).toLocaleString()} KB, added {shortDate(f.created_at)}</p>
                  </div>
                  <button aria-label={`Delete ${f.name}`} className="rounded-lg p-2 text-soft hover:bg-brick-pale hover:text-brick"
                    onClick={() => window.confirm("Delete this file? Finished reports keep the parts they used.") && remove.mutate(f.id)}>
                    <Trash2 size={18} />
                  </button>
                </li>
              ))}
            </ul>
          )}
          <p className="text-sm text-soft">{FILE_NOTE}</p>
        </div>
      </div>
    </AppShell>
  );
}
