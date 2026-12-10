import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Menu, X } from 'lucide-react';
import { useAuthStore } from '@/store/auth';
import { LogoMark } from './art';

const links = [
    { id: 'home', label: 'Home' },
    { id: 'how', label: 'How it works' },
    { id: 'explore', label: 'Explore issues' },
    { id: 'about', label: 'About' },
] as const;

function scrollToId(id: string) {
    document.getElementById(id)?.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

export default function Nav() {
    const [active, setActive] = useState<string>('home');
    const [open, setOpen] = useState(false);
    const [scrolled, setScrolled] = useState(false);
    const user = useAuthStore((s) => s.user);

    useEffect(() => {
        const onScroll = () => setScrolled(window.scrollY > 24);
        onScroll();
        window.addEventListener('scroll', onScroll, { passive: true });
        return () => window.removeEventListener('scroll', onScroll);
    }, []);

    useEffect(() => {
        const obs = new IntersectionObserver(
            (entries) => entries.forEach((e) => e.isIntersecting && setActive(e.target.id)),
            { rootMargin: '-45% 0px -50% 0px' }
        );
        links.forEach((l) => {
            const el = document.getElementById(l.id);
            if (el) obs.observe(el);
        });
        return () => obs.disconnect();
    }, []);

    const go = (id: string) => {
        setOpen(false);
        scrollToId(id);
    };

    return (
        <header
            className={`fixed inset-x-0 top-0 z-50 px-5 transition-all duration-200 sm:px-10 ${
                scrolled
                    ? 'bg-blue-950/85 py-3 shadow-lg shadow-blue-950/15 backdrop-blur-md'
                    : 'pt-5 pb-2'
            }`}
        >
            <div className="mx-auto flex max-w-7xl items-center justify-between text-white">
                <Link to="/" className="flex items-center gap-2 rounded-full focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-white">
                    <LogoMark className="size-8 text-white" />
                    <span className="landing-serif text-3xl leading-none">fixora</span>
                </Link>

                <nav aria-label="Primary" className="hidden rounded-full bg-white/90 p-1 text-sm text-slate-800 shadow-lg shadow-blue-900/10 backdrop-blur md:flex">
                    {links.map((l) => (
                        <button
                            key={l.id}
                            onClick={() => go(l.id)}
                            aria-current={active === l.id ? 'page' : undefined}
                            className={`rounded-full px-5 py-2 transition-colors focus-visible:outline-2 focus-visible:outline-blue-600 ${
                                active === l.id ? 'bg-blue-600 text-white' : 'hover:bg-blue-50'
                            }`}
                        >
                            {l.label}
                        </button>
                    ))}
                </nav>

                <div className="hidden items-center gap-5 text-sm md:flex">
                    {user ? (
                        <Link to="/dashboard" className="rounded-full bg-white px-5 py-2 font-medium text-blue-700 transition hover:bg-blue-50">Dashboard</Link>
                    ) : (
                        <>
                            <Link to="/login" className="underline-offset-4 hover:underline">Sign in</Link>
                            <Link to="/register" className="rounded-full bg-white px-5 py-2 font-medium text-blue-700 transition hover:-translate-y-0.5 hover:bg-blue-50">Get started</Link>
                        </>
                    )}
                </div>

                <button className="rounded-full bg-white/20 p-2 md:hidden" aria-label={open ? 'Close menu' : 'Open menu'} aria-expanded={open} onClick={() => setOpen((v) => !v)}>
                    {open ? <X className="size-5" /> : <Menu className="size-5" />}
                </button>
            </div>

            {open && (
                <div className="mx-auto mt-3 max-w-7xl rounded-3xl bg-white p-4 text-slate-800 shadow-xl md:hidden">
                    {links.map((l) => (
                        <button key={l.id} onClick={() => go(l.id)} className="block w-full rounded-xl px-4 py-3 text-left hover:bg-blue-50">{l.label}</button>
                    ))}
                    <div className="mt-2 flex gap-2 border-t pt-3">
                        {user ? (
                            <Link to="/dashboard" className="flex-1 rounded-full bg-blue-600 py-3 text-center text-white">Dashboard</Link>
                        ) : (
                            <>
                                <Link to="/login" className="flex-1 rounded-full border py-3 text-center">Sign in</Link>
                                <Link to="/register" className="flex-1 rounded-full bg-blue-600 py-3 text-center text-white">Get started</Link>
                            </>
                        )}
                    </div>
                </div>
            )}
        </header>
    );
}
