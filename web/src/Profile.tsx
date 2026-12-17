import { useEffect, useState } from "react";
import { ChartNoAxesColumn } from "lucide-react";
import { request } from "./workspace";

type Column = {
  name: string;
  kind: "number" | "datetime" | "boolean" | "text" | "empty";
  missing: number;
  distinct: number;
  summary: Record<string, string>;
  distribution: { label: string; count: number }[];
};

type Report = { rows: number; missing: number; duplicate_rows: number; columns: Column[] };

const percent = (n: number, total: number) =>
  (n / total).toLocaleString(undefined, { style: "percent", maximumFractionDigits: 2 });

function Metrics({ stats }: { stats: Record<string, string> }) {
  return <dl className="flex flex-wrap gap-x-7 gap-y-3">
    {Object.entries(stats).map(([name, value]) => <div key={name} className="min-w-0">
      <dt className="muted text-sm">{name}</dt>
      <dd className="break-all text-lg font-semibold tabular-nums">{value}</dd>
    </div>)}
  </dl>;
}

function Explorer({ report }: { report: Report }) {
  const [index, setIndex] = useState(0);
  const { columns, missing, duplicate_rows, rows } = report;
  const column = columns[index];
  const present = rows - column.missing;
  const numeric = column.kind === "number";
  return <>
    <Metrics stats={{
      "Missing cells": missing.toLocaleString() + " · " + percent(missing, rows * columns.length),
      "Duplicate rows": duplicate_rows.toLocaleString(),
      "Empty columns": String(columns.filter(c => c.kind === "empty").length),
      "Numeric columns": String(columns.filter(c => c.kind === "number").length),
    }}/>
    <div className="grid gap-5 lg:grid-cols-[minmax(0,2fr)_minmax(0,3fr)]">
      <div className="max-h-96 overflow-auto rounded-xl border border-slate-400/25">
        {columns.map((c, i) => <button key={c.name} aria-pressed={i === index}
          onClick={() => setIndex(i)}
          className="w-full justify-between rounded-none border-0 border-b border-slate-400/15 p-3 text-left aria-pressed:bg-violet-500/15">
          <span className="min-w-0"><span className="block break-all font-semibold">{c.name}</span>
            <span className="muted text-xs capitalize">{c.kind} · {c.distinct.toLocaleString()} distinct</span>
          </span>
          <span className="shrink-0 text-xs">{percent(c.missing, rows)} missing</span>
        </button>)}
      </div>
      <section className="min-w-0 space-y-4 rounded-xl bg-slate-500/5 p-4" aria-live="polite">
        <div>
          <h4 className="break-all font-semibold">{column.name}</h4>
          <p className="muted text-sm">{present.toLocaleString()} present · {column.missing.toLocaleString()} missing</p>
        </div>
        {present === 0 ? <p>No values to summarize.</p> : <>
          {Object.keys(column.summary).length > 0 && <Metrics stats={column.summary}/>}
          <h5 className="text-sm font-semibold">{numeric ? "Distribution" : "Most frequent values"}</h5>
          {column.distribution.map(({ label, count }, i) => <div key={i}>
            <div className="mb-1 flex justify-between gap-3 text-sm">
              <span className="break-all">{label}</span>
              <span className="shrink-0 tabular-nums">{count.toLocaleString()} · {percent(count, present)}</span>
            </div>
            <div className="h-2 rounded-full bg-slate-400/20">
              <div className="h-full rounded-full bg-violet-500" style={{width: percentWidth(count, present)}}/>
            </div>
          </div>)}
          <p className="muted text-xs">{numeric && column.distinct > 5
            ? "Ranges include the lower bound. Only the last range includes its upper bound."
            : "Up to five values shown."} Percentages exclude missing cells.</p>
        </>}
      </section>
    </div>
  </>;
}

function percentWidth(count: number, total: number) {
  return String(100 * count / total) + "%";
}

export default function Profile({ id }: { id: string }) {
  const [report, setReport] = useState<Report>();
  const [error, setError] = useState("");
  const [attempt, retry] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    setError("");
    request("/" + id + "/profile", {
      signal: AbortSignal.any([controller.signal, AbortSignal.timeout(60000)]),
    }).then(data => {
      if (!controller.signal.aborted) setReport(data);
    }).catch(e => {
      if (!controller.signal.aborted) setError(e.message || "Profile unavailable.");
    });
    return () => controller.abort();
  }, [id, attempt]);

  return <section className="space-y-5 border-t border-slate-400/25 pt-5" aria-label="Data profile">
    <h3 className="flex items-center gap-2 text-lg font-semibold">
      <ChartNoAxesColumn className="text-violet-500"/>Data profile
    </h3>
    {error ? <div role="alert">{error} <button onClick={() => retry(attempt + 1)}>Retry profile</button></div>
      : report ? <Explorer report={report}/> : <p role="status">Analyzing all rows…</p>}
  </section>;
}
