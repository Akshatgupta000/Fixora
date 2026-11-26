import { useEffect, useState } from 'react';
import api from '@/services/api';
import { useAuthStore } from '@/store/auth';
import { toast } from 'sonner';
import { Brain, RefreshCw, TrendingUp, TrendingDown, Minus, AlertTriangle } from 'lucide-react';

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

interface AnalyticsData {
    prioritized_topics: FeedbackTopic[];
    insights: {
        total_feedback: number;
        analyzed_feedback: number;
        top_concerns: string[];
        sentiment_distribution: { positive: number; negative: number; neutral: number };
        urgency_distribution: { critical: number; high: number; medium: number; low: number };
        department_workload: Record<string, number>;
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

const trendIcon = (t: string) =>
    t === 'up' ? <TrendingUp className="h-4 w-4 text-red-500" />
    : t === 'down' ? <TrendingDown className="h-4 w-4 text-green-500" />
    : <Minus className="h-4 w-4 text-gray-400" />;

export default function AnalyticsPage() {
    const { user } = useAuthStore();
    const [data, setData] = useState<AnalyticsData | null>(null);
    const [loading, setLoading] = useState(true);
    const [generating, setGenerating] = useState(false);

    const fetchAnalytics = () => {
        setLoading(true);
        api.get('/api/v1/analytics')
            .then((r) => setData(r.data))
            .catch(console.error)
            .finally(() => setLoading(false));
    };

    useEffect(() => { fetchAnalytics(); }, []);

    const handleGenerate = async () => {
        setGenerating(true);
        try {
            await api.post('/api/v1/analytics/generate-ai');
            toast.success('AI analysis started! Refreshing shortly…');
            setTimeout(fetchAnalytics, 3000);
        } catch (err: any) {
            toast.error(err.response?.data?.detail ?? 'Failed to start AI analysis.');
        } finally {
            setGenerating(false);
        }
    };

    if (loading) {
        return (
            <div className="p-8 flex justify-center items-center h-full">
                <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary" />
            </div>
        );
    }

    const ins = data?.insights;
    const rec = data?.ai_recommendations;

    return (
        <div className="p-8 space-y-6">
            <div className="flex items-center justify-between">
                <div>
                    <h1 className="text-2xl font-bold flex items-center gap-2">
                        <Brain className="h-6 w-6" /> AI Analytics
                    </h1>
                    {data?.generated_at && (
                        <p className="text-xs text-muted-foreground mt-1">
                            Generated {new Date(data.generated_at).toLocaleString()}
                            {data.is_cached && ' · cached'}
                            {data.ai_generated && ' · AI-enhanced'}
                        </p>
                    )}
                </div>
                <button
                    onClick={handleGenerate}
                    disabled={generating}
                    className="flex items-center gap-2 bg-primary text-primary-foreground px-4 py-2 rounded-md text-sm font-medium hover:bg-primary/90 disabled:opacity-50 transition-colors"
                >
                    <RefreshCw className={`h-4 w-4 ${generating ? 'animate-spin' : ''}`} />
                    {generating ? 'Running…' : 'Generate AI Report'}
                </button>
            </div>

            {data?.needs_ai_generation && (
                <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4 flex items-center gap-3">
                    <AlertTriangle className="h-5 w-5 text-yellow-600 shrink-0" />
                    <p className="text-sm text-yellow-800">
                        No AI analysis cached yet. Click "Generate AI Report" for full insights.
                    </p>
                </div>
            )}

            {/* Overview stats */}
            {ins && (
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                    {[
                        { label: 'Total Feedback', value: ins.total_feedback },
                        { label: 'Analyzed', value: ins.analyzed_feedback },
                        { label: 'Positive', value: `${ins.sentiment_distribution.positive ?? 0}%` },
                        { label: 'Critical', value: ins.urgency_distribution.critical ?? 0 },
                    ].map(({ label, value }) => (
                        <div key={label} className="bg-card border rounded-xl p-4">
                            <p className="text-xs text-muted-foreground mb-1">{label}</p>
                            <p className="text-2xl font-bold">{value}</p>
                        </div>
                    ))}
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
                                        <div className="flex items-center gap-4 text-xs">
                                            <span>Priority: <strong>{Math.round(topic.priority_score * 10) / 10}</strong></span>
                                            <span>Urgency: <strong>{Math.round(topic.urgency_score * 10) / 10}</strong></span>
                                            <span>Freq: <strong>{topic.frequency}</strong></span>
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
                        { title: '🚨 Immediate Actions', items: rec.immediate_actions },
                        { title: '📈 Long-term Strategies', items: rec.long_term_strategies },
                        { title: '💰 Resource Allocation', items: rec.resource_allocation },
                        { title: '📣 Communication Strategies', items: rec.communication_strategies },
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

            {/* Department workload */}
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
        </div>
    );
}

