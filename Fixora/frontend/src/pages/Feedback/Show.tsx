import { useEffect, useState } from 'react';
import { useParams, Link, useNavigate } from 'react-router-dom';
import api from '@/services/api';
import { useAuthStore } from '@/store/auth';
import { toast } from 'sonner';
import { ArrowLeft, ThumbsUp, ThumbsDown, MessageSquare, Send, ShieldAlert, GitCompare, Trash2, Bookmark, Share2, FolderKanban, Plus } from 'lucide-react';
import { formatDateTime } from '@/lib/utils';
import { PriorityAssessment, PriorityDecision, SimilarFeedbackItem } from '@/types/civic';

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
    user_id: number;
    title: string;
    body: string;
    location: string | null;
    address: string | null;
    latitude: number | null;
    longitude: number | null;
    image_url: string | null;
    feedback_type: string;
    status: string;
    urgency_level: string;
    sentiment: string | null;
    department_assigned: string | null;
    tracking_code: string;
    is_public: boolean;
    created_at: string;
    upvotes_count: number;
    downvotes_count: number;
    comments_count: number;
    user: { name: string };
    comments: Comment[];
    ai_analysis: { summary: string; suggested_tags: string[] } | null;
    priority_assessment?: PriorityAssessment | null;
    priority_decisions?: PriorityDecision[];
}

