import { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { Activity, ArrowUpRight, ChartNoAxesColumn, Database, Layers, Moon, RefreshCw, Sparkles, Sun } from "lucide-react";
import { checkHealth } from "./health";
import "./style.css";

function Terrain() {
  return <svg aria-hidden="true" viewBox="0 0 640 340" preserveAspectRatio="none" className="absolute right-0 bottom-0 h-2/5 w-full md:h-full md:w-3/5">
    <defs><linearGradient id="wave"><stop stopColor="#aa92ff" stopOpacity="0"/><stop offset=".5" stopColor="#beadff"/><stop offset="1" stopColor="#63e8ff"/></linearGradient></defs>
    {Array.from({length: 50}, (_, i) =>
      <path key={i} fill="none" stroke="url(#wave)" strokeWidth="1.3"
        d={`M0 ${205+i*3} C180 ${420-i*5} 216 ${-80+i*9} 390 ${145+i*3} S575 ${-50+i*9} 710 ${40+i*6}`}/>)}
  </svg>;
}

function Connection() {
  const [state, setState] = useState("Checking");
  const [attempt, retry] = useState(0);
  useEffect(() => {
    let active = true;
    setState("Checking");
    checkHealth().then(ok => {
      if (active) setState(ok ? "Connected" : "Unavailable");
    });
    return () => { active = false; };
  }, [attempt]);
  return <section className="panel flex flex-wrap items-center gap-4">
    <Activity className="text-violet-500"/>
    <div className="grow">
      <h2 className="font-semibold">Analytics API</h2>
      <p className="muted text-sm" role="status">{state === "Unavailable" ? "Unavailable. Start FastAPI and retry." : state}</p>
    </div>
    <button disabled={state === "Checking"} onClick={() => retry(attempt+1)}><RefreshCw size={16}/>Check again</button>
  </section>;
}

const steps = [
  [Database, "Connect data", "Import CSV and Excel files.", 2],
  [ChartNoAxesColumn, "Explore patterns", "Review missing values and distributions.", 3],
  [Sparkles, "Ask questions", "Turn plain English into SQL.", 5],
] as const;

function App() {
  const [dark, setDark] = useState(() => {
    try {
      const theme = localStorage.getItem("theme");
      if (theme) return theme === "dark";
    } catch { /* Storage may be disabled. */ }
    return matchMedia("(prefers-color-scheme: dark)").matches;
  });
  function toggle() {
    setDark(!dark);
    try { localStorage.setItem("theme", dark ? "light" : "dark"); } catch { /* Keep in memory. */ }
  }
  return <div className={dark ? "dark" : ""}>
    <div className="min-h-screen bg-[#f6f7fb] text-slate-950 dark:bg-[#0d0e17] dark:text-white">
      <header className="border-b border-slate-200 bg-white dark:border-white/10 dark:bg-[#151621]">
        <div className="mx-auto flex max-w-6xl items-center gap-3 px-5 py-4">
          <Layers className="rounded-xl bg-violet-600 p-2 text-white" size={40}/>
          <strong className="text-xl tracking-tight">InsightIQ</strong>
          <span className="muted mr-auto hidden border-l pl-4 sm:block">Workspace</span>
          <a className="ml-auto" href="http://127.0.0.1:8000/docs" target="_blank" rel="noreferrer">API docs <ArrowUpRight size={16}/></a>
          <button aria-label={`Switch to ${dark ? "light" : "dark"} mode`} onClick={toggle}>{dark ? <Sun size={18}/> : <Moon size={18}/>}</button>
        </div>
      </header>
      <main className="mx-auto max-w-6xl space-y-7 px-5 py-8 md:py-12">
        <section className="relative overflow-hidden rounded-3xl bg-linear-to-br from-[#171436] via-[#30226c] to-[#573cc1] p-7 pb-32 text-white md:p-14">
          <Terrain/>
          <div className="relative max-w-md md:w-2/5">
            <p className="text-xs font-bold tracking-[.18em] text-violet-200">DEVELOPER PREVIEW</p>
            <h1 className="my-5 text-4xl font-semibold tracking-tight md:text-5xl">Your analytics workspace</h1>
            <p className="leading-7 text-violet-100">No datasets yet. Check your API connection while file imports are in development.</p>
          </div>
        </section>
        <Connection/>
        <h2 className="text-xl font-semibold tracking-tight">Coming next</h2>
        <div className="grid gap-4 md:grid-cols-3">
          {steps.map(([Icon,title,description,day]) => <article key={title} className="panel">
            <div className="muted mb-6 flex items-center justify-between text-sm"><Icon className="text-violet-500"/>Day {day}</div>
            <h3 className="font-semibold">{title}</h3>
            <p className="muted mt-1 text-sm">{description}</p>
          </article>)}
        </div>
      </main>
    </div>
  </div>;
}

createRoot(document.getElementById("root")!).render(<App/>);
