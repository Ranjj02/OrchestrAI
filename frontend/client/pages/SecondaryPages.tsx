import { ArrowLeft, CheckCircle2, FileText, Lock, Save, Shield, SlidersHorizontal } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { AppShell, PageHeading, SectionTitle } from "@/components/AppShell";
import { api, HistoryDetail } from "@/lib/api";

export function ReportDetail() {
    const { id } = useParams();

    const [result, setResult] = useState<HistoryDetail | null>(null);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        if (id?.startsWith("demo-")) {
            setLoading(false);
            return;
        }

        api
            .historyDetail(id || "")
            .then(setResult)
            .finally(() => setLoading(false));
    }, [id]);

    const report = result?.result.report;
    const data = report?.data;

    return (
        <AppShell>
            <div className="mb-5 flex items-center justify-between">
                <Link
                    to="/history"
                    className="flex items-center gap-2 text-[10px] text-[#aeb8c8]"
                >
                    <ArrowLeft size={13} />
                    Back to History
                </Link>

                <div className="flex gap-2">
                    <button className="border border-[#303743] px-3 py-2 text-[10px]">
                        Copy
                    </button>

                    <button
                    className="border border-[#303743] px-3 py-2 text-[10px]"
                                            onClick={async () => {
                                                if (!id) return;

                                                try {
                                                    await api.downloadReportPdf(id);
                                                } catch (error) {
                                                    console.error(error);
                                                    alert("Unable to download the PDF.");
                                                }
                                            }}
                    >
                        PDF
                    </button>

                    <button className="border border-[#303743] bg-[#b5c8ff] px-3 py-2 text-[10px] text-[#121925]">
                        Share
                    </button>
                </div>
            </div>

            <div className="rounded border border-[#303743] bg-[#171c23] p-6 md:p-9">
                <div className="flex flex-wrap items-center gap-3 text-[9px] text-[#8792a2]">
                    <span className="rounded-full border border-[#275945] bg-[#12342d] px-2.5 py-1 text-[#70dcb1]">
                        ● CONFIDENCE:{" "}
                        {report?.confidence
                            ? `${Math.round(report.confidence * 100)}%`
                            : "94.2%"}
                    </span>

                    <span>ID: RPT-{id}</span>

                    <span>
                        Generated:{" "}
                        {result
                            ? new Date(result.timestamp).toLocaleString()
                            : "Loading..."}
                    </span>
                </div>

                <h1 className="mt-7 max-w-3xl text-3xl font-semibold leading-tight tracking-[-.04em] md:text-5xl">
                    {result?.query ||
                        "Strategic Market Entry Analysis"}
                </h1>

                <p className="mt-5 max-w-3xl text-[12px] leading-6 text-[#aeb7c5]">
                    {report?.summary ||
                        "Business report generated successfully."}
                </p>

                {loading ? (
                    <div className="mt-10 text-sm text-[#8994a5]">
                        Loading report...
                    </div>
                ) : (
                    <div className="mt-10 space-y-8">
                        {[
                            [
                                "1.0 Executive Summary",
                                data?.executive_summary,
                                FileText,
                            ],
                            [
                                "2.0 Market Analysis",
                                data?.market_analysis,
                                SlidersHorizontal,
                            ],
                            [
                                "3.0 Competitor Landscape",
                                data?.competitor_landscape,
                                FileText,
                            ],
                            [
                                "4.0 Risk Assessment",
                                data?.risk_analysis,
                                Shield,
                            ],
                            [
                                "5.0 Strategic Recommendation",
                                data?.recommendation,
                                CheckCircle2,
                            ],
                        ].map(([title, text, Icon], i) => (
                            <section key={title as string}>
                                <SectionTitle icon={Icon as React.ElementType}>
                                    {title as string}
                                </SectionTitle>

                                <div
                                    className={`mt-4 ${i === 3
                                            ? "border-l-2 border-[#e68d78] bg-[#20252d]"
                                            : ""
                                        } p-4 text-[12px] leading-6 text-[#b4bdca]`}
                                >
                                    {(text as string) || "No data available."}
                                </div>
                            </section>
                        ))}
                    </div>
                )}
            </div>
        </AppShell>
    );
}

export function Settings() { const [saved, setSaved] = useState(false); return <AppShell><PageHeading title="Settings Configuration" description="Manage your workspace preferences, agents, and security credentials." /><div className="grid gap-5 lg:grid-cols-[160px_1fr]"><div className="h-fit rounded border border-[#303743] bg-[#171c23] p-1"><div className="bg-[#282e3b] px-3 py-2 text-[10px] text-[#c6d3ff]">Profile</div>{["Agent Config", "API Keys", "Security", "Billing"].map(x => <div className="px-3 py-2 text-[10px] text-[#8b96a5]" key={x}>{x}</div>)}</div><div className="rounded border border-[#303743] bg-[#171c23]"><div className="border-b border-[#303743] p-5"><h2 className="text-lg font-medium">User Profile</h2><p className="mt-1 text-[10px] text-[#8e98a7]">Update your personal information and workspace identity.</p></div><div className="grid gap-4 p-5 md:grid-cols-2"><label className="text-[10px] text-[#a8b1bf]">Full Name<input defaultValue="Dr. Aris Thorne" className="mt-2 h-9 w-full border border-[#303743] bg-[#0d1218] px-3 text-[11px] text-white outline-none" /></label><label className="text-[10px] text-[#a8b1bf]">Email Address<input defaultValue="aris.thorne@orchestrai.net" className="mt-2 h-9 w-full border border-[#303743] bg-[#0d1218] px-3 text-[11px] text-white outline-none" /></label><label className="text-[10px] text-[#a8b1bf] md:col-span-2">Role / Title<input defaultValue="Lead Data Scientist" className="mt-2 h-9 w-full border border-[#303743] bg-[#0d1218] px-3 text-[11px] text-white outline-none" /></label></div><div className="flex items-center justify-end border-t border-[#303743] p-4"><button onClick={() => setSaved(true)} className="flex items-center gap-2 bg-[#b5c8ff] px-4 py-2 text-[10px] font-semibold text-[#121925]"><Save size={12} /> {saved ? "Saved" : "Save Changes"}</button></div></div></div><div className="mt-5 flex items-center gap-3 rounded border border-[#303743] bg-[#171c23] p-5 text-[#707b8a]"><Lock size={16} /><div><h3 className="text-sm">Agent Configuration</h3><p className="mt-1 text-[10px]">Manage active specialized agents for your research tasks.</p></div></div></AppShell> }

export function Placeholder({ title }: { title: string }) { return <AppShell><PageHeading title={title} description="This workspace module is ready for your next orchestration workflow." /><div className="grid min-h-[380px] place-items-center rounded border border-dashed border-[#39414f] bg-[#11161d] text-center"><div><div className="mx-auto grid h-12 w-12 place-items-center rounded-full border border-[#394b70] text-[#9fb8ff]"><SlidersHorizontal size={20} /></div><h2 className="mt-4 text-lg">Module in configuration</h2><p className="mt-2 text-xs text-[#8792a2]">Continue prompting to fill in this page’s content.</p></div></div></AppShell> }
