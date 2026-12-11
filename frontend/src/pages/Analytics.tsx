import { useCallback, useEffect, useRef, useState } from 'react';
import api, { invalidateApiCache } from '@/services/api';
import { useAuthStore } from '@/store/auth';
import { toast } from 'sonner';
import {
    AlertCircle,
    AlertTriangle,
    BarChart3,
    Clock,
    Download,
    Inbox,
    MapPin,
    Minus,
    RefreshCw,
    Trash2,
    TrendingDown,
    TrendingUp,
} from 'lucide-react';

interface FeedbackTopic {
    id: string;
    topic: string;
    category: string;
    description: string;
    urgency_score: number;
    sentiment_score: number;
    frequency: number;
    priority_score: number;
    department: string;
    feedback_count: number;
    locations: string[];
    trend: 'up' | 'down' | 'stable';
    recommended_action: string;
    ai_summary: string;
    related_keywords: string[];
}

interface LocationHotspot {
    location: string;
    count: number;
    avg_urgency: number;
}

interface AnalyticsData {
    prioritized_topics: FeedbackTopic[];
    insights: {
        total_feedback: number;
        analyzed_feedback: number;
        top_concerns: string[];
        sentiment_distribution: { positive: number; negative: number; neutral: number };
        sentiment_percentages?: { positive: number; negative: number; neutral: number };
        urgency_distribution: { critical: number; high: number; medium: number; low: number };
        department_workload: Record<string, number>;
        location_hotspots?: LocationHotspot[];
    };
    ai_recommendations: {
        immediate_actions: string[];
        long_term_strategies: string[];
        resource_allocation: string[];
        communication_strategies: string[];
    };
    performance_metrics: {
        response_time: number;
        resolution_rate: number;
        citizen_satisfaction: number;
        engagement_rate: number;
    };
    generated_at: string;
    is_cached?: boolean;
    ai_generated?: boolean;
    needs_ai_generation?: boolean;
}

interface JobProgress {
    progress: number;
    message: string;
    status: 'pending' | 'processing' | 'running' | 'completed' | 'failed' | string;
    started_at?: string;
    completed_at?: string;
    failed_at?: string;
}

const JOB_STATUS_KEY = 'ai_analytics_status';

const trendIcon = (t: string) =>
    t === 'up' ? (
        <TrendingUp className="h-4 w-4 text-red-500" />
    ) : t === 'down' ? (
        <TrendingDown className="h-4 w-4 text-green-500" />
    ) : (
        <Minus className="h-4 w-4 text-gray-400" />
    );

