import { Link } from 'react-router-dom';
import { ArrowRight, AlertTriangle, MapPin, Users } from 'lucide-react';
import { Cloud, PaperPlane } from './art';

function IssueCard() {
    return (
        <div className="landing-float w-full max-w-md rounded-[2rem] bg-white/80 p-3 shadow-2xl shadow-blue-950/25 ring-1 ring-white/70 backdrop-blur-md">
            <div className="rounded-[1.5rem] bg-white p-5 text-slate-800">
                <div className="flex items-center justify-between text-xs text-slate-500">
                    <span className="flex items-center gap-1"><MapPin className="size-3.5" /> City Park, Ward 4</span>
                    <span className="rounded-full bg-amber-100 px-2.5 py-1 font-medium text-amber-700">In progress</span>
                </div>
                <h3 className="mt-3 text-lg font-semibold leading-snug">Broken streetlight near City Park</h3>
                <div className="mt-3 flex items-center gap-2 rounded-xl bg-blue-50 px-3 py-2 text-sm text-blue-800">
                    <AlertTriangle className="size-4 shrink-0" /> High priority · Public safety
                </div>
                <div className="mt-4">
                    <div className="mb-1.5 flex justify-between text-xs text-slate-500"><span>Resolution progress</span><span>60%</span></div>
                    <div className="h-2 rounded-full bg-slate-100"><div className="h-2 w-3/5 rounded-full bg-blue-600" /></div>
                </div>
                <p className="mt-4 flex items-center gap-2 text-sm text-slate-600"><Users className="size-4" /> 24 people reported this issue</p>
            </div>
        </div>
    );
}

export default function Hero() {
    const cta = 'group inline-flex items-center gap-3 rounded-full px-6 py-3.5 text-[15px] font-medium transition focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-white';
    return (
        <section id="home" className="landing-sky relative min-h-screen overflow-hidden pb-28 pt-32 text-white">
            <Cloud className="-left-24 top-24 h-56 w-80 opacity-90" />
            <Cloud className="-right-32 top-[55%] h-72 w-[28rem] opacity-95" style={{ animationDelay: '-12s' }} />
            <Cloud className="-bottom-16 left-[10%] h-64 w-[70%] opacity-100" style={{ animationDelay: '-6s' }} />
            <PaperPlane className="landing-plane absolute left-[4%] top-[58%] hidden w-32 sm:block" />
            <PaperPlane className="landing-plane absolute right-[40%] top-[48%] hidden w-20 -scale-x-100 rotate-6 lg:block" />

            <div className="relative z-10 mx-auto grid max-w-7xl items-center gap-14 px-5 sm:px-10 lg:grid-cols-[1.15fr_1fr]">
                <div>
                    <h1 className="landing-serif landing-rise text-[clamp(3.6rem,10vw,8.5rem)] leading-[0.92] tracking-tight">
                        Your city.<br />Your voice.<br /><span className="text-blue-100/90 italic">Real change.</span>
                    </h1>
                    <div className="mt-9 flex flex-wrap gap-3">
                        <Link to="/feedback" className={`${cta} bg-amber-300 text-slate-900 hover:-translate-y-0.5 hover:bg-amber-200`}>
                            Make your voice heard
                            <span className="grid size-8 place-items-center rounded-full bg-white transition-transform group-hover:translate-x-1"><ArrowRight className="size-4" /></span>
                        </Link>
                        <Link to="/map" className={`${cta} bg-white/15 ring-1 ring-white/50 backdrop-blur hover:bg-white/25`}>
                            Explore your community
                        </Link>
                    </div>
                </div>
                <div className="flex justify-center lg:justify-end"><IssueCard /></div>
            </div>

            <p className="relative z-10 mx-auto mt-16 max-w-7xl px-5 text-lg leading-snug text-slate-800 sm:px-10 sm:text-xl lg:mt-8">
                <span className="block max-w-xs">Report local issues, share ideas, and help your community move forward. Fixora brings citizens and city authorities closer through intelligent civic engagement.</span>
            </p>
        </section>
    );
}
