import { useCallback, useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { toast } from 'sonner';
import { ArrowLeft, Check, Flag, HandHelping, MapPin, MessageSquare, Package, Pencil, Reply, Trash2, Users, X } from 'lucide-react';
import api from '@/services/api';
import { useAuthStore } from '@/store/auth';
import { formatDateTime } from '@/lib/utils';

interface WorkspaceData {
    project: {
        id: number;
        title: string;
        description: string | null;
        objectives: string | null;
        category: string | null;
        location: string | null;
        status: string;
        progress_pct: number;
        required_volunteers: number;
        required_skills: string[];
        owner_name: string | null;
        owner_group_name: string | null;
        requires_approval: boolean;
    };
    permissions: { is_manager: boolean; is_owner: boolean };
    my_membership: { role: string; assigned_responsibility: string | null } | null;
    my_application: { id: number; status: string } | null;
    linked_issues: Array<{ id: number; title: string; status: string; location: string | null; severity: string | null }>;
    members: Array<{ id: number; user_id: number; user_name: string; role: string; assigned_responsibility: string | null }>;
    volunteer_applications: Array<{
        id: number;
        user_id: number;
        user_name: string;
        message: string | null;
        skills_offered: string[];
        status: string;
    }>;
    tasks: Array<{ id: number; title: string; status: string; description: string | null }>;
    updates: Array<{ id: number; title: string; body: string; author_name: string; created_at: string | null }>;
    resources: Array<{
        id: number;
        resource_type: string;
        name: string;
        quantity_needed: number;
        quantity_pledged?: number;
        quantity_fulfilled: number;
        remaining: number;
        unit: string | null;
    }>;
    resource_contributions: Array<{
        id: number;
        requirement_id: number;
        contributor_name: string;
        quantity: number;
        status: string;
    }>;
    group_collaborations: Array<{
        id: number;
        group_id: number;
        group_name: string;
        role_description: string | null;
        status: string;
        can_respond?: boolean;
    }>;
    impact_assessments: Array<{
        id: number;
        total_impact_score: number;
        status: string;
        measurement_stage?: string;
        methodology_notes?: string | null;
    }>;
}

interface ProjectCommentItem {
    id: number;
    project_id: number;
    user_id: number;
    author_name: string;
    parent_id: number | null;
    content: string;
    is_flagged: boolean;
    created_at: string | null;
}

const cardSurface =
    'rounded-3xl border border-white/80 bg-white/90 shadow-[0_12px_32px_-12px_rgba(30,64,175,0.16)] backdrop-blur-sm';

export default function CommunityProjectDetailPage() {
    const { id } = useParams<{ id: string }>();
    const { user } = useAuthStore();
    const [ws, setWs] = useState<WorkspaceData | null>(null);
    const [loading, setLoading] = useState(true);
    const [comments, setComments] = useState<ProjectCommentItem[]>([]);
    const [commentText, setCommentText] = useState('');
    const [replyTo, setReplyTo] = useState<number | null>(null);
    const [editingId, setEditingId] = useState<number | null>(null);
    const [editingText, setEditingText] = useState('');

    const [availableGroups, setAvailableGroups] = useState<Array<{ id: number; name: string }>>([]);
    const [collabGroupId, setCollabGroupId] = useState('');
    const [collabRoleDesc, setCollabRoleDesc] = useState('');

    const [volMsg, setVolMsg] = useState('');
    const [taskTitle, setTaskTitle] = useState('');
    const [updTitle, setUpdTitle] = useState('');
    const [updBody, setUpdBody] = useState('');
    const [resForm, setResForm] = useState({ name: '', resource_type: 'materials', quantity_needed: 10, unit: 'units' });
    const [pledgeQty, setPledgeQty] = useState<Record<number, number>>({});
    const [impactForm, setImpactForm] = useState({
        beneficiaries: 50,
        volunteer_hours: 20,
        activities_performed: '',
        lessons_learned: '',
        measurement_stage: 'SELF_REPORTED',
        mark_completed: true,
    });

    const loadWorkspace = useCallback(async () => {
        if (!id) return;
        setLoading(true);
        try {
            const [wsRes, commRes, grpRes] = await Promise.all([
                api.get<WorkspaceData>(`/api/v1/projects/${id}/workspace`),
                api.get<ProjectCommentItem[]>(`/api/v1/projects/${id}/comments`).catch(() => ({ data: [] as ProjectCommentItem[] })),
                api.get<Array<{ id: number; name: string }>>('/api/v1/groups').catch(() => ({ data: [] as Array<{ id: number; name: string }> })),
            ]);
            setWs(wsRes.data);
            setComments(commRes.data);
            setAvailableGroups(grpRes.data);
        } catch {
            toast.error('Could not load project workspace.');
        } finally {
            setLoading(false);
        }
    }, [id]);

    useEffect(() => {
        void loadWorkspace();
    }, [loadWorkspace]);

    if (loading) return <div className="p-8 text-center text-sm text-slate-600">Loading project workspace…</div>;
    if (!ws) return <div className="p-8 text-center text-sm text-slate-600">Project not found.</div>;

    const { project, permissions, my_membership, my_application } = ws;

    const handleVolunteerApply = async (e: React.FormEvent) => {
        e.preventDefault();
        try {
            const { data } = await api.post<{ status: string }>(`/api/v1/projects/${project.id}/volunteer`, {
                message: volMsg.trim() || null,
            });
            toast.success(
                data.status === 'accepted'
                    ? 'You joined the project as a volunteer!'
                    : 'Volunteer application submitted!',
            );
            setVolMsg('');
            await loadWorkspace();
        } catch (err: unknown) {
            const msg = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
            toast.error(typeof msg === 'string' ? msg : 'Could not apply.');
        }
    };

    const handleReviewVolunteer = async (appId: number, decision: 'accept' | 'reject') => {
        try {
            await api.post(`/api/v1/projects/${project.id}/volunteer/${appId}/review`, { decision });
            toast.success(`Application ${decision}ed.`);
            await loadWorkspace();
        } catch {
            toast.error('Failed to review application.');
        }
    };

    const handleAddTask = async (e: React.FormEvent) => {
        e.preventDefault();
        if (!taskTitle.trim()) return;
        try {
            await api.post(`/api/v1/projects/${project.id}/tasks`, { title: taskTitle.trim() });
            setTaskTitle('');
            await loadWorkspace();
        } catch {
            toast.error('Could not add task.');
        }
    };

    const handleToggleTask = async (taskId: number, currentStatus: string) => {
        const nextStatus = currentStatus === 'done' ? 'todo' : 'done';
        try {
            await api.patch(`/api/v1/projects/tasks/${taskId}`, { status: nextStatus });
            await loadWorkspace();
        } catch {
            toast.error('Could not update task.');
        }
    };

    const handleAddUpdate = async (e: React.FormEvent) => {
        e.preventDefault();
        if (!updTitle.trim() || !updBody.trim()) return;
        try {
            await api.post(`/api/v1/projects/${project.id}/updates`, {
                title: updTitle.trim(),
                body: updBody.trim(),
            });
            setUpdTitle('');
            setUpdBody('');
            toast.success('Progress update published.');
            await loadWorkspace();
        } catch {
            toast.error('Could not publish update.');
        }
    };

    const handleAddResource = async (e: React.FormEvent) => {
        e.preventDefault();
        if (!resForm.name.trim()) return;
        try {
            await api.post(`/api/v1/projects/${project.id}/resources`, resForm);
            setResForm({ name: '', resource_type: 'materials', quantity_needed: 10, unit: 'units' });
            await loadWorkspace();
        } catch {
            toast.error('Could not add resource requirement.');
        }
    };

    const handlePledgeResource = async (reqId: number) => {
        const quantity = pledgeQty[reqId] || 1;
        try {
            await api.post(`/api/v1/projects/${project.id}/resources/${reqId}/contribute`, { quantity });
            toast.success('Contribution pledged! Pending project manager confirmation.');
            await loadWorkspace();
        } catch {
            toast.error('Could not submit pledge.');
        }
    };

    const handleConfirmContribution = async (contribId: number) => {
        try {
            await api.patch(`/api/v1/projects/resources/contributions/${contribId}`, { status: 'confirmed' });
            toast.success('Contribution confirmed!');
            await loadWorkspace();
        } catch {
            toast.error('Could not confirm contribution.');
        }
    };

    const handleProgressChange = async (pct: number) => {
        try {
            await api.patch(`/api/v1/projects/${project.id}/community`, {
                progress_pct: pct,
                status: pct === 100 ? 'completed' : 'in_progress',
            });
            await loadWorkspace();
        } catch {
            toast.error('Could not update progress.');
        }
    };

    const handlePublishImpact = async (e: React.FormEvent) => {
        e.preventDefault();
        try {
            await api.post(`/api/v1/projects/${project.id}/impact-report`, impactForm);
            toast.success('Impact report published!');
            setImpactForm({
                beneficiaries: 50,
                volunteer_hours: 20,
                activities_performed: '',
                lessons_learned: '',
                measurement_stage: 'SELF_REPORTED',
                mark_completed: true,
            });
            await loadWorkspace();
        } catch {
            toast.error('Could not publish impact report.');
        }
    };

    const handleInviteGroup = async (e: React.FormEvent) => {
        e.preventDefault();
        if (!collabGroupId) return;
        try {
            await api.post(`/api/v1/projects/${project.id}/group-collaborations`, {
                group_id: Number(collabGroupId),
                role_description: collabRoleDesc.trim() || undefined,
            });
            toast.success('Collaboration invitation sent!');
            setCollabGroupId('');
            setCollabRoleDesc('');
            await loadWorkspace();
        } catch (err: unknown) {
            const detail = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
            toast.error(typeof detail === 'string' ? detail : 'Could not invite group.');
        }
    };

    const handleRespondCollab = async (collabId: number, decision: 'accept' | 'reject') => {
        try {
            await api.post(`/api/v1/projects/group-collaborations/${collabId}/respond`, { decision });
            toast.success(`Collaboration ${decision}ed.`);
            await loadWorkspace();
        } catch {
            toast.error('Could not respond to collaboration.');
        }
    };

    const handlePostComment = async (e: React.FormEvent) => {
        e.preventDefault();
        if (!commentText.trim()) return;
        try {
            await api.post(`/api/v1/projects/${project.id}/comments`, {
                content: commentText.trim(),
                parent_id: replyTo,
            });
            setCommentText('');
            setReplyTo(null);
            await loadWorkspace();
        } catch {
            toast.error('Could not post comment.');
        }
    };

    const handleSaveEditComment = async (commentId: number) => {
        if (!editingText.trim()) return;
        try {
            await api.patch(`/api/v1/projects/comments/${commentId}`, { content: editingText.trim() });
            setEditingId(null);
            setEditingText('');
            await loadWorkspace();
        } catch {
            toast.error('Could not edit comment.');
        }
    };

    const handleDeleteComment = async (commentId: number) => {
        try {
            await api.delete(`/api/v1/projects/comments/${commentId}`);
            toast.success('Comment deleted.');
            await loadWorkspace();
        } catch {
            toast.error('Could not delete comment.');
        }
    };

    const handleReportComment = async (commentId: number) => {
        try {
            await api.post(`/api/v1/projects/comments/${commentId}/report`, { reason: 'Inappropriate content' });
            toast.success('Comment reported for moderation.');
            await loadWorkspace();
        } catch {
            toast.error('Could not report comment.');
        }
    };

    return (
        <div
            className="min-h-full px-4 py-6 sm:px-6 lg:px-8"
            style={{
                background: 'linear-gradient(180deg, #DBEAFE 0%, #E0F2FE 40%, #F0F9FF 75%, #EFF6FF 100%)',
            }}
        >
            <div className="mx-auto max-w-[1360px] space-y-6">
                <Link
                    to="/community-projects"
                    className="inline-flex items-center gap-1.5 text-sm font-medium text-blue-800 hover:underline"
                >
                    <ArrowLeft className="h-4 w-4" /> All Projects
                </Link>

                {/* Header */}
                <div className={`${cardSurface} p-6`}>
                    <div className="flex flex-wrap items-start justify-between gap-4">
                        <div>
                            <div className="flex flex-wrap items-center gap-2 text-xs">
                                <span className="rounded-full bg-blue-50 px-3 py-1 font-medium text-blue-800">
                                    {project.category || 'Community'}
                                </span>
                                <span className="rounded-full bg-amber-50 px-3 py-1 font-medium capitalize text-amber-800">
                                    {project.status.replace(/_/g, ' ')}
                                </span>
                                {project.location && (
                                    <span className="inline-flex items-center gap-1 text-slate-600">
                                        <MapPin className="h-3.5 w-3.5" /> {project.location}
                                    </span>
                                )}
                            </div>
                            <h1 className="mt-3 font-serif text-3xl text-blue-950 sm:text-4xl">{project.title}</h1>
                            <p className="mt-1 text-xs text-slate-500">
                                Owned by {project.owner_group_name || project.owner_name || 'Community Member'}
                            </p>
                            {project.description && <p className="mt-3 max-w-3xl text-sm text-slate-600">{project.description}</p>}
                        </div>

                        <div className="min-w-[180px] rounded-2xl bg-blue-50/70 p-4 text-right">
                            <div className="text-2xl font-semibold text-blue-950">{project.progress_pct}%</div>
                            <div className="text-xs text-slate-600">Overall progress</div>
                            {permissions.is_manager && (
                                <div className="mt-2 flex justify-end gap-1">
                                    {[25, 50, 75, 100].map((pct) => (
                                        <button
                                            key={pct}
                                            type="button"
                                            onClick={() => handleProgressChange(pct)}
                                            className="rounded-full bg-white px-2 py-0.5 text-[11px] font-medium text-blue-800 ring-1 ring-blue-100 hover:bg-blue-700 hover:text-white"
                                        >
                                            {pct}%
                                        </button>
                                    ))}
                                </div>
                            )}
                        </div>
                    </div>
                </div>

                <div className="grid gap-6 lg:grid-cols-3">
                    {/* Main Workspace */}
                    <div className="space-y-6 lg:col-span-2">
                        {/* Linked Issues */}
                        <section className={`${cardSurface} p-6`}>
                            <h2 className="font-serif text-2xl text-blue-950">
                                Linked Community Issues ({ws.linked_issues.length})
                            </h2>
                            {ws.linked_issues.length === 0 ? (
                                <p className="mt-2 text-sm text-slate-500">No community issues linked yet.</p>
                            ) : (
                                <div className="mt-3 space-y-2">
                                    {ws.linked_issues.map((iss) => (
                                        <Link
                                            key={iss.id}
                                            to={`/feedback/${iss.id}`}
                                            className="flex items-center justify-between rounded-2xl bg-blue-50/60 px-4 py-2.5 text-sm hover:bg-blue-100/70"
                                        >
                                            <span className="font-medium text-blue-950">{iss.title}</span>
                                            <span className="text-xs capitalize text-slate-600">
                                                {iss.status.replace(/_/g, ' ')}
                                            </span>
                                        </Link>
                                    ))}
                                </div>
                            )}
                        </section>

                        {/* Resources */}
                        <section className={`${cardSurface} space-y-4 p-6`}>
                            <h2 className="flex items-center gap-2 font-serif text-2xl text-blue-950">
                                <Package className="h-5 w-5 text-blue-600" /> Resource Requirements ({ws.resources.length})
                            </h2>
                            {ws.resources.map((r) => (
                                <div key={r.id} className="rounded-2xl border border-blue-100 bg-white p-4">
                                    <div className="flex flex-wrap items-center justify-between gap-2">
                                        <div>
                                            <p className="font-medium text-blue-950">{r.name}</p>
                                            <p className="text-xs text-slate-500">
                                                Confirmed: {r.quantity_fulfilled} / {r.quantity_needed} {r.unit || 'units'} · Pledged (unverified): {r.quantity_pledged ?? 0} · Remaining: {r.remaining}
                                            </p>
                                        </div>
                                        <div className="flex items-center gap-2">
                                            <input
                                                type="number"
                                                min={1}
                                                value={pledgeQty[r.id] ?? 1}
                                                onChange={(e) =>
                                                    setPledgeQty({ ...pledgeQty, [r.id]: Number(e.target.value) })
                                                }
                                                className="w-16 rounded-xl border border-slate-200 px-2 py-1 text-xs"
                                            />
                                            <button
                                                type="button"
                                                onClick={() => handlePledgeResource(r.id)}
                                                className="rounded-full bg-yellow-400 px-3 py-1 text-xs font-semibold text-slate-900 hover:bg-yellow-300"
                                            >
                                                Pledge
                                            </button>
                                        </div>
                                    </div>
                                </div>
                            ))}

                            {ws.resource_contributions.length > 0 && (
                                <div className="space-y-2 border-t border-blue-50 pt-3">
                                    <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                                        Contributions
                                    </p>
                                    {ws.resource_contributions.map((c) => (
                                        <div
                                            key={c.id}
                                            className="flex items-center justify-between rounded-xl bg-blue-50/50 px-3 py-2 text-xs"
                                        >
                                            <span>
                                                {c.contributor_name} pledged {c.quantity} ({c.status})
                                            </span>
                                            {permissions.is_manager && c.status === 'pledged' && (
                                                <button
                                                    type="button"
                                                    onClick={() => handleConfirmContribution(c.id)}
                                                    className="rounded-full bg-emerald-600 px-2.5 py-0.5 font-medium text-white"
                                                >
                                                    Confirm
                                                </button>
                                            )}
                                        </div>
                                    ))}
                                </div>
                            )}

                            {permissions.is_manager && (
                                <form onSubmit={handleAddResource} className="grid gap-2 border-t border-blue-50 pt-3 sm:grid-cols-4">
                                    <input
                                        placeholder="Resource name"
                                        value={resForm.name}
                                        onChange={(e) => setResForm({ ...resForm, name: e.target.value })}
                                        className="rounded-xl border border-slate-200 px-3 py-1.5 text-xs"
                                    />
                                    <select
                                        value={resForm.resource_type}
                                        onChange={(e) => setResForm({ ...resForm, resource_type: e.target.value })}
                                        className="rounded-xl border border-slate-200 px-3 py-1.5 text-xs"
                                    >
                                        <option value="materials">Materials</option>
                                        <option value="equipment">Equipment</option>
                                        <option value="volunteer_hours">Volunteer Hours</option>
                                        <option value="professional_skills">Professional Skills</option>
                                        <option value="transportation">Transportation</option>
                                        <option value="venue">Venue / Space</option>
                                    </select>
                                    <input
                                        type="number"
                                        min={1}
                                        value={resForm.quantity_needed}
                                        onChange={(e) =>
                                            setResForm({ ...resForm, quantity_needed: Number(e.target.value) })
                                        }
                                        className="rounded-xl border border-slate-200 px-3 py-1.5 text-xs"
                                    />
                                    <button
                                        type="submit"
                                        className="rounded-full bg-blue-700 px-3 py-1.5 text-xs font-semibold text-white"
                                    >
                                        + Add Requirement
                                    </button>
                                </form>
                            )}
                        </section>

                        {/* Tasks & Progress Updates */}
                        <div className="grid gap-4 sm:grid-cols-2">
                            <section className={`${cardSurface} space-y-3 p-5`}>
                                <h2 className="font-serif text-xl text-blue-950">Tasks ({ws.tasks.length})</h2>
                                {ws.tasks.map((t) => (
                                    <button
                                        key={t.id}
                                        type="button"
                                        onClick={() => handleToggleTask(t.id, t.status)}
                                        className="flex w-full items-center justify-between rounded-xl bg-blue-50/60 px-3 py-2 text-left text-xs"
                                    >
                                        <span className={t.status === 'done' ? 'line-through text-slate-400' : 'text-slate-800'}>
                                            {t.title}
                                        </span>
                                        <span className="capitalize text-blue-700">{t.status.replace(/_/g, ' ')}</span>
                                    </button>
                                ))}
                                {permissions.is_manager && (
                                    <form onSubmit={handleAddTask} className="flex gap-1.5 pt-2">
                                        <input
                                            placeholder="New task..."
                                            value={taskTitle}
                                            onChange={(e) => setTaskTitle(e.target.value)}
                                            className="flex-1 rounded-xl border border-slate-200 px-2.5 py-1.5 text-xs"
                                        />
                                        <button type="submit" className="rounded-full bg-blue-700 px-3 py-1.5 text-xs text-white">
                                            Add
                                        </button>
                                    </form>
                                )}
                            </section>

                            <section className={`${cardSurface} space-y-3 p-5`}>
                                <h2 className="font-serif text-xl text-blue-950">Updates ({ws.updates.length})</h2>
                                {ws.updates.map((u) => (
                                    <div key={u.id} className="rounded-xl bg-blue-50/60 p-3 text-xs">
                                        <p className="font-semibold text-blue-950">{u.title}</p>
                                        <p className="mt-1 text-slate-600">{u.body}</p>
                                    </div>
                                ))}
                                {permissions.is_manager && (
                                    <form onSubmit={handleAddUpdate} className="space-y-1.5 pt-2">
                                        <input
                                            placeholder="Update title"
                                            value={updTitle}
                                            onChange={(e) => setUpdTitle(e.target.value)}
                                            className="w-full rounded-xl border border-slate-200 px-2.5 py-1.5 text-xs"
                                        />
                                        <textarea
                                            rows={2}
                                            placeholder="Share progress..."
                                            value={updBody}
                                            onChange={(e) => setUpdBody(e.target.value)}
                                            className="w-full rounded-xl border border-slate-200 px-2.5 py-1.5 text-xs"
                                        />
                                        <button type="submit" className="rounded-full bg-blue-700 px-3 py-1.5 text-xs text-white">
                                            Publish Update
                                        </button>
                                    </form>
                                )}
                            </section>
                        </div>

                        {/* Impact Reports */}
                        <section className={`${cardSurface} space-y-4 p-6`}>
                            <h2 className="font-serif text-2xl text-blue-950">
                                Completion &amp; Impact Reports ({ws.impact_assessments.length})
                            </h2>
                            {ws.impact_assessments.length === 0 ? (
                                <p className="text-xs text-slate-500">No impact report published yet.</p>
                            ) : (
                                <div className="space-y-2.5">
                                    {ws.impact_assessments.map((ia) => (
                                        <div key={ia.id} className="rounded-2xl border border-blue-100 bg-blue-50/40 p-4 text-xs">
                                            <div className="flex flex-wrap items-center justify-between gap-2">
                                                <span className="font-semibold text-blue-950">
                                                    Impact Score: {ia.total_impact_score}/100
                                                </span>
                                                <span className="rounded-full bg-white px-2.5 py-0.5 font-medium text-blue-800 ring-1 ring-blue-100">
                                                    {ia.measurement_stage || 'SELF_REPORTED'} · {ia.status}
                                                </span>
                                            </div>
                                            {ia.methodology_notes && (
                                                <p className="mt-2 whitespace-pre-line text-slate-600">{ia.methodology_notes}</p>
                                            )}
                                        </div>
                                    ))}
                                </div>
                            )}

                            {permissions.is_manager && (
                                <form onSubmit={handlePublishImpact} className="space-y-3 border-t border-blue-50 pt-4">
                                    <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                                        Publish Impact Report
                                    </p>
                                    <div className="grid gap-3 sm:grid-cols-3">
                                        <div>
                                            <label className="text-xs text-slate-600">Beneficiaries</label>
                                            <input
                                                type="number"
                                                min={0}
                                                value={impactForm.beneficiaries}
                                                onChange={(e) => setImpactForm({ ...impactForm, beneficiaries: Number(e.target.value) })}
                                                className="mt-1 w-full rounded-xl border border-slate-200 px-3 py-1.5 text-xs"
                                            />
                                        </div>
                                        <div>
                                            <label className="text-xs text-slate-600">Volunteer Hours</label>
                                            <input
                                                type="number"
                                                min={0}
                                                value={impactForm.volunteer_hours}
                                                onChange={(e) => setImpactForm({ ...impactForm, volunteer_hours: Number(e.target.value) })}
                                                className="mt-1 w-full rounded-xl border border-slate-200 px-3 py-1.5 text-xs"
                                            />
                                        </div>
                                        <div>
                                            <label className="text-xs text-slate-600">Measurement Stage</label>
                                            <select
                                                value={impactForm.measurement_stage}
                                                onChange={(e) => setImpactForm({ ...impactForm, measurement_stage: e.target.value })}
                                                className="mt-1 w-full rounded-xl border border-slate-200 px-3 py-1.5 text-xs"
                                            >
                                                <option value="ESTIMATED">ESTIMATED</option>
                                                <option value="SELF_REPORTED">SELF_REPORTED</option>
                                            </select>
                                        </div>
                                    </div>
                                    <textarea
                                        required
                                        rows={2}
                                        placeholder="Activities performed & real-world outcomes..."
                                        value={impactForm.activities_performed}
                                        onChange={(e) => setImpactForm({ ...impactForm, activities_performed: e.target.value })}
                                        className="w-full rounded-xl border border-slate-200 px-3 py-2 text-xs"
                                    />
                                    <input
                                        placeholder="Lessons learned (optional)"
                                        value={impactForm.lessons_learned}
                                        onChange={(e) => setImpactForm({ ...impactForm, lessons_learned: e.target.value })}
                                        className="w-full rounded-xl border border-slate-200 px-3 py-1.5 text-xs"
                                    />
                                    <button
                                        type="submit"
                                        className="rounded-full bg-yellow-400 px-5 py-2 text-xs font-semibold text-slate-900 hover:bg-yellow-300"
                                    >
                                        Publish Impact Report
                                    </button>
                                </form>
                            )}
                        </section>
                    </div>

                    {/* Right Column: Volunteer & Team */}
                    <div className="space-y-6">
                        {!my_membership && (
                            <section className={`${cardSurface} p-5`}>
                                <h2 className="flex items-center gap-2 font-serif text-xl text-blue-950">
                                    <HandHelping className="h-4 w-4 text-blue-600" /> Volunteer for This Project
                                </h2>
                                {my_application?.status === 'pending' ? (
                                    <p className="mt-2 text-xs text-amber-700">
                                        Your volunteer application is pending review.
                                    </p>
                                ) : (
                                    <form onSubmit={handleVolunteerApply} className="mt-3 space-y-2.5">
                                        <textarea
                                            rows={2}
                                            value={volMsg}
                                            onChange={(e) => setVolMsg(e.target.value)}
                                            placeholder="How would you like to help?"
                                            className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs"
                                        />
                                        <button
                                            type="submit"
                                            className="w-full rounded-full bg-yellow-400 py-2 text-xs font-semibold text-slate-900 hover:bg-yellow-300"
                                        >
                                            Apply to Volunteer
                                        </button>
                                    </form>
                                )}
                            </section>
                        )}

                        {permissions.is_manager && ws.volunteer_applications.length > 0 && (
                            <section className={`${cardSurface} space-y-2.5 p-5`}>
                                <h2 className="font-serif text-xl text-blue-950">
                                    Volunteer Applications ({ws.volunteer_applications.filter((a) => a.status === 'pending').length})
                                </h2>
                                {ws.volunteer_applications
                                    .filter((a) => a.status === 'pending')
                                    .map((app) => (
                                        <div key={app.id} className="rounded-2xl bg-blue-50/70 p-3 text-xs">
                                            <p className="font-semibold text-slate-800">{app.user_name}</p>
                                            {app.message && <p className="mt-1 text-slate-600">{app.message}</p>}
                                            <div className="mt-2 flex gap-2">
                                                <button
                                                    type="button"
                                                    onClick={() => handleReviewVolunteer(app.id, 'accept')}
                                                    className="inline-flex items-center gap-1 rounded-full bg-emerald-600 px-2.5 py-1 text-white"
                                                >
                                                    <Check className="h-3 w-3" /> Accept
                                                </button>
                                                <button
                                                    type="button"
                                                    onClick={() => handleReviewVolunteer(app.id, 'reject')}
                                                    className="inline-flex items-center gap-1 rounded-full bg-rose-600 px-2.5 py-1 text-white"
                                                >
                                                    <X className="h-3 w-3" /> Reject
                                                </button>
                                            </div>
                                        </div>
                                    ))}
                            </section>
                        )}

                        <section className={`${cardSurface} space-y-2.5 p-5`}>
                            <h2 className="flex items-center gap-2 font-serif text-xl text-blue-950">
                                <Users className="h-4 w-4 text-blue-600" /> Project Team ({ws.members.length})
                            </h2>
                            {ws.members.map((m) => (
                                <div
                                    key={m.id}
                                    className="flex items-center justify-between rounded-2xl bg-blue-50/60 px-3 py-2 text-xs"
                                >
                                    <span className="font-medium text-slate-800">{m.user_name}</span>
                                    <span className="capitalize text-blue-800">{m.role}</span>
                                </div>
                            ))}
                        </section>

                        {/* Group Collaborations */}
                        <section className={`${cardSurface} space-y-3 p-5`}>
                            <h2 className="font-serif text-xl text-blue-950">
                                Collaborating Groups ({ws.group_collaborations.length})
                            </h2>
                            {ws.group_collaborations.length === 0 ? (
                                <p className="text-xs text-slate-500">No collaborating groups yet.</p>
                            ) : (
                                <div className="space-y-2">
                                    {ws.group_collaborations.map((gc) => (
                                        <div key={gc.id} className="rounded-2xl bg-blue-50/60 p-3 text-xs">
                                            <div className="flex items-center justify-between gap-2">
                                                <Link
                                                    to={`/groups/${gc.group_id}`}
                                                    className="font-semibold text-blue-950 hover:underline"
                                                >
                                                    {gc.group_name}
                                                </Link>
                                                <span className="rounded-full bg-white px-2 py-0.5 capitalize text-blue-800">
                                                    {gc.status}
                                                </span>
                                            </div>
                                            {gc.role_description && (
                                                <p className="mt-1 text-slate-600">{gc.role_description}</p>
                                            )}
                                            {gc.can_respond && (
                                                <div className="mt-2 flex gap-2">
                                                    <button
                                                        type="button"
                                                        onClick={() => handleRespondCollab(gc.id, 'accept')}
                                                        className="rounded-full bg-emerald-600 px-2.5 py-0.5 text-white"
                                                    >
                                                        Accept
                                                    </button>
                                                    <button
                                                        type="button"
                                                        onClick={() => handleRespondCollab(gc.id, 'reject')}
                                                        className="rounded-full bg-rose-600 px-2.5 py-0.5 text-white"
                                                    >
                                                        Decline
                                                    </button>
                                                </div>
                                            )}
                                        </div>
                                    ))}
                                </div>
                            )}

                            {permissions.is_manager && (
                                <form onSubmit={handleInviteGroup} className="space-y-2 border-t border-blue-50 pt-3">
                                    <select
                                        value={collabGroupId}
                                        onChange={(e) => setCollabGroupId(e.target.value)}
                                        className="w-full rounded-xl border border-slate-200 bg-white px-2.5 py-1.5 text-xs"
                                    >
                                        <option value="">Select a group to invite…</option>
                                        {availableGroups.map((g) => (
                                            <option key={g.id} value={g.id}>
                                                {g.name}
                                            </option>
                                        ))}
                                    </select>
                                    <input
                                        value={collabRoleDesc}
                                        onChange={(e) => setCollabRoleDesc(e.target.value)}
                                        placeholder="Assigned responsibility (e.g. Volunteer outreach)"
                                        className="w-full rounded-xl border border-slate-200 bg-white px-2.5 py-1.5 text-xs"
                                    />
                                    <button
                                        type="submit"
                                        className="w-full rounded-full bg-blue-700 py-1.5 text-xs font-semibold text-white hover:bg-blue-800"
                                    >
                                        Invite Group
                                    </button>
                                </form>
                            )}
                        </section>

                        {/* Project Discussion Thread */}
                        <section className={`${cardSurface} space-y-3 p-5`}>
                            <h2 className="flex items-center gap-2 font-serif text-xl text-blue-950">
                                <MessageSquare className="h-4 w-4 text-blue-600" /> Project Discussion ({comments.length})
                            </h2>

                            <form onSubmit={handlePostComment} className="space-y-2">
                                {replyTo && (
                                    <div className="flex items-center justify-between text-[11px] text-blue-700">
                                        <span>Replying to comment #{replyTo}</span>
                                        <button type="button" onClick={() => setReplyTo(null)} className="underline">
                                            Cancel
                                        </button>
                                    </div>
                                )}
                                <textarea
                                    rows={2}
                                    value={commentText}
                                    onChange={(e) => setCommentText(e.target.value)}
                                    placeholder="Share ideas or coordinate with the team..."
                                    className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs"
                                />
                                <button
                                    type="submit"
                                    className="rounded-full bg-yellow-400 px-4 py-1.5 text-xs font-semibold text-slate-900 hover:bg-yellow-300"
                                >
                                    {replyTo ? 'Post Reply' : 'Post Comment'}
                                </button>
                            </form>

                            <div className="space-y-2.5">
                                {comments.map((c) => (
                                    <div
                                        key={c.id}
                                        className={`rounded-2xl bg-blue-50/60 p-3 text-xs ${c.parent_id ? 'ml-4 border-l-2 border-blue-200' : ''}`}
                                    >
                                        <div className="flex items-center justify-between gap-2">
                                            <span className="font-semibold text-blue-950">{c.author_name}</span>
                                            <span className="text-[10px] text-slate-500">
                                                {c.created_at ? formatDateTime(c.created_at) : ''}
                                            </span>
                                        </div>

                                        {editingId === c.id ? (
                                            <div className="mt-2 flex gap-1.5">
                                                <input
                                                    value={editingText}
                                                    onChange={(e) => setEditingText(e.target.value)}
                                                    className="flex-1 rounded-lg border border-slate-200 bg-white px-2 py-1 text-xs"
                                                />
                                                <button
                                                    type="button"
                                                    onClick={() => handleSaveEditComment(c.id)}
                                                    className="rounded-full bg-blue-700 px-2.5 py-1 text-white"
                                                >
                                                    Save
                                                </button>
                                            </div>
                                        ) : (
                                            <p className="mt-1 text-slate-700">{c.content}</p>
                                        )}

                                        <div className="mt-2 flex items-center gap-3 text-[11px] text-slate-500">
                                            <button
                                                type="button"
                                                onClick={() => setReplyTo(c.id)}
                                                className="inline-flex items-center gap-1 hover:text-blue-700"
                                            >
                                                <Reply className="h-3 w-3" /> Reply
                                            </button>
                                            {user?.id === c.user_id && (
                                                <button
                                                    type="button"
                                                    onClick={() => {
                                                        setEditingId(c.id);
                                                        setEditingText(c.content);
                                                    }}
                                                    className="inline-flex items-center gap-1 hover:text-blue-700"
                                                >
                                                    <Pencil className="h-3 w-3" /> Edit
                                                </button>
                                            )}
                                            {(user?.id === c.user_id || permissions.is_manager) && (
                                                <button
                                                    type="button"
                                                    onClick={() => handleDeleteComment(c.id)}
                                                    className="inline-flex items-center gap-1 hover:text-rose-600"
                                                >
                                                    <Trash2 className="h-3 w-3" /> Delete
                                                </button>
                                            )}
                                            <button
                                                type="button"
                                                onClick={() => handleReportComment(c.id)}
                                                className="inline-flex items-center gap-1 hover:text-amber-700"
                                            >
                                                <Flag className="h-3 w-3" /> {c.is_flagged ? 'Flagged' : 'Report'}
                                            </button>
                                        </div>
                                    </div>
                                ))}
                            </div>
                        </section>
                    </div>
                </div>
            </div>
        </div>
    );
}

