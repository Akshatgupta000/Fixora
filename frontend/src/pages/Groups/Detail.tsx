import { useCallback, useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { toast } from 'sonner';
import { ArrowLeft, BadgeCheck, Check, FolderKanban, MapPin, Shield, Users, X } from 'lucide-react';
import api from '@/services/api';
import { useAuthStore } from '@/store/auth';

interface GroupDetailData {
    group: {
        id: number;
        name: string;
        slug: string;
        description: string | null;
        category: string;
        location: string | null;
        visibility: string;
        verification_status: string;
        verification_type: string | null;
        rules: string | null;
        member_count: number;
        creator_name?: string;
    };
    my_membership: { role: string; status: string } | null;
    members: Array<{ id: number; user_id: number; user_name: string; role: string; status: string }>;
    pending_requests: Array<{ id: number; user_id: number; user_name: string; role: string; status: string }>;
    projects: Array<{
        id: number;
        title: string;
        status: string;
        category: string | null;
        location: string | null;
        progress_pct: number;
    }>;
}

const cardSurface =
    'rounded-3xl border border-white/80 bg-white/90 shadow-[0_12px_32px_-12px_rgba(30,64,175,0.16)] backdrop-blur-sm';

export default function GroupDetailPage() {
    const { id } = useParams<{ id: string }>();
    const navigate = useNavigate();
    const { user } = useAuthStore();
    const isPlatformAdmin = user?.role === 'admin';

    const [detail, setDetail] = useState<GroupDetailData | null>(null);
    const [loading, setLoading] = useState(true);
    const [verifForm, setVerifForm] = useState({
        verification_type: 'registered_ngo',
        supporting_info: '',
        legal_registration_ref: '',
    });

    const loadDetail = useCallback(async () => {
        if (!id) return;
        setLoading(true);
        try {
            const { data } = await api.get<GroupDetailData>(`/api/v1/groups/${id}`);
            setDetail(data);
        } catch (err: unknown) {
            const msg = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
            toast.error(typeof msg === 'string' ? msg : 'Could not load group details.');
        } finally {
            setLoading(false);
        }
    }, [id]);

    useEffect(() => {
        void loadDetail();
    }, [loadDetail]);

    if (loading) {
        return <div className="p-8 text-center text-sm text-slate-600">Loading community workspace…</div>;
    }

    if (!detail) {
        return (
            <div className="p-8 text-center">
                <p className="text-slate-600">Community not found or private.</p>
                <Link to="/groups" className="mt-3 inline-block text-sm font-medium text-blue-700 hover:underline">
                    Back to Communities
                </Link>
            </div>
        );
    }

    const { group, my_membership, members, pending_requests, projects } = detail;
    const isLeader =
        isPlatformAdmin ||
        (my_membership?.status === 'active' && ['owner', 'admin'].includes(my_membership.role));

    const handleLeave = async () => {
        try {
            await api.post(`/api/v1/groups/${group.id}/leave`);
            toast.success('Left group.');
            navigate('/groups');
        } catch (err: unknown) {
            const msg = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
            toast.error(typeof msg === 'string' ? msg : 'Could not leave group.');
        }
    };

    const handleJoin = async () => {
        try {
            const { data } = await api.post<{ status: string }>(`/api/v1/groups/${group.id}/join`);
            toast.success(data.status === 'active' ? 'Joined group!' : 'Join request submitted.');
            await loadDetail();
        } catch (err: unknown) {
            const msg = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
            toast.error(typeof msg === 'string' ? msg : 'Could not join group.');
        }
    };

    const handleReviewRequest = async (userId: number, decision: 'approve' | 'reject') => {
        try {
            await api.post(`/api/v1/groups/${group.id}/members/${userId}/review`, { decision });
            toast.success(`Request ${decision}d.`);
            await loadDetail();
        } catch {
            toast.error('Failed to review membership request.');
        }
    };

    const handleRoleChange = async (userId: number, role: string) => {
        try {
            await api.patch(`/api/v1/groups/${group.id}/members/${userId}/role`, { role });
            toast.success('Member role updated.');
            await loadDetail();
        } catch (err: unknown) {
            const msg = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
            toast.error(typeof msg === 'string' ? msg : 'Could not update role.');
        }
    };

    const handleVerificationSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        try {
            await api.post(`/api/v1/groups/${group.id}/verification-request`, verifForm);
            toast.success('Verification request submitted for Platform Admin review.');
            await loadDetail();
        } catch (err: unknown) {
            const msg = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
            toast.error(typeof msg === 'string' ? msg : 'Could not submit verification request.');
        }
    };

    return (
        <div
            className="min-h-full px-4 py-6 sm:px-6 lg:px-8"
            style={{
                background: 'linear-gradient(180deg, #DBEAFE 0%, #E0F2FE 40%, #F0F9FF 75%, #EFF6FF 100%)',
            }}
        >
            <div className="mx-auto max-w-[1280px] space-y-6">
                <Link to="/groups" className="inline-flex items-center gap-1.5 text-sm font-medium text-blue-800 hover:underline">
                    <ArrowLeft className="h-4 w-4" /> All Communities
                </Link>

                <div className={`${cardSurface} p-6`}>
                    <div className="flex flex-wrap items-start justify-between gap-4">
                        <div>
                            <div className="flex flex-wrap items-center gap-2 text-xs">
                                <span className="rounded-full bg-blue-50 px-3 py-1 font-medium capitalize text-blue-800">
                                    {group.category.replace(/_/g, ' ')}
                                </span>
                                {group.verification_status === 'verified' ? (
                                    <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-3 py-1 font-medium text-emerald-700">
                                        <BadgeCheck className="h-3.5 w-3.5" /> Verified{' '}
                                        {group.verification_type?.replace(/_/g, ' ')}
                                    </span>
                                ) : (
                                    <span className="rounded-full bg-slate-100 px-3 py-1 text-slate-600">
                                        {group.verification_status === 'pending'
                                            ? 'Verification Pending'
                                            : 'Unverified Community'}
                                    </span>
                                )}
                                {group.location && (
                                    <span className="inline-flex items-center gap-1 text-slate-600">
                                        <MapPin className="h-3.5 w-3.5" /> {group.location}
                                    </span>
                                )}
                            </div>
                            <h1 className="mt-3 font-serif text-3xl text-blue-950 sm:text-4xl">{group.name}</h1>
                            {group.creator_name && (
                                <p className="mt-1 text-xs text-slate-500">
                                    Created by {group.creator_name} · {group.member_count} members
                                </p>
                            )}
                            {group.description && <p className="mt-2 max-w-3xl text-sm text-slate-600">{group.description}</p>}
                            {group.rules && (
                                <p className="mt-2 max-w-3xl rounded-2xl bg-blue-50/60 px-3.5 py-2 text-xs text-slate-600">
                                    <span className="font-semibold text-blue-900">Community rules:</span> {group.rules}
                                </p>
                            )}
                        </div>

                        <div className="flex flex-wrap items-center gap-2">
                            {!my_membership || my_membership.status === 'left' ? (
                                <button
                                    type="button"
                                    onClick={handleJoin}
                                    className="rounded-full bg-yellow-400 px-5 py-2 text-sm font-semibold text-slate-900 hover:bg-yellow-300"
                                >
                                    {group.visibility === 'public' ? 'Join Community' : 'Request to Join'}
                                </button>
                            ) : (
                                <>
                                    <span className="rounded-full bg-blue-50 px-3.5 py-1.5 text-xs font-semibold capitalize text-blue-900">
                                        Role: {my_membership.role.replace(/_/g, ' ')}
                                    </span>
                                    {my_membership.role !== 'owner' && (
                                        <button
                                            type="button"
                                            onClick={handleLeave}
                                            className="rounded-full border border-rose-200 px-4 py-1.5 text-xs font-medium text-rose-700 hover:bg-rose-50"
                                        >
                                            Leave
                                        </button>
                                    )}
                                </>
                            )}
                            <Link
                                to="/community-projects"
                                className="rounded-full bg-blue-700 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-800"
                            >
                                + Start Project
                            </Link>
                        </div>
                    </div>
                </div>

                <div className="grid gap-6 lg:grid-cols-3">
                    <div className="space-y-6 lg:col-span-2">
                        {/* Group Projects */}
                        <section className={`${cardSurface} p-6`}>
                            <h2 className="flex items-center gap-2 font-serif text-2xl text-blue-950">
                                <FolderKanban className="h-5 w-5 text-blue-600" /> Community Projects ({projects.length})
                            </h2>
                            {projects.length === 0 ? (
                                <p className="mt-3 text-sm text-slate-500">No group-owned projects yet.</p>
                            ) : (
                                <div className="mt-4 space-y-3">
                                    {projects.map((p) => (
                                        <Link
                                            key={p.id}
                                            to={`/community-projects/${p.id}`}
                                            className="flex items-center justify-between rounded-2xl border border-blue-100 bg-white p-4 hover:border-blue-300"
                                        >
                                            <div>
                                                <p className="font-medium text-blue-950">{p.title}</p>
                                                <p className="text-xs capitalize text-slate-500">
                                                    {p.status.replace(/_/g, ' ')} {p.location ? `· ${p.location}` : ''}
                                                </p>
                                            </div>
                                            <span className="rounded-full bg-blue-50 px-3 py-1 text-xs font-semibold text-blue-800">
                                                {p.progress_pct}%
                                            </span>
                                        </Link>
                                    ))}
                                </div>
                            )}
                        </section>

                        {/* Pending Requests (Leaders) */}
                        {isLeader && pending_requests.length > 0 && (
                            <section className={`${cardSurface} p-6`}>
                                <h2 className="font-serif text-2xl text-blue-950">
                                    Pending Membership Requests ({pending_requests.length})
                                </h2>
                                <div className="mt-3 space-y-2.5">
                                    {pending_requests.map((req) => (
                                        <div
                                            key={req.id}
                                            className="flex items-center justify-between rounded-2xl bg-blue-50/70 px-4 py-3"
                                        >
                                            <span className="text-sm font-medium text-slate-800">{req.user_name}</span>
                                            <div className="flex gap-2">
                                                <button
                                                    type="button"
                                                    onClick={() => handleReviewRequest(req.user_id, 'approve')}
                                                    className="inline-flex items-center gap-1 rounded-full bg-emerald-600 px-3 py-1 text-xs font-medium text-white"
                                                >
                                                    <Check className="h-3.5 w-3.5" /> Approve
                                                </button>
                                                <button
                                                    type="button"
                                                    onClick={() => handleReviewRequest(req.user_id, 'reject')}
                                                    className="inline-flex items-center gap-1 rounded-full bg-rose-600 px-3 py-1 text-xs font-medium text-white"
                                                >
                                                    <X className="h-3.5 w-3.5" /> Reject
                                                </button>
                                            </div>
                                        </div>
                                    ))}
                                </div>
                            </section>
                        )}

                        {/* Verification Request Form (for unverified group leaders) */}
                        {isLeader && group.verification_status === 'unverified' && (
                            <form onSubmit={handleVerificationSubmit} className={`${cardSurface} space-y-3 p-6`}>
                                <h2 className="flex items-center gap-2 font-serif text-2xl text-blue-950">
                                    <Shield className="h-5 w-5 text-blue-600" /> Request Institutional Verification
                                </h2>
                                <p className="text-xs text-slate-600">
                                    Reviewed by Platform Administrators. Legal registration details remain private.
                                </p>
                                <div className="grid gap-3 sm:grid-cols-2">
                                    <select
                                        value={verifForm.verification_type}
                                        onChange={(e) =>
                                            setVerifForm({ ...verifForm, verification_type: e.target.value })
                                        }
                                        className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm"
                                    >
                                        <option value="university_affiliated">University-affiliated</option>
                                        <option value="registered_ngo">Registered NGO</option>
                                        <option value="residential_society">Residential Society</option>
                                        <option value="registered_organization">Registered Organization</option>
                                        <option value="other_institution">Other Institution</option>
                                    </select>
                                    <input
                                        value={verifForm.legal_registration_ref}
                                        onChange={(e) =>
                                            setVerifForm({ ...verifForm, legal_registration_ref: e.target.value })
                                        }
                                        placeholder="Registration / affiliation ID (optional)"
                                        className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm"
                                    />
                                </div>
                                <textarea
                                    required
                                    rows={2}
                                    value={verifForm.supporting_info}
                                    onChange={(e) => setVerifForm({ ...verifForm, supporting_info: e.target.value })}
                                    placeholder="Provide supporting details for verification..."
                                    className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm"
                                />
                                <button
                                    type="submit"
                                    className="rounded-full bg-blue-700 px-5 py-2 text-xs font-semibold text-white hover:bg-blue-800"
                                >
                                    Submit Verification Request
                                </button>
                            </form>
                        )}
                    </div>

                    {/* Members Sidebar */}
                    <section className={`${cardSurface} p-6`}>
                        <h2 className="flex items-center gap-2 font-serif text-2xl text-blue-950">
                            <Users className="h-5 w-5 text-blue-600" /> Members ({members.length})
                        </h2>
                        <div className="mt-4 space-y-2.5">
                            {members.map((m) => (
                                <div
                                    key={m.id}
                                    className="flex items-center justify-between gap-2 rounded-2xl bg-blue-50/60 px-3.5 py-2.5 text-sm"
                                >
                                    <span className="truncate font-medium text-slate-800">{m.user_name}</span>
                                    {isLeader && m.role !== 'owner' ? (
                                        <select
                                            value={m.role}
                                            onChange={(e) => handleRoleChange(m.user_id, e.target.value)}
                                            className="rounded-lg border border-blue-200 bg-white px-2 py-1 text-xs capitalize"
                                        >
                                            <option value="member">Member</option>
                                            <option value="coordinator">Coordinator</option>
                                            <option value="project_lead">Project Lead</option>
                                            <option value="admin">Admin</option>
                                        </select>
                                    ) : (
                                        <span className="rounded-full bg-white px-2.5 py-0.5 text-xs font-medium capitalize text-blue-800">
                                            {m.role.replace(/_/g, ' ')}
                                        </span>
                                    )}
                                </div>
                            ))}
                        </div>
                    </section>
                </div>
            </div>
        </div>
    );
}

