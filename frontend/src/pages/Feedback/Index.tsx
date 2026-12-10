import { useEffect, useState, useCallback } from 'react';
import { Link } from 'react-router-dom';
import api from '@/services/api';
import { useAuthStore } from '@/store/auth';
import { toast } from 'sonner';
import { Plus, Filter, MessageSquare, ThumbsUp, Calendar, MapPin, Image as ImageIcon, Trash2 } from 'lucide-react';
import { formatDateTime } from '@/lib/utils';
import ReportProblemForm from '@/components/feedback/ReportProblemForm';
import type { FeedbackItem, PaginatedFeedbackResponse } from '@/types/feedback';

const typeColors: Record<string, string> = {
    complaint: 'bg-red-100 text-red-700',
    suggestion: 'bg-blue-100 text-blue-700',
    problem: 'bg-orange-100 text-orange-700',
    question: 'bg-purple-100 text-purple-700',
    praise: 'bg-green-100 text-green-700',
};

const urgencyColors: Record<string, string> = {
    critical: 'bg-red-500 text-white',
    high: 'bg-orange-400 text-white',
    medium: 'bg-yellow-300 text-yellow-900',
    low: 'bg-gray-200 text-gray-700',
};

export default function FeedbackPage() {
    const { user } = useAuthStore();
    const [feedbacks, setFeedbacks] = useState<FeedbackItem[]>([]);
    const [meta, setMeta] = useState({ current_page: 1, per_page: 10, last_page: 1, total: 0 });
    const [loading, setLoading] = useState(true);
    const [showForm, setShowForm] = useState(false);
    const [filters, setFilters] = useState({ type: '', status: '', search: '' });

    const fetchFeedback = useCallback(async (page = 1) => {
        setLoading(true);
        try {
            const params: Record<string, string | number> = { page, per_page: 10 };
            if (filters.type) params.feedback_type = filters.type;
            if (filters.status) params.status = filters.status;
            if (filters.search.trim()) params.search = filters.search.trim();
            const { data } = await api.get<PaginatedFeedbackResponse>('/api/v1/feedback', { params });
            setFeedbacks(data.data);
            setMeta(data.meta);
        } catch (err) {
            console.error(err);
            toast.error('Failed to load feedback reports.');
        } finally {
            setLoading(false);
        }
    }, [filters]);

    useEffect(() => {
        const timer = window.setTimeout(() => {
            void fetchFeedback(1);
        }, filters.search ? 250 : 0);
        return () => window.clearTimeout(timer);
    }, [fetchFeedback, filters.search]);

    const handleVote = async (id: number, vote: 'upvote' | 'downvote') => {
        if (!user) {
            toast.error('Please sign in to vote.');
            return;
        }
        try {
            await api.post('/api/v1/feedback/vote', { feedback_id: id, vote });
            void fetchFeedback(meta.current_page);
        } catch (err: unknown) {
            const axiosErr = err as { response?: { data?: { detail?: string } } };
            toast.error(axiosErr.response?.data?.detail ?? 'Vote failed.');
        }
    };

    const handleDelete = async (id: number, title: string) => {
        if (!window.confirm(`Delete feedback "${title}"? This cannot be undone.`)) return;
        try {
            await api.delete(`/api/v1/feedback/${id}`);
            toast.success('Feedback deleted.');
            void fetchFeedback(meta.current_page);
        } catch (err: unknown) {
            const axiosErr = err as { response?: { data?: { detail?: string } } };
            toast.error(axiosErr.response?.data?.detail ?? 'Failed to delete feedback.');
        }
    };

    return (
        <div className="mx-auto max-w-6xl space-y-6 px-4 py-6 sm:px-6 lg:px-8">
            <div className="flex flex-wrap items-end justify-between gap-4 border-b border-blue-200/50 pb-5">
                <div>
                    <span className="mb-1.5 inline-flex items-center gap-1.5 rounded-full bg-white/85 px-3 py-1 text-xs font-medium text-blue-800 shadow-2xs ring-1 ring-white">
                        Public &amp; Personal Issues
                    </span>
                    <h1 className="font-serif text-3xl tracking-tight text-blue-950 sm:text-4xl">
                        Feedback &amp; Issue Reports
                    </h1>
                    <p className="mt-1 text-sm text-slate-600">{meta.total} submissions</p>
                </div>
                {user && (
                    <button
                        type="button"
                        onClick={() => setShowForm((v) => !v)}
                        className="inline-flex items-center gap-2 rounded-full bg-amber-300 px-5 py-2.5 text-sm font-semibold text-slate-900 shadow-xs transition hover:-translate-y-0.5 hover:bg-amber-200 focus:outline-none focus:ring-2 focus:ring-blue-600"
                    >
                        <Plus className="h-4 w-4" />
                        {showForm ? 'Hide Form' : 'Report a Problem'}
                    </button>
                )}
            </div>

            {showForm && (
                <ReportProblemForm
                    onSuccess={() => {
                        void fetchFeedback(1);
                    }}
                    onCancel={() => setShowForm(false)}
                />
            )}

            {/* Filters */}
            <div className="flex gap-3 items-center flex-wrap">
                <Filter className="h-4 w-4 text-muted-foreground" />
                <input
                    type="text"
                    aria-label="Search feedback reports"
                    placeholder="Search title, area, or tracking code…"
                    value={filters.search}
                    onChange={(e) => setFilters({ ...filters, search: e.target.value })}
                    className="border rounded-md px-3 py-1.5 text-sm bg-background focus:outline-none focus:ring-2 focus:ring-ring min-w-[220px]"
                />
                <select
                    aria-label="Filter by category"
                    value={filters.type}
                    onChange={(e) => setFilters({ ...filters, type: e.target.value })}
                    className="border rounded-md px-3 py-1.5 text-sm bg-background focus:outline-none focus:ring-2 focus:ring-ring"
                >
                    <option value="">All types</option>
                    {['problem', 'complaint', 'suggestion', 'question', 'praise'].map((t) => (
                        <option key={t} value={t}>
                            {t.charAt(0).toUpperCase() + t.slice(1)}
                        </option>
                    ))}
                </select>
                <select
                    aria-label="Filter by status"
                    value={filters.status}
                    onChange={(e) => setFilters({ ...filters, status: e.target.value })}
                    className="border rounded-md px-3 py-1.5 text-sm bg-background focus:outline-none focus:ring-2 focus:ring-ring"
                >
                    <option value="">All statuses</option>
                    {['under_review', 'verified', 'assigned', 'in_progress', 'resolved', 'implemented', 'rejected'].map((s) => (
                        <option key={s} value={s}>
                            {s.replace('_', ' ').replace(/\b\w/g, (c) => c.toUpperCase())}
                        </option>
                    ))}
                </select>
            </div>

            {/* Feedback list */}
            {loading ? (
                <div className="flex justify-center py-12">
                    <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary" />
                </div>
            ) : feedbacks.length === 0 ? (
                <div className="text-center py-12 text-muted-foreground">
                    <MessageSquare className="h-12 w-12 mx-auto mb-3 opacity-30" />
                    <p>No feedback found.</p>
                </div>
            ) : (
                <div className="space-y-3">
                    {feedbacks.map((fb) => (
                        <div key={fb.id} className="bg-card border rounded-xl p-5 hover:border-primary/40 transition-colors">
                            <div className="flex items-start gap-4">
                                {fb.image_url && (
                                    <Link to={`/feedback/${fb.id}`} className="hidden sm:block shrink-0">
                                        <img
                                            src={fb.image_url}
                                            alt={`Attachment for ${fb.title}`}
                                            className="w-20 h-20 object-cover rounded-lg border bg-muted"
                                        />
                                    </Link>
                                )}
                                <div className="flex-1 min-w-0">
                                    <div className="flex items-center gap-2 flex-wrap mb-1">
                                        <span
                                            className={`text-xs px-2 py-0.5 rounded-full font-medium ${
                                                typeColors[fb.feedback_type] ?? 'bg-gray-100 text-gray-700'
                                            }`}
                                        >
                                            {fb.feedback_type}
                                        </span>
                                        {fb.urgency_level && (
                                            <span
                                                className={`text-xs px-2 py-0.5 rounded-full font-medium ${
                                                    urgencyColors[fb.urgency_level] ?? 'bg-gray-100 text-gray-700'
                                                }`}
                                            >
                                                {fb.urgency_level}
                                            </span>
                                        )}
                                        {fb.department_assigned && (
                                            <span className="text-xs text-muted-foreground">· {fb.department_assigned}</span>
                                        )}
                                        {fb.image_url && (
                                            <span className="sm:hidden inline-flex items-center gap-1 text-xs text-muted-foreground">
                                                <ImageIcon className="h-3 w-3" /> Photo
                                            </span>
                                        )}
                                    </div>
                                    <Link to={`/feedback/${fb.id}`} className="font-semibold hover:underline line-clamp-1">
                                        {fb.title}
                                    </Link>
                                    <p className="text-sm text-muted-foreground line-clamp-2 mt-1">{fb.body}</p>
                                    <div className="flex items-center flex-wrap gap-x-4 gap-y-1 mt-2 text-xs text-muted-foreground">
                                        <span className="flex items-center gap-1">
                                            <Calendar className="h-3 w-3" />
                                            {formatDateTime(fb.created_at)}
                                        </span>
                                        {(fb.location || fb.address) && (
                                            <span className="flex items-center gap-1">
                                                <MapPin className="h-3 w-3" />
                                                {fb.location || fb.address}
                                            </span>
                                        )}
                                        <span>by {fb.user?.name ?? 'Anonymous'}</span>
                                    </div>
                                </div>
                                <div className="flex flex-col items-center gap-2 shrink-0">
                                    <button
                                        type="button"
                                        aria-label={`Upvote ${fb.title}`}
                                        onClick={() => handleVote(fb.id, 'upvote')}
                                        className="flex flex-col items-center gap-1 p-2 rounded-lg hover:bg-muted transition-colors"
                                    >
                                        <ThumbsUp className="h-4 w-4" />
                                        <span className="text-xs font-medium">{fb.upvotes_count ?? 0}</span>
                                    </button>
                                    <div className="flex items-center gap-1 text-xs text-muted-foreground">
                                        <MessageSquare className="h-3 w-3" />
                                        {fb.comments_count}
                                    </div>
                                    {user && (user.id === fb.user_id || user.role === 'admin') && (
                                        <button
                                            type="button"
                                            aria-label={`Delete ${fb.title}`}
                                            onClick={() => handleDelete(fb.id, fb.title)}
                                            className="p-1.5 rounded-lg text-muted-foreground hover:text-destructive hover:bg-destructive/10 transition-colors"
                                            title="Delete feedback"
                                        >
                                            <Trash2 className="h-4 w-4" />
                                        </button>
                                    )}
                                </div>
                            </div>
                        </div>
                    ))}
                </div>
            )}

            {/* Pagination */}
            {meta.last_page > 1 && (
                <div className="flex justify-center gap-2">
                    {Array.from({ length: meta.last_page }, (_, i) => i + 1).map((p) => (
                        <button
                            key={p}
                            type="button"
                            onClick={() => fetchFeedback(p)}
                            className={`px-3 py-1.5 rounded-md text-sm ${
                                p === meta.current_page ? 'bg-primary text-primary-foreground' : 'border hover:bg-muted'
                            }`}
                        >
                            {p}
                        </button>
                    ))}
                </div>
            )}
        </div>
    );
}
