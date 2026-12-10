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
        <img
            src="/logo.png"
            alt="Fixora logo"
            className={`${className} object-contain`}
        />
    );
}
