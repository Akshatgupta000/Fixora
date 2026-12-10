import { Link, Outlet } from 'react-router-dom';

export default function AuthLayout() {
    return (
        <div
            className="relative flex min-h-screen flex-col items-center justify-center overflow-x-hidden px-4 py-10"
            style={{
                background:
                    'radial-gradient(60rem 30rem at 85% -5%, rgba(255,255,255,.92), transparent 60%), radial-gradient(45rem 25rem at 0% 20%, rgba(224,242,254,.92), transparent 65%), linear-gradient(180deg, #DBEAFE 0%, #E0F2FE 45%, #F0F9FF 78%, #EFF6FF 100%)',
            }}
        >
            {/* Subtle atmospheric cloud-like highlights */}
            <div
                aria-hidden="true"
                className="pointer-events-none absolute -top-20 left-1/4 h-72 w-[34rem] rounded-full opacity-55"
                style={{
                    background:
                        'radial-gradient(closest-side, rgba(255,255,255,0.85), rgba(255,255,255,0))',
                }}
            />

            <div className="relative w-full max-w-2xl">
                <div className="mb-8 text-center">
                    <Link to="/" className="inline-flex flex-col items-center group">
                        <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-2xl bg-white p-1.5 shadow-[0_10px_25px_-8px_rgba(29,78,216,0.25)] transition-transform group-hover:-translate-y-0.5">
                            <img src="/logo.png" alt="Fixora logo" className="h-full w-full object-contain" />
                        </div>
                        <span className="font-serif text-3xl tracking-tight text-blue-950">Fixora</span>
                    </Link>
                    <p className="mt-1 text-sm text-slate-600">From Problems to Progress.</p>
                </div>

                <Outlet />

                <footer className="mt-8 text-center text-xs text-slate-500">
                    <Link to="/" className="font-medium text-blue-800 hover:underline">
                        &larr; Back to Fixora home
                    </Link>
                </footer>
            </div>
        </div>
    );
}
