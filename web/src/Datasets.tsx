import { useEffect, useRef, useState } from "react";
import { FileSpreadsheet, Trash2, UploadCloud } from "lucide-react";

type Dataset = {
  id: string;
  name: string;
  rows: number;
  columns: number;
  headers: string[];
  preview: (string | null)[][];
};

let key = crypto.randomUUID();
try {
  const saved = sessionStorage.getItem("insightiq.workspace");
  if (saved) key = saved as typeof key;
  else sessionStorage.setItem("insightiq.workspace", key);
} catch { /* Storage disabled. Use an in-memory session until reload. */ }

async function request(path = "", options: RequestInit = {}) {
  const response = await fetch("/api/datasets" + path, {
    ...options,
    headers: { Authorization: "Bearer " + key },
    signal: AbortSignal.timeout(60000),
  });
  if (!response.ok) {
    const error = await response.json().catch(() => null);
    throw new Error(typeof error?.detail === "string" ? error.detail : "Request failed. Check the API connection.");
  }
  return response.status === 204 ? null : response.json();
}

export default function Datasets() {
  const input = useRef<HTMLInputElement>(null);
  const [items, setItems] = useState<Dataset[]>([]);
  const [selected, select] = useState("");
  const [busy, setBusy] = useState("Loading datasets…");
  const [error, setError] = useState("");
  const [drag, setDrag] = useState(false);
  const active = items.find(item => item.id === selected) ?? items[0];

  async function run(message: string, action: () => Promise<void>) {
    setBusy(message);
    setError("");
    try {
      await action();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Request failed. Refresh the dataset list.");
    } finally {
      setBusy("");
    }
  }

  function refresh() {
    return run("Loading datasets…", async () => setItems(await request()));
  }
  useEffect(() => { void refresh(); }, []);

  function upload(file?: File) {
    if (!file || busy) return;
    if (!/\.(csv|xlsx)$/i.test(file.name) || file.size > 5 * 1024 ** 2) {
      setError("Choose a CSV or XLSX file up to 5 MiB.");
      return;
    }
    void run("Importing file…", async () => {
      const body = new FormData();
      body.append("file", file);
      const dataset: Dataset = await request("", { method: "POST", body });
      select(dataset.id);
      setItems(current => [dataset, ...current]);
    });
  }

  function remove(item: Dataset) {
    if (!window.confirm(`Remove “${item.name}” from this workspace? Your original file will be unchanged.`)) return;
    void run("Removing dataset…", async () => {
      await request("/" + item.id, { method: "DELETE" });
      setItems(current => current.filter(entry => entry.id !== item.id));
    });
  }

  return <section className="panel space-y-5" aria-label="Datasets">
    <div className="flex items-center justify-between">
      <h2 className="text-xl font-semibold">Datasets</h2>
      <button disabled={!!busy} onClick={refresh}>Refresh</button>
    </div>
    <input hidden ref={input} type="file" accept=".csv,.xlsx" onChange={event => {
      upload(event.target.files?.[0]);
      event.target.value = "";
    }}/>
    <button disabled={!!busy} onClick={() => input.current?.click()}
      onDragOver={event => { event.preventDefault(); setDrag(true); }}
      onDragLeave={() => setDrag(false)}
      onDrop={event => {
        event.preventDefault();
        setDrag(false);
        if (event.dataTransfer.files.length !== 1) return setError("Drop one file at a time.");
        upload(event.dataTransfer.files[0]);
      }}
      className={`w-full flex-col border-dashed border-violet-400 py-7 ${drag ? "bg-violet-500/20" : "bg-violet-500/5"}`}>
      <UploadCloud className="text-violet-500" size={30}/>
      <span className="text-base">Choose a file or drop it here</span>
      <span className="muted">UTF-8 CSV or XLSX (first sheet) · 5 MiB max</span>
    </button>
    <p className="muted text-sm" role="status">{busy || "Imports expire after one hour or a server restart. Keep this tab open."}</p>
    {error && <p role="alert" className="text-sm text-red-700 dark:text-red-300">{error}</p>}
    {active && <>
      <div className="flex flex-wrap gap-2">
        {items.map(item => <button key={item.id} aria-pressed={item.id === active.id}
          onClick={() => select(item.id)} className="max-w-full aria-pressed:border-violet-500 aria-pressed:bg-violet-500/10">
          <FileSpreadsheet size={16}/><span className="truncate">{item.name}</span>
        </button>)}
      </div>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div><h3 className="font-semibold">{active.rows.toLocaleString()} rows · {active.columns} columns</h3>
          <p className="muted text-sm">Preview · first {active.preview.length} rows and {active.preview[0].length} columns</p>
        </div>
        <button disabled={!!busy} onClick={() => remove(active)}><Trash2 size={16}/>Remove</button>
      </div>
      <div className="overflow-x-auto rounded-xl border border-slate-400/25" tabIndex={0}>
        <table aria-label={active.name} className="w-full text-left text-sm">
          <thead className="bg-violet-500/10"><tr>{active.headers.slice(0, 12).map(h =>
            <th key={h} className="min-w-28 p-3 break-all">{h}</th>)}</tr></thead>
          <tbody>{active.preview.map((row, i) => <tr key={i} className="border-t border-slate-400/20">
            {row.map((value, j) => <td key={j} className="max-w-64 truncate p-3" title={value ?? ""}>{value || "—"}</td>)}
          </tr>)}</tbody>
        </table>
      </div>
    </>}
  </section>;
}
