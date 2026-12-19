// Server-rendered, crawlable content shown under the login card.
// Search engines can't log in, so this is what they index.
import { FAQ, SITE_DESCRIPTION } from "@/lib/site";

const steps = [
  ["Describe the decision", "Write it in plain English. Include amounts, deadlines and your situation."],
  ["Run the simulation", "The AI scores the risk and maps the worst, likely and best outcomes."],
  ["Act on the audit", "Get five specific steps that reduce the risks it found, and keep every run in your audit trail."],
];

export default function Landing() {
  return (
    <section aria-label="About StrategyEngine" className="relative z-10 mx-auto max-w-4xl px-6 pb-24 text-slate-300">
      <p className="mx-auto mb-16 max-w-2xl text-center text-lg text-slate-400">{SITE_DESCRIPTION}</p>

      <h2 className="mb-8 text-center text-2xl font-black text-white">How the decision simulator works</h2>
      <ol className="mb-20 grid gap-6 md:grid-cols-3">
        {steps.map(([title, body], i) => (
          <li key={title} className="rounded-2xl border border-white/10 bg-white/[0.04] p-6 backdrop-blur-xl">
            <span className="mb-3 flex h-8 w-8 items-center justify-center rounded-full bg-indigo-500/30 text-sm font-bold text-indigo-200">{i + 1}</span>
            <h3 className="mb-2 font-bold text-white">{title}</h3>
            <p className="text-sm text-slate-400">{body}</p>
          </li>
        ))}
      </ol>

      <h2 className="mb-8 text-center text-2xl font-black text-white">Frequently asked questions</h2>
      <div className="space-y-4">
        {FAQ.map(({ q, a }) => (
          <details key={q} className="group rounded-2xl border border-white/10 bg-white/[0.04] p-5 backdrop-blur-xl">
            <summary className="cursor-pointer font-bold text-white">{q}</summary>
            <p className="mt-3 text-sm text-slate-400">{a}</p>
          </details>
        ))}
      </div>
    </section>
  );
}
