import { useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import api from '@/services/api';
import { useAuthStore } from '@/store/auth';
import { toast } from 'sonner';
import { ArrowLeft, ThumbsUp, ThumbsDown, MessageSquare, Send } from 'lucide-react';
import { formatDateTime } from '@/lib/utils';

interface Comment {
    id: number;
    content: string;
    is_pinned: boolean;
    created_at: string;
    user: { name: string; role: string };
    replies: Comment[];
}

interface FeedbackDetail {
    id: number;
    title: string;
    body: string;
    location: string | null;
    feedback_type: string;
    status: string;
    urgency_level: string;
    sentiment: string | null;
    department_assigned: string | null;
    tracking_code: string;
    is_public: boolean;
    created_at: string;
    votes_count: number;
    comments_count: number;
    user: { name: string };
    comments: Comment[];
    ai_analysis: { summary: string; suggested_tags: string[] } | null;
}

export default function FeedbackShowPage() {
    const { id } = useParams<{ id: string }>();
    const { user } = useAuthStore();
    const [fb, setFb] = useState<FeedbackDetail | null>(null);
    const [loading, setLoading] = useState(true);
    const [comment, setComment] = useState('');
    const [replyTo, setReplyTo] = useState<number | null>(null);
    const [submittingComment, setSubmittingComment] = useState(false);

    const fetchFeedback = () => {
        setLoading(true);
        api.get(`/api/v1/feedback/${id}`)
            .then((r) => setFb(r.data))
            .catch(console.error)
            .finally(() => setLoading(false));
    };

    useEffect(() => { fetchFeedback(); }, [id]);

    const handleVote = async (vote: 'upvote' | 'downvote') => {
        if (!user) { toast.error('Please sign in to vote.'); return; }
        try {
            await api.post('/api/v1/feedback/vote', { feedback_id: Number(id), vote });
            fetchFeedback();
        } catch (err: any) {
            toast.error(err.response?.data?.detail ?? 'Vote failed.');
        }
    };

    const handleComment = async (e: React.FormEvent) => {
        e.preventDefault();
        if (!comment.trim()) return;
        setSubmittingComment(true);
        try {
            await api.post(`/api/v1/feedback/${id}/comments`, {
                content: comment,
                parent_id: replyTo,
            });
            setComment('');
            setReplyTo(null);
            fetchFeedback();
            toast.success('Comment posted!');
        } catch (err: any) {
            toast.error(err.response?.data?.detail ?? 'Failed to post comment.');
        } finally {
            setSubmittingComment(false);
        }
    };

    if (loading) {
        return (
            <div className="p-8 flex justify-center">
                <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary" />
            </div>
        );
    }

    if (!fb) {
        return (
            <div className="p-8 text-center text-muted-foreground">
                Feedback not found.
                <Link to="/feedback" className="ml-2 text-primary hover:underline">Back to list</Link>
            </div>
        );
    }

    const renderComment = (c: Comment, depth = 0) => (
        <div key={c.id} className={`${depth > 0 ? 'ml-6 border-l-2 border-muted pl-4' : ''}`}>
            <div className="py-3">
                <div className="flex items-center gap-2 mb-1">
                    <span className="text-sm font-medium">{c.user.name}</span>
                    {c.user.role === 'admin' && (
                        <span className="text-xs bg-blue-100 text-blue-700 px-1.5 py-0.5 rounded">Admin</span>
                    )}
                    {c.is_pinned && (
                        <span className="text-xs bg-yellow-100 text-yellow-700 px-1.5 py-0.5 rounded">📌 Pinned</span>
                    )}
                    <span className="text-xs text-muted-foreground">{formatDateTime(c.created_at)}</span>
                </div>
                <p className="text-sm">{c.content}</p>
                {user && depth === 0 && (
                    <button
                        onClick={() => setReplyTo(replyTo === c.id ? null : c.id)}
                        className="text-xs text-primary hover:underline mt-1"
                    >
                        Reply
                    </button>
                )}
            </div>
            {c.replies?.map((r) => renderComment(r, depth + 1))}
        </div>
    );

    return (
        <div className="p-8 max-w-3xl mx-auto space-y-6">
            <Link to="/feedback" className="flex items-center gap-1 text-sm text-muted-foreground hover:text-foreground">
                <ArrowLeft className="h-4 w-4" /> Back to Feedback
            </Link>

            {/* Main card */}
            <div className="bg-card border rounded-xl p-6">
                <div className="flex items-start gap-4">
                    <div className="flex-1">
                        <div className="flex items-center gap-2 flex-wrap mb-2">
                            <span className="text-xs bg-muted px-2 py-0.5 rounded-full">{fb.feedback_type}</span>
                            <span className="text-xs bg-muted px-2 py-0.5 rounded-full">{fb.urgency_level}</span>
                            <span className="text-xs bg-muted px-2 py-0.5 rounded-full">{fb.status.replace('_', ' ')}</span>
                            {fb.sentiment && (
                                <span className="text-xs bg-muted px-2 py-0.5 rounded-full">
                                    {fb.sentiment === 'positive' ? '😊' : fb.sentiment === 'negative' ? '😞' : '😐'} {fb.sentiment}
                                </span>
                            )}
                        </div>
                        <h1 className="text-xl font-bold mb-2">{fb.title}</h1>
                        <p className="text-muted-foreground text-sm whitespace-pre-line">{fb.body}</p>
                        <div className="flex items-center gap-4 mt-3 text-xs text-muted-foreground">
                            <span>by {fb.user?.name ?? 'Anonymous'}</span>
                            {fb.location && <span>📍 {fb.location}</span>}
                            {fb.department_assigned && <span>🏛 {fb.department_assigned}</span>}
                            <span>{formatDateTime(fb.created_at)}</span>
                        </div>
                        <div className="text-xs text-muted-foreground mt-1 font-mono">
                            Tracking: #{fb.tracking_code}
                        </div>
                    </div>

                    {/* Vote buttons */}
                    <div className="flex flex-col gap-2 items-center">
                        <button
                            onClick={() => handleVote('upvote')}
                            className="flex flex-col items-center gap-1 p-3 rounded-xl border hover:bg-green-50 hover:border-green-300 transition-colors"
                        >
                            <ThumbsUp className="h-5 w-5 text-green-600" />
                            <span className="text-sm font-bold">{fb.votes_count}</span>
                        </button>
                        <button
                            onClick={() => handleVote('downvote')}
                            className="p-2 rounded-xl border hover:bg-red-50 hover:border-red-300 transition-colors"
                        >
                            <ThumbsDown className="h-4 w-4 text-red-500" />
                        </button>
                    </div>
                </div>

                {/* AI Summary */}
                {fb.ai_analysis?.summary && (
                    <div className="mt-4 bg-blue-50 dark:bg-blue-950/30 border border-blue-200 dark:border-blue-800 rounded-lg p-4">
                        <p className="text-xs font-semibold text-blue-700 dark:text-blue-300 mb-1">🤖 AI Summary</p>
                        <p className="text-sm text-blue-900 dark:text-blue-100">{fb.ai_analysis.summary}</p>
                        {fb.ai_analysis.suggested_tags?.length > 0 && (
                            <div className="flex gap-1 flex-wrap mt-2">
                                {fb.ai_analysis.suggested_tags.map((tag) => (
                                    <span key={tag} className="text-xs bg-blue-100 text-blue-700 px-2 py-0.5 rounded-full">
                                        #{tag}
                                    </span>
                                ))}
                            </div>
                        )}
                    </div>
                )}
            </div>

            {/* Comments */}
            <div className="bg-card border rounded-xl p-6">
                <h2 className="font-semibold mb-4 flex items-center gap-2">
                    <MessageSquare className="h-4 w-4" />
                    Comments ({fb.comments_count})
                </h2>

                {/* Comment form */}
                {user && (
                    <form onSubmit={handleComment} className="mb-6">
                        {replyTo && (
                            <div className="text-xs text-muted-foreground mb-2">
                                Replying to comment #{replyTo}{' '}
                                <button type="button" onClick={() => setReplyTo(null)} className="text-primary hover:underline ml-1">
                                    Cancel
                                </button>
                            </div>
                        )}
                        <div className="flex gap-2">
                            <textarea
                                value={comment}
                                onChange={(e) => setComment(e.target.value)}
                                rows={2}
                                className="flex-1 border rounded-md px-3 py-2 text-sm bg-background focus:outline-none focus:ring-2 focus:ring-ring resize-none"
                                placeholder={replyTo ? 'Write a reply…' : 'Add a comment…'}
                            />
                            <button
                                type="submit"
                                disabled={submittingComment || !comment.trim()}
                                className="bg-primary text-primary-foreground px-3 py-2 rounded-md hover:bg-primary/90 disabled:opacity-50 transition-colors"
                            >
                                <Send className="h-4 w-4" />
                            </button>
                        </div>
                    </form>
                )}

                <div className="divide-y">
                    {fb.comments?.length === 0 ? (
                        <p className="text-sm text-muted-foreground py-4 text-center">No comments yet. Be the first!</p>
                    ) : (
                        fb.comments.map((c) => renderComment(c))
                    )}
                </div>
            </div>
        </div>
    );
}

