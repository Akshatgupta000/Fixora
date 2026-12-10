import { Link } from "react-router-dom";
import { ArrowRight, Sparkles } from "lucide-react";

const suggestedPrompts = [
  "What are the most reported civic issues?",
  "How can I improve my neighbourhood?",
  "Show me recent community activity.",
];

export default function CivicCopilot() {
  return (
    <section className="rounded-3xl border border-white/80 bg-gradient-to-br from-blue-700 to-blue-900 p-5 text-white shadow-[0_16px_40px_-14px_rgba(29,78,216,0.55)]">
      <div className="flex items-center justify-between gap-2">
        <span className="inline-flex items-center gap-1.5 rounded-full bg-white/15 px-3 py-1 text-xs font-medium text-blue-50">
          <Sparkles className="h-3.5 w-3.5 text-yellow-300" />
          Civic Copilot
        </span>
      </div>

      <h2 className="mt-3 font-serif text-2xl font-normal">Ask Fixora AI</h2>
      <p className="mt-1 text-xs leading-relaxed text-blue-100 sm:text-sm">
        Your intelligent companion for understanding and improving your
        community.
      </p>

      <ul className="mt-3.5 space-y-1.5" aria-label="Suggested prompts">
        {suggestedPrompts.map((prompt) => (
          <li
            key={prompt}
            className="rounded-2xl bg-white/10 px-3 py-2 text-xs text-blue-50"
          >
            {prompt}
          </li>
        ))}
      </ul>

      <Link
        to="/chat"
        className="mt-4 inline-flex w-full items-center justify-center gap-2 rounded-full bg-yellow-400 px-4 py-2.5 text-sm font-semibold text-slate-900 shadow-sm transition-all hover:-translate-y-0.5 hover:bg-yellow-300 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white"
      >
        Start a conversation <ArrowRight className="h-4 w-4" />
      </Link>
    </section>
  );
}