export default function AnalyticsPage() {
    const { user } = useAuthStore();
    const isOfficerOrAdmin = user?.role === 'admin';

    const [data, setData] = useState<AnalyticsData | null>(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);
    const [generating, setGenerating] = useState(false);
    const [clearing, setClearing] = useState(false);
    const [jobProgress, setJobProgress] = useState<JobProgress | null>(null);

    const pollTimerRef = useRef<number | null>(null);

    const stopPolling = useCallback(() => {
        if (pollTimerRef.current !== null) {
            window.clearTimeout(pollTimerRef.current);
            pollTimerRef.current = null;
        }
    }, []);

    useEffect(() => () => stopPolling(), [stopPolling]);

    const fetchAnalytics = useCallback(async () => {
        setLoading(true);
        setError(null);
        try {
            const res = await api.get<AnalyticsData>('/api/v1/analytics');
            setData(res.data);
        } catch (err: unknown) {
            const detail = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
            const msg = typeof detail === 'string' ? detail : 'Failed to load analytics data.';
            setError(msg);
            toast.error(msg);
        } finally {
            setLoading(false);
        }
    }, []);

    useEffect(() => {
        fetchAnalytics();
    }, [fetchAnalytics]);

    const pollJobProgress = useCallback(
        async (attempt = 0) => {
            if (attempt >= 40) {
                stopPolling();
                setGenerating(false);
                setJobProgress({
                    progress: 0,
                    status: 'failed',
                    message: 'AI report generation timed out while waiting for completion. You can retry safely.',
                });
                toast.error('AI report generation timed out. You can retry safely.');
                return;
            }
            try {
                const { data: prog } = await api.get<JobProgress>(`/api/v1/job-progress/${JOB_STATUS_KEY}`);
                setJobProgress(prog);

                if (prog.status === 'completed') {
                    stopPolling();
                    setGenerating(false);
                    invalidateApiCache('/api/v1/analytics');
                    toast.success(prog.message || 'AI analytics report generated!');
                    await fetchAnalytics();
                    return;
                }
                if (prog.status === 'failed') {
                    stopPolling();
                    setGenerating(false);
                    toast.error(prog.message || 'AI report generation failed.');
                    return;
                }
                pollTimerRef.current = window.setTimeout(() => {
                    pollJobProgress(attempt + 1);
                }, 1500);
            } catch {
                stopPolling();
                setGenerating(false);
                setJobProgress({
                    progress: 0,
                    status: 'failed',
                    message: 'Unable to check AI report generation progress. Please retry.',
                });
                toast.error('Unable to check AI report generation progress.');
            }
        },
        [fetchAnalytics, stopPolling]
    );

    useEffect(() => {
        if (!isOfficerOrAdmin) return;
        api.get<JobProgress>(`/api/v1/job-progress/${JOB_STATUS_KEY}`)
            .then(({ data: prog }) => {
                if (prog.status === 'processing' || prog.status === 'running') {
                    setGenerating(true);
                    setJobProgress(prog);
                    pollTimerRef.current = window.setTimeout(() => {
                        pollJobProgress(0);
                    }, 1500);
                } else if (prog.status === 'failed') {
                    setJobProgress(prog);
                }
            })
            .catch(() => {
                // Non-fatal on mount
            });
    }, [isOfficerOrAdmin, pollJobProgress]);

    const handleGenerate = async () => {
        stopPolling();
        setGenerating(true);
        setJobProgress({ progress: 10, message: 'Starting AI analysis…', status: 'pending' });
        try {
            const res = await api.post<{ message: string }>('/api/v1/analytics/generate-ai');
            toast.info(res.data?.message || 'AI analysis started…');
            pollTimerRef.current = window.setTimeout(() => {
                pollJobProgress(0);
            }, 800);
        } catch (err: unknown) {
            setGenerating(false);
            setJobProgress(null);
            const detail = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
            toast.error(typeof detail === 'string' ? detail : 'Failed to start AI analysis.');
        }
    };

    const handleClearCache = async () => {
        setClearing(true);
        try {
            const res = await api.post<{ message: string }>('/api/v1/analytics/clear-cache');
            invalidateApiCache('/api/v1/analytics');
            toast.success(res.data?.message || 'Analytics cache cleared');
            setJobProgress(null);
            await fetchAnalytics();
        } catch (err: unknown) {
            const detail = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
            toast.error(typeof detail === 'string' ? detail : 'Failed to clear analytics cache.');
        } finally {
            setClearing(false);
        }
    };

    if (loading) {
        return (
            <div className="p-8 flex justify-center items-center h-full">
                <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary" />
            </div>
        );
    }

    if (error && !data) {
        return (
            <div className="p-8">
                <div className="bg-card border border-red-200 rounded-xl p-10 text-center flex flex-col items-center gap-3 text-red-600">
                    <AlertCircle className="h-8 w-8" />
                    <p className="text-sm font-medium">{error}</p>
                    <button
                        onClick={fetchAnalytics}
                        className="flex items-center gap-1.5 text-sm border border-red-300 px-3 py-1.5 rounded-md hover:bg-red-50"
                    >
                        <RefreshCw className="h-4 w-4" /> Retry
                    </button>
                </div>
            </div>
        );
    }

    const ins = data?.insights;
    const rec = data?.ai_recommendations;
    const perf = data?.performance_metrics;
    const totalFeedback = ins?.total_feedback ?? 0;

    const positivePct =
        ins?.sentiment_percentages?.positive ??
        (ins && ins.analyzed_feedback > 0
            ? Math.round((ins.sentiment_distribution.positive / ins.analyzed_feedback) * 1000) / 10
            : 0);

    const handleDownloadReport = () => {
        if (!data) return;
        const lines: string[] = [
            '# Fixora — Admin AI Analytics Report',
            `Generated: ${new Date(data.generated_at).toLocaleString()}`,
            `Mode: ${data.ai_generated ? 'AI-Enhanced' : 'Database Snapshot'}`,
            '',
            '## Overview',
            `- Total Feedback: ${ins?.total_feedback ?? 0}`,
            `- Analyzed Feedback: ${ins?.analyzed_feedback ?? 0}`,
            `- Positive Sentiment: ${positivePct}%`,
            `- Resolution Rate: ${perf?.resolution_rate ?? 0}%`,
            '',
            '## Prioritized Topics',
            ...(data.prioritized_topics || []).map(
                (t, idx) =>
                    `${idx + 1}. **${t.topic}** (${t.department}) — Priority: ${Math.round(t.priority_score * 10) / 10}, Submissions: ${t.feedback_count}\n   ${t.ai_summary || t.description || ''}`
            ),
            '',
            '## Recommendations',
            '### Immediate Actions',
            ...(rec?.immediate_actions || []).map((a) => `- ${a}`),
            '### Long-term Strategies',
            ...(rec?.long_term_strategies || []).map((a) => `- ${a}`),
            '### Resource Allocation',
            ...(rec?.resource_allocation || []).map((a) => `- ${a}`),
            '### Communication Strategies',
            ...(rec?.communication_strategies || []).map((a) => `- ${a}`),
        ];
        const blob = new Blob([lines.join('\n')], { type: 'text/markdown;charset=utf-8' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `fixora-ai-analytics-${new Date().toISOString().slice(0, 10)}.md`;
        a.click();
        URL.revokeObjectURL(url);
        toast.success('Analytics report downloaded.');
    };

    const hasFeedback = totalFeedback > 0;

    return (
        <div className="p-4 sm:p-8 space-y-6">
            {/* Header */}
            <div className="flex flex-wrap items-center justify-between gap-4">
                <div>
                    <h1 className="text-2xl font-bold flex items-center gap-2">
                        <BarChart3 className="h-6 w-6" /> AI Analytics
                    </h1>
                    {data?.generated_at && (
                        <p className="text-xs text-muted-foreground mt-1">
                            Generated {new Date(data.generated_at).toLocaleString()}
                            {data.is_cached && ' · cached'}
                            {data.ai_generated && ' · AI-enhanced'}
                        </p>
                    )}
                </div>

                {isOfficerOrAdmin && (
                    <div className="flex flex-wrap items-center gap-2">
                        <button
                            onClick={handleClearCache}
                            disabled={clearing || generating}
                            className="flex items-center gap-1.5 border px-3 py-2 rounded-md text-sm hover:bg-muted disabled:opacity-50 transition-colors"
                        >
                            <Trash2 className="h-4 w-4" />
                            {clearing ? 'Clearing…' : 'Clear Cache'}
                        </button>
                        <button
                            onClick={handleDownloadReport}
                            disabled={!hasFeedback || generating}
                            className="flex items-center gap-1.5 border px-3 py-2 rounded-md text-sm hover:bg-muted disabled:opacity-50 transition-colors"
                        >
                            <Download className="h-4 w-4" />
                            Export Report
                        </button>
                        <button
                            onClick={handleGenerate}
                            disabled={generating || !hasFeedback}
                            title={!hasFeedback ? 'Submit citizen feedback before generating an AI report' : undefined}
                            className="flex items-center gap-2 bg-primary text-primary-foreground px-4 py-2 rounded-md text-sm font-medium hover:bg-primary/90 disabled:opacity-50 transition-colors"
                        >
                            <RefreshCw className={`h-4 w-4 ${generating ? 'animate-spin' : ''}`} />
                            {generating ? 'Running…' : 'Generate AI Report'}
                        </button>
                    </div>
                )}
            </div>

            {/* Job progress banner */}
            {jobProgress && (generating || jobProgress.status === 'failed') && (
                <div
                    className={`rounded-lg border p-4 space-y-2 ${
                        jobProgress.status === 'failed'
                            ? 'bg-red-50 border-red-200 text-red-800'
                            : 'bg-blue-50 border-blue-200 text-blue-900'
                    }`}
                >
                    <div className="flex items-center justify-between text-xs font-medium gap-3">
                        <span>{jobProgress.message}</span>
                        <div className="flex items-center gap-2 shrink-0">
                            {jobProgress.status === 'failed' && isOfficerOrAdmin && hasFeedback && !generating && (
                                <button
                                    type="button"
                                    onClick={handleGenerate}
                                    className="px-2.5 py-1 rounded border border-red-300 bg-white text-red-700 hover:bg-red-100 text-xs font-medium"
                                >
                                    Retry Generate AI
                                </button>
                            )}
                            <span>{jobProgress.progress}%</span>
                        </div>
                    </div>
                    <div className="w-full bg-white/70 rounded-full h-2 overflow-hidden">
                        <div
                            className={`h-2 rounded-full transition-all ${
                                jobProgress.status === 'failed' ? 'bg-red-500' : 'bg-blue-600'
                            }`}
                            style={{ width: `${Math.min(100, Math.max(0, jobProgress.progress))}%` }}
                        />
                    </div>
                </div>
            )}

            {/* Empty State when total_feedback === 0 */}
            {!hasFeedback ? (
                <div className="bg-card border rounded-xl p-12 text-center flex flex-col items-center gap-3">
                    <Inbox className="h-12 w-12 text-muted-foreground/40" />
                    <h2 className="text-lg font-semibold">No citizen feedback available yet</h2>
                    <p className="text-sm text-muted-foreground max-w-md">
                        Analytics, prioritized civic topics, urgency distributions, and AI-grounded recommendations will
                        appear automatically once citizens submit feedback.
                    </p>
                </div>
            ) : (
                <>
                    {data?.needs_ai_generation && isOfficerOrAdmin && (
                        <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4 flex items-center gap-3">
                            <AlertTriangle className="h-5 w-5 text-yellow-600 shrink-0" />
                            <p className="text-sm text-yellow-800">
                                Showing live database metrics. Click &ldquo;Generate AI Report&rdquo; to cache
                                AI-enhanced summaries and recommendations.
                            </p>
                        </div>
                    )}

                    {/* Overview stats */}
                    {ins && (
                        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                            {[
                                {
                                    label: 'Total Feedback',
                                    value: ins.total_feedback.toLocaleString(),
                                    sub: null,
                                },
                                {
                                    label: 'Analyzed',
                                    value: ins.analyzed_feedback.toLocaleString(),
                                    sub: `${ins.total_feedback > 0 ? Math.round((ins.analyzed_feedback / ins.total_feedback) * 100) : 0}% coverage`,
                                },
                                {
                                    label: 'Positive Sentiment',
                                    value: `${positivePct}%`,
                                    sub: `${ins.sentiment_distribution.positive} positive · ${ins.sentiment_distribution.negative} negative · ${ins.sentiment_distribution.neutral} neutral`,
                                },
                                {
                                    label: 'Critical Urgency',
                                    value: (ins.urgency_distribution.critical ?? 0).toLocaleString(),
                                    sub: `${ins.urgency_distribution.high ?? 0} high urgency`,
                                },
                            ].map(({ label, value, sub }) => (
                                <div key={label} className="bg-card border rounded-xl p-4">
                                    <p className="text-xs text-muted-foreground mb-1">{label}</p>
                                    <p className="text-2xl font-bold">{value}</p>
                                    {sub && <p className="text-[11px] text-muted-foreground mt-1">{sub}</p>}
                                </div>
                            ))}
                        </div>
                    )}

                    {/* Performance Metrics */}
                    {perf && (
                        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                            {[
                                { label: 'Avg Response Time', value: `${perf.response_time}h` },
                                { label: 'Resolution Rate', value: `${perf.resolution_rate}%` },
                                { label: 'Citizen Satisfaction', value: `${perf.citizen_satisfaction}%` },
                                { label: 'Engagement Rate', value: `${perf.engagement_rate}%` },
                            ].map(({ label, value }) => (
                                <div key={label} className="bg-card border rounded-xl p-4 flex items-center gap-3">
                                    <Clock className="h-5 w-5 text-muted-foreground shrink-0" />
                                    <div>
                                        <p className="text-xs text-muted-foreground">{label}</p>
                                        <p className="text-lg font-semibold">{value}</p>
                                    </div>
                                </div>
                            ))}
                        </div>
                    )}

                    {/* Sentiment & Urgency Distributions */}
                    {ins && (
                        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                            <div className="bg-card border rounded-xl p-6 space-y-3">
                                <h2 className="font-semibold text-sm">Sentiment Breakdown</h2>
                                {[
                                    { key: 'positive', label: 'Positive', color: 'bg-green-500' },
                                    { key: 'neutral', label: 'Neutral', color: 'bg-slate-400' },
                                    { key: 'negative', label: 'Negative', color: 'bg-red-500' },
                                ].map(({ key, label, color }) => {
                                    const count = ins.sentiment_distribution[key as keyof typeof ins.sentiment_distribution] ?? 0;
                                    const pct =
                                        ins.sentiment_percentages?.[key as keyof typeof ins.sentiment_distribution] ??
                                        (ins.analyzed_feedback > 0
                                            ? Math.round((count / ins.analyzed_feedback) * 1000) / 10
                                            : 0);
                                    return (
                                        <div key={key} className="flex items-center gap-3 text-xs">
                                            <span className="w-16 text-muted-foreground">{label}</span>
                                            <div className="flex-1 bg-muted rounded-full h-2">
                                                <div
                                                    className={`h-2 rounded-full ${color}`}
                                                    style={{ width: `${Math.min(100, pct)}%` }}
                                                />
                                            </div>
                                            <span className="w-20 text-right font-medium">
                                                {count} ({pct}%)
                                            </span>
                                        </div>
                                    );
                                })}
                            </div>

                            <div className="bg-card border rounded-xl p-6 space-y-3">
                                <h2 className="font-semibold text-sm">Urgency Distribution</h2>
                                {[
                                    { key: 'critical', label: 'Critical', color: 'bg-red-600' },
                                    { key: 'high', label: 'High', color: 'bg-orange-500' },
                                    { key: 'medium', label: 'Medium', color: 'bg-yellow-500' },
                                    { key: 'low', label: 'Low', color: 'bg-green-500' },
                                ].map(({ key, label, color }) => {
                                    const count = ins.urgency_distribution[key as keyof typeof ins.urgency_distribution] ?? 0;
                                    const pct = totalFeedback > 0 ? Math.round((count / totalFeedback) * 1000) / 10 : 0;
                                    return (
                                        <div key={key} className="flex items-center gap-3 text-xs">
                                            <span className="w-16 text-muted-foreground">{label}</span>
                                            <div className="flex-1 bg-muted rounded-full h-2">
                                                <div
                                                    className={`h-2 rounded-full ${color}`}
                                                    style={{ width: `${Math.min(100, pct)}%` }}
                                                />
                                            </div>
                                            <span className="w-20 text-right font-medium">
                                                {count} ({pct}%)
                                            </span>
                                        </div>
                                    );
                                })}
                            </div>
                        </div>
                    )}

                    {/* Prioritized topics */}
                    {data?.prioritized_topics && data.prioritized_topics.length > 0 && (
                        <div className="bg-card border rounded-xl p-6">
                            <h2 className="font-semibold mb-4">Prioritized Topics</h2>
                            <div className="space-y-4">
                                {data.prioritized_topics.map((topic, i) => (
                                    <div key={topic.id} className="border rounded-lg p-4 hover:border-primary/40 transition-colors">
                                        <div className="flex items-start gap-3">
                                            <span className="bg-primary text-primary-foreground text-xs font-bold w-6 h-6 rounded-full flex items-center justify-center shrink-0">
                                                {i + 1}
                                            </span>
                                            <div className="flex-1 min-w-0">
                                                <div className="flex items-center gap-2 flex-wrap mb-1">
                                                    <span className="font-semibold text-sm">{topic.topic}</span>
                                                    {trendIcon(topic.trend)}
                                                    <span className="text-xs bg-muted px-2 py-0.5 rounded-full">{topic.department}</span>
                                                    <span className="text-xs text-muted-foreground">{topic.feedback_count} submissions</span>
                                                </div>
                                                {topic.ai_summary && (
                                                    <p className="text-sm text-muted-foreground mb-2">{topic.ai_summary}</p>
                                                )}
                                                <div className="flex flex-wrap items-center gap-4 text-xs">
                                                    <span>Priority: <strong>{Math.round(topic.priority_score * 10) / 10}</strong></span>
                                                    <span>Urgency: <strong>{Math.round(topic.urgency_score * 10) / 10}</strong></span>
                                                    <span>Freq: <strong>{topic.frequency}</strong></span>
                                                    {topic.locations?.length > 0 && (
                                                        <span className="text-muted-foreground">
                                                            Locations: {topic.locations.join(', ')}
                                                        </span>
                                                    )}
                                                </div>
                                                {topic.related_keywords?.length > 0 && (
                                                    <div className="flex gap-1 flex-wrap mt-2">
                                                        {topic.related_keywords.slice(0, 5).map((kw) => (
                                                            <span key={kw} className="text-xs bg-muted px-1.5 py-0.5 rounded">#{kw}</span>
                                                        ))}
                                                    </div>
                                                )}
                                            </div>
                                        </div>
                                    </div>
                                ))}
                            </div>
                        </div>
                    )}

                    {/* AI Recommendations */}
                    {rec && (
                        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                            {[
                                { title: 'Immediate Actions', items: rec.immediate_actions },
                                { title: 'Long-term Strategies', items: rec.long_term_strategies },
                                { title: 'Resource Allocation', items: rec.resource_allocation },
                                { title: 'Communication Strategies', items: rec.communication_strategies },
                            ].map(({ title, items }) =>
                                items?.length > 0 ? (
                                    <div key={title} className="bg-card border rounded-xl p-5">
                                        <h3 className="font-semibold text-sm mb-3">{title}</h3>
                                        <ul className="space-y-2">
                                            {items.map((item, i) => (
                                                <li key={i} className="text-sm text-muted-foreground flex gap-2">
                                                    <span className="text-primary font-bold shrink-0">·</span>
                                                    {item}
                                                </li>
                                            ))}
                                        </ul>
                                    </div>
                                ) : null
                            )}
                        </div>
                    )}

                    {/* Department Workload & Location Hotspots */}
                    <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                        {ins?.department_workload && Object.keys(ins.department_workload).length > 0 && (
                            <div className="bg-card border rounded-xl p-6">
                                <h2 className="font-semibold mb-4">Department Workload</h2>
                                <div className="space-y-3">
                                    {Object.entries(ins.department_workload)
                                        .sort(([, a], [, b]) => b - a)
                                        .map(([dept, count]) => {
                                            const max = Math.max(...Object.values(ins.department_workload));
                                            return (
                                                <div key={dept} className="flex items-center gap-3">
                                                    <span className="text-sm w-40 truncate text-muted-foreground">{dept}</span>
                                                    <div className="flex-1 bg-muted rounded-full h-2">
                                                        <div
                                                            className="h-2 rounded-full bg-primary"
                                                            style={{ width: `${(count / max) * 100}%` }}
                                                        />
                                                    </div>
                                                    <span className="text-sm font-medium w-8 text-right">{count}</span>
                                                </div>
                                            );
                                        })}
                                </div>
                            </div>
                        )}

                        {ins?.location_hotspots && ins.location_hotspots.length > 0 && (
                            <div className="bg-card border rounded-xl p-6">
                                <h2 className="font-semibold mb-4 flex items-center gap-2">
                                    <MapPin className="h-4 w-4" /> Location Hotspots
                                </h2>
                                <div className="space-y-3">
                                    {ins.location_hotspots.map((loc) => (
                                        <div key={loc.location} className="flex items-center justify-between text-sm border-b last:border-b-0 pb-2 last:pb-0">
                                            <span className="font-medium truncate pr-4">{loc.location}</span>
                                            <div className="flex items-center gap-3 text-xs text-muted-foreground shrink-0">
                                                <span>{loc.count} reports</span>
                                                <span className="px-2 py-0.5 rounded bg-muted font-medium text-foreground">
                                                    Avg urgency: {loc.avg_urgency}/4
                                                </span>
                                            </div>
                                        </div>
                                    ))}
                                </div>
                            </div>
                        )}
                    </div>
                </>
            )}
        </div>
    );
}
