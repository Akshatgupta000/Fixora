import { Link } from 'react-router-dom';
import {
    ArrowLeft,
    Building2,
    Calendar,
    ExternalLink,
    FileText,
    MapPin,
    Tag,
    User,
    X,
} from 'lucide-react';
import { StatusBadge } from '@/components/ui/FixoraUI';
import { capitalize, formatDateTime } from '@/lib/utils';
import { getUrgencyStyle, type MapFeedback } from './types';

function SentimentPill({ sentiment }: { sentiment: string | null | undefined }) {
    if (!sentiment) return null;
    const normalized = sentiment.toLowerCase();
    const cls =
        normalized === 'negative'
            ? 'bg-rose-50 text-rose-700 ring-rose-200 dark:bg-rose-950/40 dark:text-rose-300 dark:ring-rose-800'
            : normalized === 'positive'
              ? 'bg-emerald-50 text-emerald-700 ring-emerald-200 dark:bg-emerald-950/40 dark:text-emerald-300 dark:ring-emerald-800'
              : 'bg-slate-100 text-slate-700 ring-slate-200 dark:bg-slate-800 dark:text-slate-300 dark:ring-slate-700';

    return (
        <span className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-[11px] font-medium ring-1 ring-inset ${cls}`}>
            {capitalize(normalized)}
        </span>
    );
}

export function IssueSidePanel({
    issues,
    selectedIssue,
    onSelectIssue,
    onClearSelection,
    onCloseMobile,
}: {
    issues: MapFeedback[];
    selectedIssue: MapFeedback | null;
    onSelectIssue: (issue: MapFeedback) => void;
    onClearSelection: () => void;
    onCloseMobile?: () => void;
}) {
    if (selectedIssue) {
        const urgency = getUrgencyStyle(selectedIssue.urgency_level);
        const keywords = selectedIssue.analysis?.keywords ?? [];

        return (
            <aside className="flex h-full flex-col bg-white/95 backdrop-blur-md dark:bg-slate-900/95">
                {/* Panel Header */}
                <div className="flex items-center justify-between gap-2 border-b border-blue-100 px-4 py-3 dark:border-slate-800">
                    <button
                        type="button"
                        onClick={onClearSelection}
                        className="inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-medium text-blue-700 transition hover:bg-blue-50 dark:text-blue-300 dark:hover:bg-slate-800"
                    >
                        <ArrowLeft className="h-3.5 w-3.5" />
                        All issues ({issues.length})
                    </button>
                    {onCloseMobile && (
                        <button
                            type="button"
                            onClick={onCloseMobile}
                            aria-label="Close issue panel"
                            className="rounded-full p-1.5 text-slate-500 hover:bg-slate-100 lg:hidden dark:text-slate-400 dark:hover:bg-slate-800"
                        >
                            <X className="h-4 w-4" />
                        </button>
                    )}
                </div>

                {/* Scrollable Body */}
                <div className="flex-1 space-y-4 overflow-y-auto p-4">
                    {selectedIssue.image_url && (
                        <img
                            src={selectedIssue.image_url}
                            alt={selectedIssue.title}
                            className="h-44 w-full rounded-2xl border border-slate-200/80 object-cover dark:border-slate-700"
                        />
                    )}

                    <div>
                        <div className="mb-2 flex flex-wrap items-center gap-1.5">
                            <span
                                className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-[11px] font-semibold ring-1 ring-inset ${urgency.bgClass} ${urgency.textClass} ${urgency.ringClass}`}
                            >
                                <span
                                    className="h-1.5 w-1.5 rounded-full"
                                    style={{ backgroundColor: urgency.color }}
                                />
                                {urgency.label} Urgency
                            </span>
                            <StatusBadge status={selectedIssue.status} />
                            <SentimentPill sentiment={selectedIssue.sentiment} />
                        </div>

                        <h2 className="font-serif text-xl font-medium leading-snug text-blue-950 dark:text-slate-100">
                            {selectedIssue.title}
                        </h2>

                        {selectedIssue.location && (
                            <p className="mt-1.5 flex items-start gap-1.5 text-xs text-slate-600 dark:text-slate-400">
                                <MapPin className="mt-0.5 h-3.5 w-3.5 shrink-0 text-blue-600 dark:text-blue-400" />
                                <span>{selectedIssue.location}</span>
                            </p>
                        )}
                    </div>

                    {/* Metadata grid */}
                    <div className="grid grid-cols-1 gap-2 rounded-2xl border border-blue-100/80 bg-blue-50/40 p-3 text-xs dark:border-slate-800 dark:bg-slate-800/50">
                        <div className="flex items-center justify-between gap-2">
                            <span className="inline-flex items-center gap-1.5 text-slate-500 dark:text-slate-400">
                                <Building2 className="h-3.5 w-3.5" /> Department
                            </span>
                            <span className="font-medium text-slate-800 dark:text-slate-200">
                                {selectedIssue.department_assigned || 'Unassigned'}
                            </span>
                        </div>
                        <div className="flex items-center justify-between gap-2">
                            <span className="inline-flex items-center gap-1.5 text-slate-500 dark:text-slate-400">
                                <User className="h-3.5 w-3.5" /> Reported by
                            </span>
                            <span className="font-medium text-slate-800 dark:text-slate-200">
                                {selectedIssue.user?.name || 'Anonymous'}
                            </span>
                        </div>
                        <div className="flex items-center justify-between gap-2">
                            <span className="inline-flex items-center gap-1.5 text-slate-500 dark:text-slate-400">
                                <Calendar className="h-3.5 w-3.5" /> Reported on
                            </span>
                            <span className="font-medium text-slate-800 dark:text-slate-200">
                                {formatDateTime(selectedIssue.created_at) || 'Unknown'}
                            </span>
                        </div>
                    </div>

                    {/* AI Summary */}
                    {selectedIssue.analysis?.summary && (
                        <div className="rounded-2xl border border-blue-200/70 bg-gradient-to-br from-blue-50/90 to-indigo-50/60 p-3.5 dark:border-blue-900/60 dark:from-blue-950/40 dark:to-indigo-950/30">
                            <div className="mb-1.5 flex items-center gap-1.5 text-xs font-semibold text-blue-900 dark:text-blue-300">
                                <FileText className="h-3.5 w-3.5 text-blue-600 dark:text-blue-400" />
                                AI Intelligence Summary
                            </div>
                            <p className="text-xs leading-relaxed text-slate-700 dark:text-slate-300">
                                {selectedIssue.analysis.summary}
                            </p>
                        </div>
                    )}

                    {/* Description */}
                    <div>
                        <h3 className="mb-1 text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
                            Citizen Description
                        </h3>
                        <p className="whitespace-pre-line text-sm leading-relaxed text-slate-700 dark:text-slate-300">
                            {selectedIssue.body}
                        </p>
                    </div>

                    {/* Tags */}
                    {keywords.length > 0 && (
                        <div>
                            <h3 className="mb-1.5 flex items-center gap-1 text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
                                <Tag className="h-3 w-3" /> AI Tags
                            </h3>
                            <div className="flex flex-wrap gap-1.5">
                                {keywords.map((tag) => (
                                    <span
                                        key={tag}
                                        className="rounded-full bg-slate-100 px-2.5 py-0.5 text-[11px] font-medium text-slate-700 dark:bg-slate-800 dark:text-slate-300"
                                    >
                                        #{tag}
                                    </span>
                                ))}
                            </div>
                        </div>
                    )}
                </div>

                {/* Footer CTA */}
                <div className="border-t border-blue-100 p-4 dark:border-slate-800">
                    <Link
                        to={`/feedback/${selectedIssue.id}`}
                        className="inline-flex w-full items-center justify-center gap-2 rounded-full bg-blue-700 px-4 py-2.5 text-sm font-semibold text-white shadow-xs transition hover:bg-blue-800 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600"
                    >
                        View Full Report
                        <ExternalLink className="h-4 w-4" />
                    </Link>
                </div>
            </aside>
        );
    }

    // List mode when no issue is selected
    return (
        <aside className="flex h-full flex-col bg-white/95 backdrop-blur-md dark:bg-slate-900/95">
            <div className="flex items-center justify-between border-b border-blue-100 px-4 py-3 dark:border-slate-800">
                <div>
                    <h2 className="font-serif text-lg font-medium text-blue-950 dark:text-slate-100">
                        Mapped Issues
                    </h2>
                    <p className="text-xs text-slate-500 dark:text-slate-400">
                        Select an issue to focus on the map
                    </p>
                </div>
                {onCloseMobile && (
                    <button
                        type="button"
                        onClick={onCloseMobile}
                        aria-label="Close issue panel"
                        className="rounded-full p-1.5 text-slate-500 hover:bg-slate-100 lg:hidden dark:text-slate-400 dark:hover:bg-slate-800"
                    >
                        <X className="h-4 w-4" />
                    </button>
                )}
            </div>

            <div className="flex-1 divide-y divide-slate-100 overflow-y-auto dark:divide-slate-800">
                {issues.length === 0 ? (
                    <div className="p-6 text-center text-sm text-slate-500 dark:text-slate-400">
                        No mapped issues match your current filters.
                    </div>
                ) : (
                    issues.map((issue) => {
                        const urgency = getUrgencyStyle(issue.urgency_level);
                        return (
                            <button
                                key={issue.id}
                                type="button"
                                onClick={() => onSelectIssue(issue)}
                                className="flex w-full flex-col gap-1.5 px-4 py-3 text-left transition hover:bg-blue-50/60 dark:hover:bg-slate-800/60"
                            >
                                <div className="flex items-center justify-between gap-2">
                                    <span className="inline-flex items-center gap-1.5 text-[11px] font-semibold text-slate-700 dark:text-slate-300">
                                        <span
                                            className="h-2 w-2 rounded-full"
                                            style={{ backgroundColor: urgency.color }}
                                        />
                                        {urgency.label}
                                    </span>
                                    <StatusBadge status={issue.status} />
                                </div>
                                <p className="line-clamp-1 text-sm font-medium text-blue-950 dark:text-slate-100">
                                    {issue.title}
                                </p>
                                <div className="flex items-center justify-between gap-2 text-[11px] text-slate-500 dark:text-slate-400">
                                    <span className="truncate">
                                        {issue.location || issue.department_assigned || 'Location pinned'}
                                    </span>
                                    <span className="shrink-0">{formatDateTime(issue.created_at)}</span>
                                </div>
                            </button>
                        );
                    })
                )}
            </div>
        </aside>
    );
}

