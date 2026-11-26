import { useEffect, useState, useCallback } from 'react';
import { Link } from 'react-router-dom';
import api from '@/services/api';
import { useAuthStore } from '@/store/auth';
import { toast } from 'sonner';
import { Plus, Filter, MessageSquare, ThumbsUp, Calendar } from 'lucide-react';
import { formatDateTime } from '@/lib/utils';

interface FeedbackItem {
    id: number;
    title: string;
    body: string;
    location: string | null;
    feedback_type: string;
    status: string;
    urgency_level: string;
    sentiment: string | null;
    department_assigned: string | null;
    is_public: boolean;
    tracking_code: string;
    created_at: string;
    votes_count: number;
    comments_count: number;
    user: { name: string };
}

interface PaginatedFeedback {
    data: FeedbackItem[];
    meta: {
        total: number;
        page: number;
        per_page: number;
        last_page: number;
    };
}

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
    const [meta, setMeta] = useState({ total: 0, page: 1, per_page: 10, last_page: 1 });
    const [loading, setLoading] = useState(true);
    const [submitting, setSubmitting] = useState(false);
    const [showForm, setShowForm] = useState(false);
    const [filters, setFilters] = useState({ type: '', status: '', search: '' });
    const [form, setForm] = useState({
        title: '',
        body: '',
        location: '',
        feedback_type: 'suggestion',
        is_public: true,
        latitude: null as number | null,
        longitude: null as number | null,
    });

    const fetchFeedback = useCallback(async (page = 1) => {
        setLoading(true);
        try {
            const params: Record<string, string | number> = { page, per_page: 10 };
            if (filters.type) params.feedback_type = filters.type;
            if (filters.status) params.status = filters.status;
            if (filters.search) params.search = filters.search;
            const { data } = await api.get<PaginatedFeedback>('/api/v1/feedback', { params });
            setFeedbacks(data.data);
            setMeta(data.meta);
        } catch (err) {
            console.error(err);
        } finally {
            setLoading(false);
        }
    }, [filters]);

    useEffect(() => { fetchFeedback(1); }, [fetchFeedback]);

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        if (!form.title.trim() || !form.body.trim()) {
            toast.error('Title and description are required.');
            return;
        }
        setSubmitting(true);
        try {
            await api.post('/api/v1/feedback', form);
            toast.success('Feedback submitted successfully!');
            setShowForm(false);
            setForm({ title: '', body: '', location: '', feedback_type: 'suggestion', is_public: true, latitude: null, longitude: null });
            fetchFeedback(1);
        } catch (err: any) {
            toast.error(err.response?.data?.detail ?? 'Submission failed.');
        } finally {
            setSubmitting(false);
        }
    };

    const handleVote = async (id: number, vote: 'upvote' | 'downvote') => {
        if (!user) { toast.error('Please sign in to vote.'); return; }
        try {
            await api.post('/api/v1/feedback/vote', { feedback_id: id, vote });
            fetchFeedback(meta.page);
        } catch (err: any) {
            toast.error(err.response?.data?.detail ?? 'Vote failed.');
        }
    };

    return (
        <div className="p-8 space-y-6">
            <div className="flex items-center justify-between">
                <div>
                    <h1 className="text-2xl font-bold">Feedback</h1>
                    <p className="text-muted-foreground text-sm">{meta.total} submissions</p>
                </div>
                {user && (
                    <button
                        onClick={() => setShowForm(!showForm)}
                        className="flex items-center gap-2 bg-primary text-primary-foreground px-4 py-2 rounded-md text-sm font-medium hover:bg-primary/90 transition-colors"
                    >
                        <Plus className="h-4 w-4" />
                        Submit Feedback
                    </button>
                )}
            </div>

            {/* Submit form */}
            {showForm && (
                <div className="bg-card border rounded-xl p-6">
                    <h2 className="font-semibold mb-4">Submit New Feedback</h2>
                    <form onSubmit={handleSubmit} className="space-y-4">
                        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                            <div className="md:col-span-2">
                                <label className="block text-sm font-medium mb-1">Title *</label>
                                <input
                                    type="text"
                                    required
                                    value={form.title}
                                    onChange={(e) => setForm({ ...form, title: e.target.value })}
                                    className="w-full border rounded-md px-3 py-2 text-sm bg-background focus:outline-none focus:ring-2 focus:ring-ring"
                                    placeholder="Brief title for your feedback"
                                />
                            </div>
                            <div className="md:col-span-2">
                                <label className="block text-sm font-medium mb-1">Description *</label>
                                <textarea
                                    required
                                    rows={4}
                                    value={form.body}
                                    onChange={(e) => setForm({ ...form, body: e.target.value })}
                                    className="w-full border rounded-md px-3 py-2 text-sm bg-background focus:outline-none focus:ring-2 focus:ring-ring resize-none"
                                    placeholder="Describe the issue or suggestion in detail…"
                                />
                            </div>
                            <div>
                                <label className="block text-sm font-medium mb-1">Type</label>
                                <select
                                    value={form.feedback_type}
                                    onChange={(e) => setForm({ ...form, feedback_type: e.target.value })}
                                    className="w-full border rounded-md px-3 py-2 text-sm bg-background focus:outline-none focus:ring-2 focus:ring-ring"
                                >
                                    {['suggestion', 'problem', 'complaint', 'question', 'praise'].map((t) => (
                                        <option key={t} value={t}>{t.charAt(0).toUpperCase() + t.slice(1)}</option>
                                    ))}
                                </select>
                            </div>
                            <div>
                                <label className="block text-sm font-medium mb-1">Location</label>
                                <input
                                    type="text"
                                    value={form.location}
                                    onChange={(e) => setForm({ ...form, location: e.target.value })}
                                    className="w-full border rounded-md px-3 py-2 text-sm bg-background focus:outline-none focus:ring-2 focus:ring-ring"
                                    placeholder="e.g. Downtown, Main Street"
                                />
                            </div>
                            <div className="flex items-center gap-2">
                                <input
                                    type="checkbox"
                                    id="is_public"
                                    checked={form.is_public}
                                    onChange={(e) => setForm({ ...form, is_public: e.target.checked })}
                                    className="rounded"
                                />
                                <label htmlFor="is_public" className="text-sm">Make this feedback public</label>
                            </div>
                        </div>
                        <div className="flex gap-3">
                            <button
                                type="submit"
                                disabled={submitting}
                                className="bg-primary text-primary-foreground px-4 py-2 rounded-md text-sm font-medium hover:bg-primary/90 disabled:opacity-50 transition-colors"
                            >
                                {submitting ? 'Submitting…' : 'Submit'}
                            </button>
                            <button
                                type="button"
                                onClick={() => setShowForm(false)}
                                className="border px-4 py-2 rounded-md text-sm font-medium hover:bg-muted transition-colors"
                            >
                                Cancel
                            </button>
                        </div>
                    </form>
                </div>
            )}

            {/* Filters */}
            <div className="flex gap-3 items-center flex-wrap">
                <Filter className="h-4 w-4 text-muted-foreground" />
                <input
                    type="text"
                    placeholder="Search…"
                    value={filters.search}
                    onChange={(e) => setFilters({ ...filters, search: e.target.value })}
                    className="border rounded-md px-3 py-1.5 text-sm bg-background focus:outline-none focus:ring-2 focus:ring-ring"
                />
                <select
                    value={filters.type}
                    onChange={(e) => setFilters({ ...filters, type: e.target.value })}
                    className="border rounded-md px-3 py-1.5 text-sm bg-background focus:outline-none focus:ring-2 focus:ring-ring"
                >
                    <option value="">All types</option>
                    {['suggestion', 'problem', 'complaint', 'question', 'praise'].map((t) => (
                        <option key={t} value={t}>{t.charAt(0).toUpperCase() + t.slice(1)}</option>
                    ))}
                </select>
                <select
                    value={filters.status}
                    onChange={(e) => setFilters({ ...filters, status: e.target.value })}
                    className="border rounded-md px-3 py-1.5 text-sm bg-background focus:outline-none focus:ring-2 focus:ring-ring"
                >
                    <option value="">All statuses</option>
                    {['under_review', 'in_progress', 'resolved', 'implemented', 'rejected'].map((s) => (
                        <option key={s} value={s}>{s.replace('_', ' ').replace(/\b\w/g, (c) => c.toUpperCase())}</option>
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
                                <div className="flex-1 min-w-0">
                                    <div className="flex items-center gap-2 flex-wrap mb-1">
                                        <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${typeColors[fb.feedback_type] ?? 'bg-gray-100 text-gray-700'}`}>
                                            {fb.feedback_type}
                                        </span>
                                        <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${urgencyColors[fb.urgency_level] ?? 'bg-gray-100 text-gray-700'}`}>
                                            {fb.urgency_level}
                                        </span>
                                        {fb.department_assigned && (
                                            <span className="text-xs text-muted-foreground">· {fb.department_assigned}</span>
                                        )}
                                    </div>
                                    <Link to={`/feedback/${fb.id}`} className="font-semibold hover:underline line-clamp-1">
                                        {fb.title}
                                    </Link>
                                    <p className="text-sm text-muted-foreground line-clamp-2 mt-1">{fb.body}</p>
                                    <div className="flex items-center gap-4 mt-2 text-xs text-muted-foreground">
                                        <span className="flex items-center gap-1">
                                            <Calendar className="h-3 w-3" />
                                            {formatDateTime(fb.created_at)}
                                        </span>
                                        {fb.location && <span>📍 {fb.location}</span>}
                                        <span>by {fb.user?.name ?? 'Anonymous'}</span>
                                    </div>
                                </div>
                                <div className="flex flex-col items-center gap-2 shrink-0">
                                    <button
                                        onClick={() => handleVote(fb.id, 'upvote')}
                                        className="flex flex-col items-center gap-1 p-2 rounded-lg hover:bg-muted transition-colors"
                                    >
                                        <ThumbsUp className="h-4 w-4" />
                                        <span className="text-xs font-medium">{fb.votes_count}</span>
                                    </button>
                                    <div className="flex items-center gap-1 text-xs text-muted-foreground">
                                        <MessageSquare className="h-3 w-3" />
                                        {fb.comments_count}
                                    </div>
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
                            onClick={() => fetchFeedback(p)}
                            className={`px-3 py-1.5 rounded-md text-sm ${
                                p === meta.page
                                    ? 'bg-primary text-primary-foreground'
                                    : 'border hover:bg-muted'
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

