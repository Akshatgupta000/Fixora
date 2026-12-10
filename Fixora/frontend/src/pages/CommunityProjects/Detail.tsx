import { useCallback, useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { toast } from 'sonner';
import { ArrowLeft, Check, HandHelping, MapPin, Package, Users, X } from 'lucide-react';
import api from '@/services/api';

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
    }>;
}

const cardSurface =
    'rounded-3xl border border-white/80 bg-white/90 shadow-[0_12px_32px_-12px_rgba(30,64,175,0.16)] backdrop-blur-sm';

export default function CommunityProjectDetailPage() {
    const { id } = useParams<{ id: string }>();
    const [ws, setWs] = useState<WorkspaceData | null>(null);
    const [loading, setLoading] = useState(true);

    const [volMsg, setVolMsg] = useState('');
    const [taskTitle, setTaskTitle] = useState('');
    const [updTitle, setUpdTitle] = useState('');
    const [updBody, setUpdBody] = useState('');
    const [resForm, setResForm] = useState({ name: '', resource_type: 'materials', quantity_needed: 10, unit: 'units' });
    const [pledgeQty, setPledgeQty] = useState<Record<number, number>>({});

    const loadWorkspace = useCallback(async () => {
        if (!id) return;
        setLoading(true);
        try {
            const { data } = await api.get<WorkspaceData>(`/api/v1/projects/${id}/workspace`);
            setWs(data);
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
                                                {r.quantity_fulfilled} / {r.quantity_needed} {r.unit || 'units'} confirmed (
                                                {r.remaining} remaining)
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
                    </div>
                </div>
            </div>
        </div>
    );
}

