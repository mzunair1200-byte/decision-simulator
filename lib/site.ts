// One place for site-wide SEO constants.
// Set NEXT_PUBLIC_SITE_URL in Vercel to your real domain (e.g. https://strategyengine.com).
// Falls back to Vercel's production URL, then localhost.
export const SITE_URL = (
  process.env.NEXT_PUBLIC_SITE_URL ||
  (process.env.VERCEL_PROJECT_PRODUCTION_URL ? `https://${process.env.VERCEL_PROJECT_PRODUCTION_URL}` : "") ||
  "http://localhost:3000"
).replace(/\/$/, "");

export const SITE_NAME = "StrategyEngine";
export const SITE_TITLE = "StrategyEngine — AI Decision Simulator & Risk Calculator";
export const SITE_DESCRIPTION =
  "Free AI decision simulator. Describe any decision — a career move, investment or big purchase — and get a risk percentage, worst, likely and best-case outcomes, and 5 concrete next steps in seconds.";

export const FAQ = [
  {
    q: "What is StrategyEngine?",
    a: "StrategyEngine is an AI decision simulator. You describe a decision in plain English and it returns a risk percentage, a worst case, a likely case, a healthy outcome and specific steps to reduce the risk.",
  },
  {
    q: "How is the risk percentage calculated?",
    a: "The AI estimates the chance that your decision ends up materially worse than the status quo, based on the details you provide: stakes, reversibility, time horizon and the facts you mention. It is a structured estimate to help you think, not a guarantee.",
  },
  {
    q: "What kinds of decisions can I simulate?",
    a: "Career changes, job offers, starting a business, investments, moving cities, big purchases, study choices and more. The more specific you are (amounts, deadlines, your situation), the better the analysis.",
  },
  {
    q: "Is it free and do I need an account?",
    a: "There is no password or sign-up. Pick a username and your simulations are saved to your audit trail so you can revisit your decision logic over time.",
  },
  {
    q: "Should I rely on it for financial or medical decisions?",
    a: "No. StrategyEngine is a thinking aid, not professional advice. For high-stakes financial, legal or medical decisions, consult a qualified professional.",
  },
];
