import type { CSSProperties } from 'react';

export function Cloud({ className, style }: { className?: string; style?: CSSProperties }) {
    return <div aria-hidden className={`cloud ${className ?? ''}`} style={style} />;
}

export function PaperPlane({ className }: { className?: string }) {
    return (
        <svg aria-hidden viewBox="0 0 160 90" className={className} fill="none">
            <path d="M4 38 156 4 72 86 62 52 4 38Z" fill="#fff" />
            <path d="M62 52 156 4 70 60 62 52Z" fill="#cfe0f7" />
            <path d="M62 52 72 86 82 64 62 52Z" fill="#a9c6ee" />
            <path d="M4 38 62 52 156 4 4 38Z" stroke="#fff" strokeWidth="1" />
        </svg>
    );
}

export function LogoMark({ className = 'size-7' }: { className?: string }) {
    return (
        <svg aria-hidden viewBox="0 0 32 32" className={className} fill="none">
            <circle cx="16" cy="16" r="15" fill="currentColor" opacity=".15" />
            <path d="M16 5a8 8 0 0 0-8 8c0 6 8 14 8 14s8-8 8-14a8 8 0 0 0-8-8Z" fill="currentColor" />
            <path d="m12.5 13.2 2.5 2.5 4.5-4.7" stroke="#2563eb" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    );
}