export default function FeedbackShowPage() {
    const { id } = useParams<{ id: string }>();
    const navigate = useNavigate();
    const { user } = useAuthStore();
    const isOfficer = user?.role === 'admin' || user?.role === 'government_officer';
    const [fb, setFb] = useState<FeedbackDetail | null>(null);
    const [similar, setSimilar] = useState<SimilarFeedbackItem[]>([]);
    const [loading, setLoading] = useState(true);
    const [comment, setComment] = useState('');
    const [replyTo, setReplyTo] = useState<number | null>(null);
    const [submittingComment, setSubmittingComment] = useState(false);
    const [overridePriority, setOverridePriority] = useState('high');
    const [overrideReason, setOverrideReason] = useState('');
    const [nextStatus, setNextStatus] = useState('verified');
    const [statusComment, setStatusComment] = useState('');
    const [isFollowing, setIsFollowing] = useState(false);
    const [followersCount, setFollowersCount] = useState(0);
    const [relatedProjects, setRelatedProjects] = useState<Array<{ id: number; title: string; status: string; progress_pct: number }>>([]);

    const fetchFeedback = () => {
        setLoading(true);
        api.get(`/api/v1/feedback/${id}`)
            .then((r) => setFb(r.data))
            .catch(console.error)
            .finally(() => setLoading(false));
        api.get(`/api/v1/feedback/${id}/similar`)
            .then((r) => setSimilar(r.data.similar ?? []))
            .catch(() => setSimilar([]));
        api.get(`/api/v1/feedback/${id}/community`)
            .then((r) => {
                setIsFollowing(Boolean(r.data.is_following));
                setFollowersCount(Number(r.data.followers_count || 0));
                setRelatedProjects(r.data.related_projects ?? []);
            })
            .catch(() => {});
    };

    const handleToggleFollow = async () => {
        if (!user) { toast.error('Please sign in to follow issues.'); return; }
        try {
            if (isFollowing) {
                await api.delete(`/api/v1/feedback/${id}/follow`);
                setIsFollowing(false);
                setFollowersCount((c) => Math.max(0, c - 1));
                toast.success('Unfollowed issue.');
            } else {
                await api.post(`/api/v1/feedback/${id}/follow`);
                setIsFollowing(true);
                setFollowersCount((c) => c + 1);
                toast.success('Following issue for updates!');
            }
        } catch {
            toast.error('Could not update follow status.');
        }
    };

    const handleShare = async () => {
        try {
            await navigator.clipboard.writeText(window.location.href);
            toast.success('Issue link copied to clipboard!');
        } catch {
            toast.info(window.location.href);
        }
    };

    useEffect(() => { fetchFeedback(); }, [id]); // eslint-disable-line react-hooks/exhaustive-deps

    const handleVote = async (vote: 'upvote' | 'downvote') => {
        if (!user) { toast.error('Please sign in to vote.'); return; }
        try {
            await api.post('/api/v1/feedback/vote', { feedback_id: Number(id), vote });
            fetchFeedback();
        } catch (err: unknown) {
            const detail = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
            toast.error(typeof detail === 'string' ? detail : 'Vote failed.');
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
        } catch (err: unknown) {
            const detail = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
            toast.error(typeof detail === 'string' ? detail : 'Failed to post comment.');
        } finally {
            setSubmittingComment(false);
        }
    };

    const handleDelete = async () => {
        if (!fb || !window.confirm(`Delete feedback "${fb.title}"? This cannot be undone.`)) return;
        try {
            await api.delete(`/api/v1/feedback/${id}`);
            toast.success('Feedback deleted.');
            navigate('/feedback');
        } catch (err: unknown) {
            const detail = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
            toast.error(typeof detail === 'string' ? detail : 'Failed to delete feedback.');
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
            <div className="flex items-center justify-between">
                <Link to="/feedback" className="flex items-center gap-1 text-sm text-muted-foreground hover:text-foreground">
                    <ArrowLeft className="h-4 w-4" /> Back to Feedback
                </Link>
                {user && (user.id === fb.user_id || user.role === 'admin') && (
                    <button
                        type="button"
                        onClick={handleDelete}
                        className="flex items-center gap-1.5 px-3 py-1.5 rounded-md text-sm font-medium text-destructive hover:bg-destructive/10 transition-colors"
                    >
                        <Trash2 className="h-4 w-4" /> Delete Feedback
                    </button>
                )}
            </div>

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
                        <div className="flex flex-wrap items-center gap-4 mt-3 text-xs text-muted-foreground">
                            <span>by {fb.user?.name ?? 'Anonymous'}</span>
                            {(fb.location || fb.address) && <span>📍 {fb.address || fb.location}</span>}
                            {fb.latitude != null && fb.longitude != null && (
                                <span className="font-mono">
                                    ({fb.latitude.toFixed(4)}, {fb.longitude.toFixed(4)})
                                </span>
                            )}
                            {fb.department_assigned && <span>🏛 {fb.department_assigned}</span>}
                            <span>{formatDateTime(fb.created_at)}</span>
                        </div>
                        <div className="text-xs text-muted-foreground mt-1 font-mono">
                            Tracking: #{fb.tracking_code}
                        </div>
                        {fb.image_url && (
                            <div className="mt-4">
                                <img
                                    src={fb.image_url}
                                    alt={`Photo for ${fb.title}`}
                                    className="max-h-80 w-auto rounded-lg border object-contain bg-muted/30"
                                />
                            </div>
                        )}
                    </div>

                    {/* Vote buttons */}
                    <div className="flex flex-col gap-2 items-center">
                        <button
                            onClick={() => handleVote('upvote')}
                            className="flex flex-col items-center gap-1 p-3 rounded-xl border hover:bg-green-50 hover:border-green-300 transition-colors"
                        >
                            <ThumbsUp className="h-5 w-5 text-green-600" />
                            <span className="text-sm font-bold">{fb.upvotes_count ?? 0}</span>
                        </button>
                        <button
                            onClick={() => handleVote('downvote')}
                            className="p-2 rounded-xl border hover:bg-red-50 hover:border-red-300 transition-colors"
                        >
                            <ThumbsDown className="h-4 w-4 text-red-500" />
                        </button>
                        <button
                            type="button"
                            onClick={handleToggleFollow}
                            className={`flex items-center gap-1 px-3 py-1.5 rounded-xl border text-xs font-medium transition-colors ${
                                isFollowing ? 'bg-blue-50 border-blue-300 text-blue-800' : 'hover:bg-muted'
                            }`}
                        >
                            <Bookmark className="h-3.5 w-3.5" />
                            {isFollowing ? 'Following' : 'Follow'} ({followersCount})
                        </button>
                        <button
                            type="button"
                            onClick={handleShare}
                            className="flex items-center gap-1 px-3 py-1.5 rounded-xl border text-xs font-medium hover:bg-muted transition-colors"
                        >
                            <Share2 className="h-3.5 w-3.5" /> Share
                        </button>
                    </div>
                </div>

                {/* Related Community Projects */}
                <div className="mt-4 pt-4 border-t flex flex-wrap items-center justify-between gap-3">
                    <div className="flex flex-wrap items-center gap-2 text-xs">
                        <span className="font-semibold flex items-center gap-1 text-muted-foreground">
                            <FolderKanban className="h-3.5 w-3.5" /> Related Projects ({relatedProjects.length}):
                        </span>
                        {relatedProjects.map((rp) => (
                            <Link
                                key={rp.id}
                                to={`/community-projects/${rp.id}`}
                                className="rounded-full bg-blue-50 px-2.5 py-1 font-medium text-blue-800 hover:bg-blue-100"
                            >
                                {rp.title} ({rp.progress_pct}%)
                            </Link>
                        ))}
                    </div>
                    {user && (
                        <Link
                            to={`/community-projects?issue_id=${fb.id}`}
                            className="inline-flex items-center gap-1 rounded-full bg-yellow-400 px-3.5 py-1.5 text-xs font-semibold text-slate-900 hover:bg-yellow-300"
                        >
                            <Plus className="h-3.5 w-3.5" /> Start a Project for this Issue
                        </Link>
                    )}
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

            {/* Explainable Priority Assessment */}
            {fb.priority_assessment && (
                <div className="bg-card border rounded-xl p-6 space-y-4">
                    <div className="flex items-center justify-between">
                        <h2 className="font-semibold flex items-center gap-2">
                            <ShieldAlert className="h-4 w-4 text-primary" /> Explainable Priority Score
                        </h2>
                        <span className="text-sm font-bold text-primary">
                            {fb.priority_assessment.priority_score}/100 ({fb.priority_assessment.recommended_priority.toUpperCase()})
                        </span>
                    </div>
                    <div className="space-y-2">
                        {fb.priority_assessment.factor_breakdown.map((f) => (
                            <div key={f.factor} className="text-xs space-y-1">
                                <div className="flex justify-between">
                                    <span className="font-medium">{f.name} ({Math.round(f.weight * 100)}%)</span>
                                    <span className="text-muted-foreground">{f.normalizedScore}/100 · +{f.contribution}</span>
                                </div>
                                <div className="bg-muted rounded-full h-1.5">
                                    <div className="bg-primary h-1.5 rounded-full" style={{ width: `${f.normalizedScore}%` }} />
                                </div>
                                <p className="text-muted-foreground">{f.explanation}</p>
                            </div>
                        ))}
                    </div>

                    {isOfficer && (
                        <div className="pt-3 border-t space-y-3">
                            <div className="flex flex-wrap gap-2">
                                <select
                                    value={overridePriority}
                                    onChange={(e) => setOverridePriority(e.target.value)}
                                    className="border rounded px-2 py-1 text-xs bg-background"
                                >
                                    <option value="low">Low</option>
                                    <option value="medium">Medium</option>
                                    <option value="high">High</option>
                                    <option value="critical">Critical</option>
                                </select>
                                <input
                                    placeholder="Officer override reason (required)"
                                    value={overrideReason}
                                    onChange={(e) => setOverrideReason(e.target.value)}
                                    className="flex-1 border rounded px-2 py-1 text-xs bg-background"
                                />
                                <button
                                    onClick={async () => {
                                        if (!overrideReason.trim()) { toast.error('Reason required'); return; }
                                        try {
                                            await api.post(`/api/v1/feedback/${fb.id}/priority/override`, {
                                                final_priority: overridePriority,
                                                reason: overrideReason,
                                            });
                                            toast.success('Priority overridden and logged');
                                            setOverrideReason('');
                                            fetchFeedback();
                                        } catch (err: unknown) {
                                            const detail = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
                                            toast.error(typeof detail === 'string' ? detail : 'Failed to override priority.');
                                        }
                                    }}
                                    className="bg-primary text-primary-foreground px-3 py-1 rounded text-xs font-medium"
                                >
                                    Override Priority
                                </button>
                            </div>

                            <div className="flex flex-wrap gap-2">
                                <select
                                    value={nextStatus}
                                    onChange={(e) => setNextStatus(e.target.value)}
                                    className="border rounded px-2 py-1 text-xs bg-background"
                                >
                                    <option value="under_review">Under Review</option>
                                    <option value="verified">Verified</option>
                                    <option value="assigned">Assigned</option>
                                    <option value="in_progress">In Progress</option>
                                    <option value="resolved">Resolved</option>
                                    <option value="implemented">Implemented</option>
                                    <option value="rejected">Rejected</option>
                                </select>
                                <input
                                    placeholder="Verification / status note"
                                    value={statusComment}
                                    onChange={(e) => setStatusComment(e.target.value)}
                                    className="flex-1 border rounded px-2 py-1 text-xs bg-background"
                                />
                                <button
                                    onClick={async () => {
                                        if (statusComment.trim().length < 3) { toast.error('Comment min 3 chars'); return; }
                                        try {
                                            await api.post('/api/v1/feedback/status', {
                                                feedback_id: fb.id,
                                                status: nextStatus,
                                                comment: statusComment,
                                            });
                                            toast.success('Status updated');
                                            setStatusComment('');
                                            fetchFeedback();
                                        } catch (err: unknown) {
                                            const detail = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
                                            toast.error(typeof detail === 'string' ? detail : 'Failed to update status.');
                                        }
                                    }}
                                    className="bg-emerald-600 text-white px-3 py-1 rounded text-xs font-medium"
                                >
                                    Update Status
                                </button>
                            </div>
                        </div>
                    )}
                </div>
            )}

            {/* Similar / Potential Duplicate Reports */}
            {similar.length > 0 && (
                <div className="bg-card border rounded-xl p-6 space-y-3">
                    <h2 className="font-semibold text-sm flex items-center gap-2">
                        <GitCompare className="h-4 w-4 text-primary" /> Potentially Related Reports ({similar.length})
                    </h2>
                    <div className="space-y-2">
                        {similar.map((s) => (
                            <Link
                                key={s.id}
                                to={`/feedback/${s.id}`}
                                className="block border rounded-lg p-3 hover:border-primary transition-colors"
                            >
                                <div className="flex items-center justify-between text-sm font-medium">
                                    <span>{s.title}</span>
                                    <span className="text-xs text-primary">{Math.round(s.similarity * 100)}% match</span>
                                </div>
                                {s.reasons?.length > 0 && (
                                    <p className="text-xs text-muted-foreground mt-1">{s.reasons.join(' · ')}</p>
                                )}
                            </Link>
                        ))}
                    </div>
                </div>
            )}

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

