import { Link } from 'react-router-dom';
import { ArrowRight, BrainCircuit, Copy, Gauge, Landmark } from 'lucide-react';
import { LogoMark } from './art';
function scrollToId(id: string) {
    document.getElementById(id)?.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

const steps = [
    { title: 'Report an issue', body: 'Describe what you see, drop a pin, and add a photo. It takes a minute.' },
    { title: 'AI understands the problem', body: 'Fixora reads the tone, judges urgency, and finds the right department.' },
    { title: 'Community supports it', body: 'Neighbours vote and comment, and duplicate reports merge into one voice.' },
    { title: 'Authorities take action', body: 'Officials respond on a dashboard, and everyone can follow progress to resolution.' },
];

export function HowItWorks() {
    return (
        <section id="how" className="bg-[#e9f2ff] px-5 py-28 sm:px-10">
            <div className="mx-auto max-w-6xl">
                <h2 className="landing-serif max-w-2xl text-5xl leading-none text-blue-950 sm:text-7xl">From a bent signpost to a fixed street.</h2>
                <ol className="relative mt-16 grid gap-10 md:grid-cols-4 md:gap-6">
                    <div aria-hidden className="absolute left-5 top-5 hidden h-px w-[calc(100%-2.5rem)] border-t-2 border-dashed border-blue-300 md:block" />
                    {steps.map((s, i) => (
                        <li key={s.title} className="relative flex gap-5 md:block" style={{ marginTop: `${(i % 2) * 2.5}rem` }}>
                            <span className="relative z-10 grid size-10 shrink-0 place-items-center rounded-full bg-blue-600 text-sm font-semibold text-white ring-8 ring-[#e9f2ff]">{i + 1}</span>
                            <div className="md:mt-6">
                                <h3 className="text-xl font-semibold text-blue-950">{s.title}</h3>
                                <p className="mt-2 max-w-[16rem] leading-relaxed text-slate-600">{s.body}</p>
                            </div>
                        </li>
                    ))}
                </ol>
            </div>
        </section>
    );
}

const pins = [
    { x: 90, y: 110, c: '#ef4444', label: 'Safety' },
    { x: 230, y: 70, c: '#f59e0b', label: 'Roads' },
    { x: 330, y: 180, c: '#22c55e', label: 'Resolved' },
    { x: 160, y: 220, c: '#3b82f6', label: 'Water' },
    { x: 420, y: 90, c: '#f59e0b', label: 'Waste' },
];

export function CommunityMap() {
    return (
        <section id="explore" className="bg-white px-5 py-28 sm:px-10">
            <div className="mx-auto grid max-w-6xl items-center gap-14 lg:grid-cols-[1fr_1.2fr]">
                <div>
                    <h2 className="landing-serif text-5xl leading-none text-blue-950 sm:text-6xl">Your community, in focus.</h2>
                    <p className="mt-6 max-w-md text-lg leading-relaxed text-slate-600">See what your neighbours are reporting, which issues are being worked on, and which have been fixed, all pinned to the places they happen.</p>
                    <Link to="/map" className="group mt-8 inline-flex items-center gap-2 rounded-full bg-blue-600 px-6 py-3 font-medium text-white transition hover:bg-blue-700">
                        Open the map <ArrowRight className="size-4 transition-transform group-hover:translate-x-1" />
                    </Link>
                </div>
                <div className="rounded-[2rem] bg-[#e9f2ff] p-3">
                    <svg viewBox="0 0 500 300" role="img" aria-label="Illustrative map with issue markers" className="w-full rounded-[1.5rem] bg-[#f6faff]">
                        <path d="M0 160C90 130 150 210 250 170S420 120 500 150V300H0Z" fill="#cfe3fb" />
                        <g stroke="#fff" strokeWidth="10" strokeLinecap="round" fill="none">
                            <path d="M20 40 480 60M120 0 160 300M300 0 340 300M0 250 500 220" />
                        </g>
                        <rect x="180" y="95" width="90" height="55" rx="10" fill="#d8ead3" />
                        {pins.map((p) => (
                            <g key={p.label}>
                                <circle cx={p.x} cy={p.y} r="8" fill={p.c} className="landing-ping" />
                                <circle cx={p.x} cy={p.y} r="8" fill={p.c} stroke="#fff" strokeWidth="3" />
                                <text x={p.x + 14} y={p.y + 4} fontSize="12" fill="#1e3a8a" fontWeight="600">{p.label}</text>
                            </g>
                        ))}
                    </svg>
                    <p className="px-4 py-3 text-xs text-slate-500">Illustrative preview. The live map shows real reports.</p>
                </div>
            </div>
        </section>
    );
}

const insights = [
    { icon: BrainCircuit, title: 'Sentiment analysis', body: 'Understands how people feel, from frustrated to hopeful.', tag: 'Frustrated · 0.82' },
    { icon: Gauge, title: 'Urgency detection', body: 'Flags hazards first so safety issues never wait in line.', tag: 'Urgent' },
    { icon: Landmark, title: 'Department recommendation', body: 'Routes each report to the team that can fix it.', tag: 'Public Works' },
    { icon: Copy, title: 'Duplicate detection', body: 'Merges matching reports so the community speaks once, loudly.', tag: '3 merged' },
];

export function Insights() {
    return (
        <section className="bg-blue-950 px-5 py-28 text-white sm:px-10">
            <div className="mx-auto grid max-w-6xl gap-14 lg:grid-cols-2">
                <div>
                    <h2 className="landing-serif text-5xl leading-none sm:text-6xl">Intelligent civic insights.</h2>
                    <p className="mt-6 max-w-md text-lg leading-relaxed text-blue-100/80">Every report is read, ranked, and routed in seconds, so people in the city hall see what matters most.</p>
                </div>
                <div className="rounded-[2rem] bg-white/5 p-4 ring-1 ring-white/15">
                    <p className="px-3 pb-3 pt-1 text-sm text-blue-100/70">“Water has been leaking on Mill Road for days. Nobody is responding.”</p>
                    <ul className="space-y-2">
                        {insights.map(({ icon: Icon, title, body, tag }) => (
                            <li key={title} className="flex items-center gap-4 rounded-2xl bg-white/10 p-4">
                                <Icon className="size-5 shrink-0 text-amber-300" aria-hidden />
                                <div className="flex-1">
                                    <p className="font-medium">{title}</p>
                                    <p className="text-sm text-blue-100/70">{body}</p>
                                </div>
                                <span className="hidden rounded-full bg-amber-300 px-3 py-1 text-xs font-medium text-slate-900 sm:block">{tag}</span>
                            </li>
                        ))}
                    </ul>
                </div>
            </div>
        </section>
    );
}

const stats = [
    { v: '1,240', l: 'Community voices' },
    { v: '386', l: 'Issues tracked' },
    { v: '12', l: 'Feedback categories' },
    { v: '71%', l: 'Resolution progress' },
];

export function Impact() {
    return (
        <section id="about" className="bg-[#e9f2ff] px-5 py-28 sm:px-10">
            <div className="mx-auto max-w-6xl">
                <h2 className="landing-serif max-w-xl text-5xl leading-none text-blue-950 sm:text-6xl">Many small voices add up.</h2>
                <dl className="mt-14 grid grid-cols-2 gap-x-6 gap-y-12 lg:grid-cols-4">
                    {stats.map((s) => (
                        <div key={s.l} className="border-l-2 border-blue-600 pl-5">
                            <dd className="landing-serif order-1 text-6xl text-blue-950">{s.v}</dd>
                            <dt className="mt-1 text-slate-600">{s.l}</dt>
                        </div>
                    ))}
                </dl>
                <p className="mt-10 text-sm text-slate-500">Illustrative demo values for design purposes, not real platform statistics.</p>
            </div>
        </section>
    );
}

export function FinalCta() {
    return (
        <section className="landing-sky px-5 py-32 text-center text-white sm:px-10">
            <h2 className="landing-serif mx-auto max-w-3xl text-5xl leading-none sm:text-7xl">Your city gets better when you speak up.</h2>
            <p className="mt-6 text-lg text-blue-50">Start with one issue. Make a difference together.</p>
            <Link to="/register" className="group mt-9 inline-flex items-center gap-3 rounded-full bg-amber-300 px-7 py-4 font-medium text-slate-900 transition hover:-translate-y-0.5 hover:bg-amber-200 focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-white">
                Join Fixora <ArrowRight className="size-4 transition-transform group-hover:translate-x-1" />
            </Link>
        </section>
    );
}

export function Footer() {
    return (
        <footer className="bg-blue-950 px-5 py-14 text-blue-100/80 sm:px-10">
            <div className="mx-auto flex max-w-6xl flex-col justify-between gap-10 md:flex-row md:items-center">
                <div className="max-w-xs">
                    <div className="flex items-center gap-2 text-white"><LogoMark className="size-7" /><span className="landing-serif text-3xl">fixora</span></div>
                    <p className="mt-3 text-sm">An AI-powered civic platform that connects citizens with the authorities who serve them.</p>
                </div>
                <nav aria-label="Footer" className="flex flex-wrap items-center gap-x-8 gap-y-3 text-sm">
                    <button type="button" onClick={() => scrollToId('home')} className="cursor-pointer hover:text-white">Home</button>
                    <button type="button" onClick={() => scrollToId('how')} className="cursor-pointer hover:text-white">How it works</button>
                    <Link to="/feedback" className="hover:text-white">Explore issues</Link>
                    <Link to="/login" className="hover:text-white">Sign in</Link>
                    <Link to="/register" className="hover:text-white">Get started</Link>
                </nav>
            </div>
            <p className="mx-auto mt-10 max-w-6xl border-t border-white/10 pt-6 text-xs">© {new Date().getFullYear()} Fixora. All rights reserved.</p>
        </footer>
    );
}
