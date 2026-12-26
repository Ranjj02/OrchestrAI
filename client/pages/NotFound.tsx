import { Link } from "react-router-dom";
import { AppShell } from "@/components/AppShell";

export default function NotFound() {
  return (
    <AppShell>
      <div className="mx-auto max-w-2xl py-16">
        <h1 className="text-3xl font-bold tracking-tight">This page does not exist</h1>
        <Link to="/" className="mt-4 inline-block font-semibold text-forest underline underline-offset-4">Ask a new question</Link>
      </div>
    </AppShell>
  );
}
