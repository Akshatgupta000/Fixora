import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { toast } from 'sonner';
import { BadgeCheck, Check, MapPin, Shield, X } from 'lucide-react';
import api from '@/services/api';
import { formatDateTime } from '@/lib/utils';

interface VerificationRequestItem {
    id: number;
    group_id: number;
    group_name: string;
    group_category: string;
    group_location: string | null;
    requester_name: string;
    verification_type: string;
    supporting_info: string;
    legal_registration_ref: string | null;
    status: string;
    review_notes: string | null;
    reviewed_at: string | null;
    created_at: string | null;
}

const cardSurface =
    'rounded-3xl border border-white/80 bg-white/90 shadow-[0_12px_32px_-12px_rgba(30,64,175,0.16)] backdrop-blur-sm';

export default function AdminGroupVerificationsPage() {
    const [items, setItems] = useState<VerificationRequestItem[]>([]);
    const [statusFilter, setStatusFilter] = useState('pending');
    const [loading, setLoading] = useState(true);
    const [notesById, setNotesById] = useState<Record<number, string>>({});

    const loadRequests = useCallback(async () => {
        setLoading(true);
        try {
            const { data } = await api.get<VerificationRequestItem[]>(
                '/api/v1/groups/admin/verification-requests',
                { params: { status_filter: statusFilter } },
            );
            setItems(data);
        } catch {
            toast.error('Could not load group verification requests.');
        } finally {
            setLoading(false);
        }
    }, [statusFilter]);

    useEffect(() => {
        void loadRequests();
    }, [loadRequests]);

    const handleReview = async (reqId: number, decision: 'approve' | 'reject') => {
        const reviewNotes = (notesById[reqId] ?? '').trim();
        if (decision === 'reject' && !reviewNotes) {
            toast.error('Please enter a rejection reason.');
            return;
        }
        try {
            await api.post(`/api/v1/groups/admin/verification-requests/${reqId}/review`, {
                decision,
                review_notes: reviewNotes || undefined,
            });
            toast.success(`Verification request ${decision}d.`);
            await loadRequests();
        } catch (err: unknown) {
            const detail = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
            toast.error(typeof detail === 'string' ? detail : 'Review action failed.');
        }
    };

    return (
        <div
            className="min-h-full px-4 py-6 sm:px-6 lg:px-8"
            style={{
                background: 'linear-gradient(180deg, #DBEAFE 0%, #E0F2FE 40%, #F0F9FF 75%, #EFF6FF 100%)',
            }}
        >
            <div className="mx-auto max-w-[1200px] space-y-6">
                <header className="flex flex-wrap items-end justify-between gap-4 border-b border-blue-200/60 pb-5">
                    <div>
                        <span className="mb-2 inline-flex items-center gap-1.5 rounded-full bg-white/85 px-3 py-1 text-xs font-medium text-blue-900 ring-1 ring-blue-100">
                            <Shield className="h-3.5 w-3.5 text-blue-700" />
                            Platform Admin
                        </span>
                        <h1 className="font-serif text-3xl text-blue-950 sm:text-4xl">
                            Group Verification Queue
                        </h1>
                        <p className="mt-1 text-sm text-slate-600">
                            Review institutional verification requests from universities, NGOs, and residential societies.
                        </p>
                    </div>

                    <div className="flex flex-wrap gap-1.5 rounded-full bg-white/80 p-1 ring-1 ring-blue-100">
                        {(['pending', 'approved', 'rejected', 'all'] as const).map((tab) => (
                            <button
                                key={tab}
                                type="button"
                                onClick={() => setStatusFilter(tab)}
                                className={`rounded-full px-3.5 py-1.5 text-xs font-medium capitalize transition-colors ${
                                    statusFilter === tab
                                        ? 'bg-blue-700 text-white'
                                        : 'text-slate-600 hover:text-blue-900'
                                }`}
                            >
                                {tab}
                            </button>
                        ))}
                    </div>
                </header>

                {loading ? (
                    <div className={`${cardSurface} p-10 text-center text-sm text-slate-600`}>
                        Loading verification requests…
                    </div>
                ) : items.length === 0 ? (
                    <div className={`${cardSurface} p-12 text-center`}>
                        <BadgeCheck className="mx-auto h-9 w-9 text-blue-400" />
                        <h2 className="mt-3 font-serif text-2xl text-blue-950">No verification requests</h2>
                        <p className="mt-1 text-sm text-slate-600">
                            No requests match the &ldquo;{statusFilter}&rdquo; filter.
                        </p>
                    </div>
                ) : (
                    <div className="space-y-4">
                        {items.map((req) => (
                            <div key={req.id} className={`${cardSurface} space-y-3 p-6`}>
                                <div className="flex flex-wrap items-start justify-between gap-3">
                                    <div>
                                        <div className="flex flex-wrap items-center gap-2 text-xs">
                                            <span className="rounded-full bg-blue-50 px-2.5 py-0.5 font-medium capitalize text-blue-800">
                                                {req.verification_type.replace(/_/g, ' ')}
                                            </span>
                                            <span className="capitalize text-slate-500">
                                                {req.group_category.replace(/_/g, ' ')}
                                            </span>
                                            {req.group_location && (
                                                <span className="inline-flex items-center gap-1 text-slate-500">
                                                    <MapPin className="h-3 w-3" /> {req.group_location}
                                                </span>
                                            )}
                                        </div>
                                        <Link
                                            to={`/groups/${req.group_id}`}
                                            className="mt-2 inline-block font-serif text-2xl text-blue-950 hover:text-blue-700"
                                        >
                                            {req.group_name}
                                        </Link>
                                        <p className="text-xs text-slate-500">
                                            Requested by {req.requester_name} ·{' '}
                                            {req.created_at ? formatDateTime(req.created_at) : ''}
                                        </p>
                                    </div>
                                    <span
                                        className={`rounded-full px-3 py-1 text-xs font-semibold capitalize ${
                                            req.status === 'approved'
                                                ? 'bg-emerald-50 text-emerald-700'
                                                : req.status === 'rejected'
                                                  ? 'bg-rose-50 text-rose-700'
                                                  : 'bg-amber-50 text-amber-800'
                                        }`}
                                    >
                                        {req.status}
                                    </span>
                                </div>

                                <div className="rounded-2xl bg-blue-50/60 p-3.5 text-sm text-slate-700">
                                    <p>{req.supporting_info}</p>
                                    {req.legal_registration_ref && (
                                        <p className="mt-1.5 text-xs font-medium text-blue-900">
                                            Registration Ref: {req.legal_registration_ref}
                                        </p>
                                    )}
                                </div>

                                {req.status === 'pending' ? (
                                    <div className="flex flex-wrap items-center gap-2 pt-1">
                                        <input
                                            value={notesById[req.id] ?? ''}
                                            onChange={(e) =>
                                                setNotesById({ ...notesById, [req.id]: e.target.value })
                                            }
                                            placeholder="Review notes (required when rejecting)"
                                            className="min-w-[240px] flex-1 rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs"
                                        />
                                        <button
                                            type="button"
                                            onClick={() => handleReview(req.id, 'approve')}
                                            className="inline-flex items-center gap-1 rounded-full bg-emerald-600 px-4 py-2 text-xs font-semibold text-white hover:bg-emerald-700"
                                        >
                                            <Check className="h-3.5 w-3.5" /> Approve
                                        </button>
                                        <button
                                            type="button"
                                            onClick={() => handleReview(req.id, 'reject')}
                                            className="inline-flex items-center gap-1 rounded-full bg-rose-600 px-4 py-2 text-xs font-semibold text-white hover:bg-rose-700"
                                        >
                                            <X className="h-3.5 w-3.5" /> Reject
                                        </button>
                                    </div>
                                ) : (
                                    req.review_notes && (
                                        <p className="text-xs text-slate-600">
                                            <span className="font-semibold">Review note:</span> {req.review_notes}
                                            {req.reviewed_at ? ` · ${formatDateTime(req.reviewed_at)}` : ''}
                                        </p>
                                    )
                                )}
                            </div>
                        ))}
                    </div>
                )}
            </div>
        </div>
    );
}

