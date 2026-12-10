import { useEffect, useState } from 'react';
import api from '@/services/api';
import { useAuthStore } from '@/store/auth';
import { IRLDefinition, Project } from '@/types/civic';
import { toast } from 'sonner';
import { FolderKanban, ArrowUpRight, Rocket, BarChart2, CheckCircle } from 'lucide-react';

export default function ProjectsPage() {
    const { user } = useAuthStore();
    const isOfficer = user?.role === 'admin';
    const [projects, setProjects] = useState<Project[]>([]);
    const [selectedId, setSelectedId] = useState<number | null>(null);
    const [detail, setDetail] = useState<{
        project: Project;
        irl_definitions: IRLDefinition[];
        milestones: Array<{ id: number; title: string; target_irl: string; status: string }>;
        collaborations: Array<{ id: number; industry_org_id: number; collaboration_type: string; description: string; status: string }>;
        pilots: Array<{ id: number; target_community: string; location: string; status: string }>;
        deployments: Array<{ id: number; location: string; operational_status: string; estimated_beneficiaries: number }>;
        impact_assessments: Array<{
            id: number;
            total_impact_score: number;
            status: string;
            measurement_stage?: string;
            methodology_notes?: string | null;
            reduction_percentage: number | null;
        }>;
    } | null>(null);

    const [irlReason, setIrlReason] = useState('');
    const [milestoneTitle, setMilestoneTitle] = useState('');
    const [pilotCommunity, setPilotCommunity] = useState('');
    const [pilotLocation, setPilotLocation] = useState('');
    const [deployLocation, setDeployLocation] = useState('');
    const [deployBeneficiaries, setDeployBeneficiaries] = useState(250);
    const [impactForm, setImpactForm] = useState({
        target_population: 500,
        raw_beneficiaries_count: 350,
        baseline_value: 100,
        post_deployment_value: 30,
        citizen_satisfaction_avg: 4.3,
        has_sustainability_plan: true,
        is_deployment_active: true,
        measurement_stage: 'MEASURED',
        methodology_notes: '',
    });

    const loadProjects = () => {
        api.get('/api/v1/projects')
            .then((r) => setProjects(r.data))
            .catch(() => toast.error('Failed to load projects'));
    };

    const loadDetail = (id: number) => {
        setSelectedId(id);
        api.get(`/api/v1/projects/${id}`)
            .then((r) => setDetail(r.data))
            .catch(() => toast.error('Failed to load project detail'));
    };

    useEffect(() => {
        loadProjects();
    }, []);

    const handleAdvanceIRL = async () => {
        if (!detail || !irlReason.trim()) {
            toast.error('Please enter a reason for IRL advancement.');
            return;
        }
        const currentOrder = detail.irl_definitions.find((d) => d.level === detail.project.current_irl)?.order ?? 1;
        const nextDef = detail.irl_definitions.find((d) => d.order === currentOrder + 1);
        if (!nextDef) {
            toast.info('Project is already at IRL-9.');
            return;
        }
        try {
            await api.post(`/api/v1/projects/${detail.project.id}/irl/advance`, {
                target_irl: nextDef.level,
                reason: irlReason,
            });
            toast.success(`Advanced to ${nextDef.label}: ${nextDef.name}`);
            setIrlReason('');
            loadDetail(detail.project.id);
            loadProjects();
        } catch (err: unknown) {
            const detail = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
            toast.error(typeof detail === 'string' ? detail : 'IRL advancement blocked');
        }
    };

    const handleAddMilestone = async (e: React.FormEvent) => {
        e.preventDefault();
        if (!detail || !milestoneTitle.trim()) return;
        try {
            await api.post(`/api/v1/projects/${detail.project.id}/milestones`, {
                title: milestoneTitle.trim(),
                target_irl: detail.project.current_irl,
            });
            toast.success('Milestone added');
            setMilestoneTitle('');
            loadDetail(detail.project.id);
        } catch {
            toast.error('Failed to add milestone');
        }
    };

    const handleAddPilot = async (e: React.FormEvent) => {
        e.preventDefault();
        if (!detail || !pilotCommunity.trim() || !pilotLocation.trim()) return;
        try {
            await api.post(`/api/v1/projects/${detail.project.id}/pilots`, {
                target_community: pilotCommunity.trim(),
                location: pilotLocation.trim(),
                objectives: `Community pilot for ${detail.project.title}`,
            });
            toast.success('Pilot registered');
            setPilotCommunity('');
            setPilotLocation('');
            loadDetail(detail.project.id);
        } catch {
            toast.error('Failed to register pilot');
        }
    };

    const handleAddDeployment = async (e: React.FormEvent) => {
        e.preventDefault();
        if (!detail || !deployLocation.trim()) return;
        try {
            await api.post(`/api/v1/projects/${detail.project.id}/deployments`, {
                location: deployLocation.trim(),
                operational_status: 'active',
                estimated_beneficiaries: deployBeneficiaries,
            });
            toast.success('Deployment registered');
            setDeployLocation('');
            loadDetail(detail.project.id);
        } catch {
            toast.error('Failed to register deployment');
        }
    };

    const handleAddImpact = async (e: React.FormEvent) => {
        e.preventDefault();
        if (!detail) return;
        try {
            await api.post(`/api/v1/projects/${detail.project.id}/impact`, impactForm);
            toast.success('Impact assessment calculated');
            loadDetail(detail.project.id);
        } catch {
            toast.error('Failed to submit impact assessment');
        }
    };

    const handleVerifyImpact = async (impactId: number) => {
        try {
            await api.post(`/api/v1/projects/impact/${impactId}/verify`, {
                status: 'verified',
                verification_notes: 'Verified by government officer.',
            });
            toast.success('Impact assessment verified');
            if (detail) loadDetail(detail.project.id);
        } catch {
            toast.error('Failed to verify impact');
        }
    };

    const cardSurface =
        'rounded-3xl border border-white/80 bg-white/90 shadow-[0_12px_36px_-12px_rgba(30,64,175,0.18)] backdrop-blur-sm';

    return (
        <div
            className="relative min-h-full overflow-x-hidden px-4 py-6 sm:px-6 lg:px-8 lg:py-8"
            style={{
                background:
                    'radial-gradient(60rem 30rem at 85% -5%, rgba(255,255,255,.92), transparent 60%), radial-gradient(45rem 25rem at 0% 20%, rgba(224,242,254,.92), transparent 65%), linear-gradient(180deg, #DBEAFE 0%, #E0F2FE 45%, #F0F9FF 78%, #EFF6FF 100%)',
            }}
        >
            <div className="relative mx-auto max-w-[1520px] space-y-6">
                <header className="border-b border-blue-200/60 pb-5">
                    <span className="mb-2.5 inline-flex items-center gap-1.5 rounded-full bg-white/85 px-3 py-1 text-xs font-medium text-blue-900 ring-1 ring-blue-100/80">
                        <FolderKanban className="h-3.5 w-3.5 text-blue-700" />
                        Innovation Readiness
                    </span>
                    <h1 className="font-serif text-3xl font-normal tracking-tight text-blue-950 sm:text-4xl">
                        Civic Innovation Projects &amp; IRL Tracking
                    </h1>
                    <p className="mt-1 max-w-2xl text-sm text-slate-600">
                        Track projects from IRL-1 (Problem Validated) through IRL-9 (Impact Verified) with pilots, deployments, and impact analytics.
                    </p>
                </header>

                <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
                    <div className="space-y-3">
                        {projects.length === 0 ? (
                            <div className={`${cardSurface} p-6 text-center text-sm text-slate-600`}>
                                No active projects yet. Approve a challenge proposal to start a project.
                            </div>
                        ) : (
                            projects.map((p) => (
                                <button
                                    key={p.id}
                                    onClick={() => loadDetail(p.id)}
                                    className={`w-full text-left ${cardSurface} p-5 transition-all hover:-translate-y-0.5 hover:border-blue-300 ${
                                        selectedId === p.id ? 'border-blue-500 ring-2 ring-blue-500/20' : ''
                                    }`}
                                >
                                    <div className="mb-2 flex items-center justify-between text-xs">
                                        <span className="rounded-full bg-blue-50 px-2.5 py-0.5 font-mono font-medium text-blue-800 ring-1 ring-blue-100">
                                            {p.current_irl}
                                        </span>
                                        <span className="font-medium uppercase tracking-wide text-slate-500">{p.status}</span>
                                    </div>
                                    <p className="font-serif text-xl leading-snug text-blue-950">{p.title}</p>
                                    <p className="mt-1 text-xs text-slate-500">{p.department ?? 'General'}</p>
                                </button>
                            ))
                        )}
                    </div>

                    <div className="lg:col-span-2">
                        {!detail ? (
                            <div className={`${cardSurface} p-10 text-center text-sm text-slate-600`}>
                                Select a project to inspect its IRL readiness progression, pilots, deployments, and impact score.
                            </div>
                        ) : (
                            <div className="space-y-6">
                                <div className={`${cardSurface} space-y-4 p-6`}>
                                    <div className="flex flex-wrap items-center justify-between gap-2">
                                        <h2 className="font-serif text-2xl font-normal text-blue-950">{detail.project.title}</h2>
                                        <span className="rounded-full bg-blue-700 px-3.5 py-1 text-xs font-semibold text-white">
                                            {detail.project.current_irl}
                                        </span>
                                    </div>

                                    <div className="grid grid-cols-5 gap-1.5 sm:grid-cols-10">
                                        {detail.irl_definitions.map((d) => {
                                            const curOrder = detail.irl_definitions.find((x) => x.level === detail.project.current_irl)?.order ?? 0;
                                            const active = d.order <= curOrder;
                                            return (
                                                <div
                                                    key={d.level}
                                                    title={d.name}
                                                    className={`rounded-xl py-1.5 text-center text-[11px] font-medium transition-colors ${
                                                        active ? 'bg-blue-700 text-white' : 'bg-blue-50/80 text-slate-500'
                                                    }`}
                                                >
                                                    {d.label}
                                                </div>
                                            );
                                        })}
                                    </div>

                                    {isOfficer && (
                                        <div className="flex flex-wrap gap-2 border-t border-blue-100/70 pt-3">
                                            <input
                                                placeholder="Evidence / reason for advancing to next IRL"
                                                value={irlReason}
                                                onChange={(e) => setIrlReason(e.target.value)}
                                                className="min-w-[200px] flex-1 rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-sm text-slate-900 focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500/20"
                                            />
                                            <button
                                                onClick={handleAdvanceIRL}
                                                className="inline-flex items-center gap-1.5 rounded-full bg-yellow-400 px-4 py-2 text-sm font-semibold text-slate-900 shadow-xs transition-colors hover:bg-yellow-300"
                                            >
                                                <ArrowUpRight className="h-4 w-4" /> Advance IRL
                                            </button>
                                        </div>
                                    )}
                                </div>

                                <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                                    <div className={`${cardSurface} space-y-2.5 p-5`}>
                                        <h3 className="flex items-center gap-2 font-serif text-lg text-blue-950">
                                            <Rocket className="h-4 w-4 text-blue-600" /> Pilots ({detail.pilots.length})
                                        </h3>
                                        {detail.pilots.map((pl) => (
                                            <div key={pl.id} className="rounded-2xl bg-blue-50/70 p-2.5 text-xs text-slate-700">
                                                {pl.target_community} — {pl.location} ({pl.status})
                                            </div>
                                        ))}
                                        {isOfficer && (
                                            <form onSubmit={handleAddPilot} className="flex gap-1.5 pt-2">
                                                <input
                                                    placeholder="Community"
                                                    value={pilotCommunity}
                                                    onChange={(e) => setPilotCommunity(e.target.value)}
                                                    className="flex-1 rounded-xl border border-slate-200 bg-white px-2.5 py-1.5 text-xs focus:border-blue-500 focus:outline-none"
                                                />
                                                <input
                                                    placeholder="Location"
                                                    value={pilotLocation}
                                                    onChange={(e) => setPilotLocation(e.target.value)}
                                                    className="flex-1 rounded-xl border border-slate-200 bg-white px-2.5 py-1.5 text-xs focus:border-blue-500 focus:outline-none"
                                                />
                                                <button type="submit" className="rounded-full bg-blue-700 px-3 py-1.5 text-xs font-medium text-white hover:bg-blue-800">
                                                    Add
                                                </button>
                                            </form>
                                        )}
                                    </div>

                                    <div className={`${cardSurface} space-y-2.5 p-5`}>
                                        <h3 className="font-serif text-lg text-blue-950">Deployments ({detail.deployments.length})</h3>
                                        {detail.deployments.map((dp) => (
                                            <div key={dp.id} className="rounded-2xl bg-blue-50/70 p-2.5 text-xs text-slate-700">
                                                {dp.location} · {dp.operational_status} · Est. {dp.estimated_beneficiaries} beneficiaries
                                            </div>
                                        ))}
                                        {isOfficer && (
                                            <form onSubmit={handleAddDeployment} className="flex gap-1.5 pt-2">
                                                <input
                                                    placeholder="Deployment Location"
                                                    value={deployLocation}
                                                    onChange={(e) => setDeployLocation(e.target.value)}
                                                    className="flex-1 rounded-xl border border-slate-200 bg-white px-2.5 py-1.5 text-xs focus:border-blue-500 focus:outline-none"
                                                />
                                                <input
                                                    type="number"
                                                    value={deployBeneficiaries}
                                                    onChange={(e) => setDeployBeneficiaries(Number(e.target.value))}
                                                    className="w-20 rounded-xl border border-slate-200 bg-white px-2.5 py-1.5 text-xs focus:border-blue-500 focus:outline-none"
                                                />
                                                <button type="submit" className="rounded-full bg-blue-700 px-3 py-1.5 text-xs font-medium text-white hover:bg-blue-800">
                                                    Add
                                                </button>
                                            </form>
                                        )}
                                    </div>
                                </div>

                                <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                                    <div className={`${cardSurface} space-y-2.5 p-5`}>
                                        <h3 className="font-serif text-lg text-blue-950">Milestones ({detail.milestones?.length ?? 0})</h3>
                                        {(detail.milestones || []).map((ms) => (
                                            <div key={ms.id} className="flex justify-between rounded-2xl bg-blue-50/70 p-2.5 text-xs text-slate-700">
                                                <span>{ms.title}</span>
                                                <span className="font-mono text-slate-500">{ms.target_irl} · {ms.status}</span>
                                            </div>
                                        ))}
                                        {isOfficer && (
                                            <form onSubmit={handleAddMilestone} className="flex gap-1.5 pt-2">
                                                <input
                                                    placeholder="New milestone title"
                                                    value={milestoneTitle}
                                                    onChange={(e) => setMilestoneTitle(e.target.value)}
                                                    className="flex-1 rounded-xl border border-slate-200 bg-white px-2.5 py-1.5 text-xs focus:border-blue-500 focus:outline-none"
                                                />
                                                <button type="submit" className="rounded-full bg-blue-700 px-3 py-1.5 text-xs font-medium text-white hover:bg-blue-800">
                                                    Add
                                                </button>
                                            </form>
                                        )}
                                    </div>

                                    <div className={`${cardSurface} space-y-2.5 p-5`}>
                                        <h3 className="font-serif text-lg text-blue-950">Partner Collaborations ({detail.collaborations?.length ?? 0})</h3>
                                        {(detail.collaborations || []).map((col) => (
                                            <div key={col.id} className="space-y-0.5 rounded-2xl bg-blue-50/70 p-2.5 text-xs">
                                                <div className="flex justify-between font-medium text-slate-800">
                                                    <span>{col.collaboration_type}</span>
                                                    <span className="text-blue-700">{col.status}</span>
                                                </div>
                                                <p className="text-slate-600">{col.description}</p>
                                            </div>
                                        ))}
                                    </div>
                                </div>

                                <div className={`${cardSurface} space-y-4 p-6`}>
                                    <h3 className="flex items-center gap-2 font-serif text-xl text-blue-950">
                                        <BarChart2 className="h-4 w-4 text-blue-600" /> Impact Assessments ({detail.impact_assessments.length})
                                    </h3>
                                    {detail.impact_assessments.map((ia) => (
                                        <div key={ia.id} className="flex flex-wrap items-center justify-between gap-2 rounded-2xl border border-blue-100 bg-blue-50/40 p-3.5">
                                            <div>
                                                <span className="font-serif text-2xl text-blue-950">{ia.total_impact_score}/100</span>
                                                <span className="ml-2 rounded-full bg-white px-2.5 py-0.5 text-[11px] font-medium text-blue-800 ring-1 ring-blue-100">
                                                    {ia.measurement_stage || 'ESTIMATED'}
                                                </span>
                                                <span className="ml-2 text-xs capitalize text-slate-600">
                                                    Status: {ia.status}
                                                    {ia.reduction_percentage != null && ` · Problem reduced ${ia.reduction_percentage}%`}
                                                </span>
                                                {ia.methodology_notes && (
                                                    <p className="mt-1 text-xs text-slate-500">{ia.methodology_notes}</p>
                                                )}
                                            </div>
                                            {isOfficer && ia.status !== 'verified' && (
                                                <button
                                                    onClick={() => handleVerifyImpact(ia.id)}
                                                    className="inline-flex items-center gap-1 rounded-full bg-emerald-600 px-3.5 py-1.5 text-xs font-medium text-white transition-colors hover:bg-emerald-700"
                                                >
                                                    <CheckCircle className="h-3.5 w-3.5" /> Verify Impact
                                                </button>
                                            )}
                                        </div>
                                    ))}

                                    <form onSubmit={handleAddImpact} className="grid grid-cols-2 gap-3 border-t border-blue-100/70 pt-4 md:grid-cols-6">
                                        <div>
                                            <label className="text-xs font-medium text-slate-600">Stage</label>
                                            <select
                                                value={impactForm.measurement_stage}
                                                onChange={(e) => setImpactForm({ ...impactForm, measurement_stage: e.target.value })}
                                                className="mt-1 w-full rounded-xl border border-slate-200 bg-white px-2.5 py-1.5 text-sm"
                                            >
                                                <option value="PLANNED">PLANNED</option>
                                                <option value="ESTIMATED">ESTIMATED</option>
                                                <option value="MEASURED">MEASURED</option>
                                            </select>
                                        </div>
                                        <div>
                                            <label className="text-xs font-medium text-slate-600">Beneficiaries</label>
                                            <input
                                                type="number"
                                                value={impactForm.raw_beneficiaries_count}
                                                onChange={(e) => setImpactForm({ ...impactForm, raw_beneficiaries_count: Number(e.target.value) })}
                                                className="mt-1 w-full rounded-xl border border-slate-200 bg-white px-2.5 py-1.5 text-sm"
                                            />
                                        </div>
                                        <div>
                                            <label className="text-xs font-medium text-slate-600">Baseline</label>
                                            <input
                                                type="number"
                                                value={impactForm.baseline_value}
                                                onChange={(e) => setImpactForm({ ...impactForm, baseline_value: Number(e.target.value) })}
                                                className="mt-1 w-full rounded-xl border border-slate-200 bg-white px-2.5 py-1.5 text-sm"
                                            />
                                        </div>
                                        <div>
                                            <label className="text-xs font-medium text-slate-600">Post-Deployment</label>
                                            <input
                                                type="number"
                                                value={impactForm.post_deployment_value}
                                                onChange={(e) => setImpactForm({ ...impactForm, post_deployment_value: Number(e.target.value) })}
                                                className="mt-1 w-full rounded-xl border border-slate-200 bg-white px-2.5 py-1.5 text-sm"
                                            />
                                        </div>
                                        <div>
                                            <label className="text-xs font-medium text-slate-600">Methodology</label>
                                            <input
                                                placeholder="Field survey / sensor logs"
                                                value={impactForm.methodology_notes}
                                                onChange={(e) => setImpactForm({ ...impactForm, methodology_notes: e.target.value })}
                                                className="mt-1 w-full rounded-xl border border-slate-200 bg-white px-2.5 py-1.5 text-sm"
                                            />
                                        </div>
                                        <div className="flex items-end">
                                            <button type="submit" className="w-full rounded-full bg-yellow-400 py-2 text-sm font-semibold text-slate-900 shadow-xs transition-colors hover:bg-yellow-300">
                                                Calculate Impact
                                            </button>
                                        </div>
                                    </form>
                                </div>
                            </div>
                        )}
                    </div>
                </div>
            </div>
        </div>
    );
}

