export interface MapFeedback {
    id: number;
    title: string;
    body: string;
    location: string | null;
    feedback_type: string;
    latitude: number;
    longitude: number;
    sentiment: string | null;
    urgency_level: string | null;
    department_assigned: string | null;
    status: string;
    image_url?: string | null;
    created_at: string;
    user: { name: string };
    analysis?: {
        summary?: string | null;
        keywords?: string[];
    };
}

export type DateRangePreset = 'all' | '7d' | '30d' | '90d' | 'custom';

export interface MapFilters {
    search: string;
    department: string;
    status: string;
    urgency: string;
    sentiment: string;
    dateRange: DateRangePreset;
    dateFrom: string;
    dateTo: string;
}

export const DEFAULT_MAP_FILTERS: MapFilters = {
    search: '',
    department: 'all',
    status: 'all',
    urgency: 'all',
    sentiment: 'all',
    dateRange: 'all',
    dateFrom: '',
    dateTo: '',
};

export interface UrgencyStyle {
    label: string;
    color: string;
    bgClass: string;
    textClass: string;
    ringClass: string;
    weight: number;
    rank: number;
}

export const URGENCY_STYLES: Record<string, UrgencyStyle> = {
    critical: {
        label: 'Critical',
        color: '#dc2626',
        bgClass: 'bg-rose-50 dark:bg-rose-950/40',
        textClass: 'text-rose-700 dark:text-rose-300',
        ringClass: 'ring-rose-200 dark:ring-rose-800',
        weight: 1.0,
        rank: 4,
    },
    high: {
        label: 'High',
        color: '#ea580c',
        bgClass: 'bg-orange-50 dark:bg-orange-950/40',
        textClass: 'text-orange-700 dark:text-orange-300',
        ringClass: 'ring-orange-200 dark:ring-orange-800',
        weight: 0.8,
        rank: 3,
    },
    medium: {
        label: 'Medium',
        color: '#d97706',
        bgClass: 'bg-amber-50 dark:bg-amber-950/40',
        textClass: 'text-amber-700 dark:text-amber-300',
        ringClass: 'ring-amber-200 dark:ring-amber-800',
        weight: 0.55,
        rank: 2,
    },
    low: {
        label: 'Low',
        color: '#16a34a',
        bgClass: 'bg-emerald-50 dark:bg-emerald-950/40',
        textClass: 'text-emerald-700 dark:text-emerald-300',
        ringClass: 'ring-emerald-200 dark:ring-emerald-800',
        weight: 0.35,
        rank: 1,
    },
};

export const DEFAULT_URGENCY_STYLE: UrgencyStyle = {
    label: 'Unspecified',
    color: '#2563eb',
    bgClass: 'bg-blue-50 dark:bg-blue-950/40',
    textClass: 'text-blue-700 dark:text-blue-300',
    ringClass: 'ring-blue-200 dark:ring-blue-800',
    weight: 0.45,
    rank: 0,
};

export function getUrgencyStyle(urgency: string | null | undefined): UrgencyStyle {
    if (!urgency) return DEFAULT_URGENCY_STYLE;
    return URGENCY_STYLES[urgency.toLowerCase()] ?? DEFAULT_URGENCY_STYLE;
}

export function parseIssueDate(dateStr: string): Date | null {
    if (!dateStr) return null;
    // Backend returns "YYYY-MM-DD HH:MM:SS"; normalize space to 'T' for reliable parsing
    const normalized = dateStr.includes(' ') && !dateStr.includes('T')
        ? dateStr.replace(' ', 'T')
        : dateStr;
    const d = new Date(normalized);
    return Number.isNaN(d.getTime()) ? null : d;
}

