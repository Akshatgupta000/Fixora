import { SVGAttributes } from 'react';

export default function AppLogoIcon(props: SVGAttributes<SVGElement>) {
    return (
        <svg {...props} viewBox="0 0 48 48" xmlns="http://www.w3.org/2000/svg">
            <rect x="4" y="4" width="40" height="40" rx="12" fill="#2563EB" />
            <path d="M17 13.5V34.5" stroke="white" strokeWidth="5" strokeLinecap="round" />
            <path d="M17 15.5H31.5" stroke="white" strokeWidth="5" strokeLinecap="round" />
            <path d="M17 24H28" stroke="white" strokeWidth="5" strokeLinecap="round" />
            <circle cx="34" cy="34" r="5" fill="#22C55E" stroke="white" strokeWidth="2" />
        </svg>
    );
}
