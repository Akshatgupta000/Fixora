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

    return (
        <div className="p-8 space-y-6">
            <div>
                <h1 className="text-2xl font-bold flex items-center gap-2">
                    <FolderKanban className="h-6 w-6 text-primary" /> Civic Innovation Projects & IRL Tracking
                </h1>
                <p className="text-sm text-muted-foreground">
                    Track projects from IRL-1 (Problem Validated) through IRL-9 (Impact Verified) with pilots, deployments, and impact analytics.
                </p>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                <div className="space-y-3">
                    {projects.length === 0 ? (
                        <div className="bg-card border rounded-xl p-6 text-sm text-muted-foreground text-center">
                            No active projects yet. Approve a challenge proposal to start a project.
                        </div>
                    ) : (
                        projects.map((p) => (
                            <button
                                key={p.id}
                                onClick={() => loadDetail(p.id)}
                                className={`w-full text-left bg-card border rounded-xl p-4 transition-colors hover:border-primary ${
                                    selectedId === p.id ? 'border-primary ring-1 ring-primary' : ''
                                }`}
                            >
                                <div className="flex items-center justify-between text-xs mb-1">
                                    <span className="font-mono px-2 py-0.5 rounded bg-blue-100 text-blue-800">{p.current_irl}</span>
                                    <span className="uppercase text-muted-foreground">{p.status}</span>
                                </div>
                                <p className="font-semibold text-sm">{p.title}</p>
                                <p className="text-xs text-muted-foreground mt-1">{p.department ?? 'General'}</p>
                            </button>
                        ))
                    )}
                </div>

                <div className="lg:col-span-2">
                    {!detail ? (
                        <div className="bg-card border rounded-xl p-10 text-center text-muted-foreground text-sm">
                            Select a project to inspect its IRL readiness progression, pilots, deployments, and impact score.
                        </div>
                    ) : (
                        <div className="space-y-6">
                            <div className="bg-card border rounded-xl p-6 space-y-4">
                                <div className="flex items-center justify-between">
                                    <h2 className="text-xl font-bold">{detail.project.title}</h2>
                                    <span className="px-3 py-1 rounded-full bg-primary/10 text-primary text-xs font-bold">
                                        {detail.project.current_irl}
                                    </span>
                                </div>

                                <div className="grid grid-cols-5 sm:grid-cols-10 gap-1.5">
                                    {detail.irl_definitions.map((d) => {
                                        const curOrder = detail.irl_definitions.find((x) => x.level === detail.project.current_irl)?.order ?? 0;
                                        const active = d.order <= curOrder;
                                        return (
                                            <div
                                                key={d.level}
                                                title={d.name}
                                                className={`text-center py-1.5 rounded text-[11px] font-medium ${
                                                    active ? 'bg-primary text-primary-foreground' : 'bg-muted text-muted-foreground'
                                                }`}
                                            >
                                                {d.label}
                                            </div>
                                        );
                                    })}
                                </div>

                                {isOfficer && (
                                    <div className="flex gap-2 pt-2 border-t">
                                        <input
                                            placeholder="Evidence / reason for advancing to next IRL"
                                            value={irlReason}
                                            onChange={(e) => setIrlReason(e.target.value)}
                                            className="flex-1 border rounded-md px-3 py-1.5 text-sm bg-background"
                                        />
                                        <button
                                            onClick={handleAdvanceIRL}
                                            className="flex items-center gap-1 bg-primary text-primary-foreground px-3 py-1.5 rounded-md text-sm font-medium"
                                        >
                                            <ArrowUpRight className="h-4 w-4" /> Advance IRL
                                        </button>
                                    </div>
                                )}
                            </div>

                            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                                <div className="bg-card border rounded-xl p-5 space-y-2">
                                    <h3 className="font-semibold text-sm flex items-center gap-1.5">
                                        <Rocket className="h-4 w-4" /> Pilots ({detail.pilots.length})
                                    </h3>
                                    {detail.pilots.map((pl) => (
                                        <div key={pl.id} className="text-xs bg-muted/40 rounded p-2">
                                            {pl.target_community} — {pl.location} ({pl.status})
                                        </div>
                                    ))}
                                    {isOfficer && (
                                        <form onSubmit={handleAddPilot} className="flex gap-1.5 pt-2">
                                            <input
                                                placeholder="Community"
                                                value={pilotCommunity}
                                                onChange={(e) => setPilotCommunity(e.target.value)}
                                                className="flex-1 border rounded px-2 py-1 text-xs bg-background"
                                            />
                                            <input
                                                placeholder="Location"
                                                value={pilotLocation}
                                                onChange={(e) => setPilotLocation(e.target.value)}
                                                className="flex-1 border rounded px-2 py-1 text-xs bg-background"
                                            />
                                            <button type="submit" className="px-2.5 py-1 bg-secondary text-secondary-foreground rounded text-xs">
                                                Add
                                            </button>
                                        </form>
                                    )}
                                </div>
                                <div className="bg-card border rounded-xl p-5 space-y-2">
                                    <h3 className="font-semibold text-sm">Deployments ({detail.deployments.length})</h3>
                                    {detail.deployments.map((dp) => (
                                        <div key={dp.id} className="text-xs bg-muted/40 rounded p-2">
                                            {dp.location} · {dp.operational_status} · Est. {dp.estimated_beneficiaries} beneficiaries
                                        </div>
                                    ))}
                                    {isOfficer && (
                                        <form onSubmit={handleAddDeployment} className="flex gap-1.5 pt-2">
                                            <input
                                                placeholder="Deployment Location"
                                                value={deployLocation}
                                                onChange={(e) => setDeployLocation(e.target.value)}
                                                className="flex-1 border rounded px-2 py-1 text-xs bg-background"
                                            />
                                            <input
                                                type="number"
                                                value={deployBeneficiaries}
                                                onChange={(e) => setDeployBeneficiaries(Number(e.target.value))}
                                                className="w-20 border rounded px-2 py-1 text-xs bg-background"
                                            />
                                            <button type="submit" className="px-2.5 py-1 bg-secondary text-secondary-foreground rounded text-xs">
                                                Add
                                            </button>
                                        </form>
                                    )}
                                </div>
                            </div>

                            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                                <div className="bg-card border rounded-xl p-5 space-y-2">
                                    <h3 className="font-semibold text-sm">Milestones ({detail.milestones?.length ?? 0})</h3>
                                    {(detail.milestones || []).map((ms) => (
                                        <div key={ms.id} className="text-xs bg-muted/40 rounded p-2 flex justify-between">
                                            <span>{ms.title}</span>
                                            <span className="font-mono text-muted-foreground">{ms.target_irl} · {ms.status}</span>
                                        </div>
                                    ))}
                                    {isOfficer && (
                                        <form onSubmit={handleAddMilestone} className="flex gap-1.5 pt-2">
                                            <input
                                                placeholder="New milestone title"
                                                value={milestoneTitle}
                                                onChange={(e) => setMilestoneTitle(e.target.value)}
                                                className="flex-1 border rounded px-2 py-1 text-xs bg-background"
                                            />
                                            <button type="submit" className="px-2.5 py-1 bg-secondary text-secondary-foreground rounded text-xs">
                                                Add
                                            </button>
                                        </form>
                                    )}
                                </div>
                                <div className="bg-card border rounded-xl p-5 space-y-2">
                                    <h3 className="font-semibold text-sm">Partner Collaborations ({detail.collaborations?.length ?? 0})</h3>
                                    {(detail.collaborations || []).map((col) => (
                                        <div key={col.id} className="text-xs bg-muted/40 rounded p-2 space-y-0.5">
                                            <div className="flex justify-between font-medium">
                                                <span>{col.collaboration_type}</span>
                                                <span className="text-primary">{col.status}</span>
                                            </div>
                                            <p className="text-muted-foreground">{col.description}</p>
                                        </div>
                                    ))}
                                </div>
                            </div>

                            <div className="bg-card border rounded-xl p-6 space-y-4">
                                <h3 className="font-semibold text-sm flex items-center gap-2">
                                    <BarChart2 className="h-4 w-4" /> Impact Assessments ({detail.impact_assessments.length})
                                </h3>
                                {detail.impact_assessments.map((ia) => (
                                    <div key={ia.id} className="border rounded-lg p-3 flex items-center justify-between gap-2">
                                        <div>
                                            <span className="font-bold text-primary text-lg">{ia.total_impact_score}/100</span>
                                            <span className="ml-2 text-[11px] px-2 py-0.5 rounded bg-secondary text-secondary-foreground font-medium">
                                                {ia.measurement_stage || 'ESTIMATED'}
                                            </span>
                                            <span className="text-xs text-muted-foreground ml-2 capitalize">
                                                Status: {ia.status}
                                                {ia.reduction_percentage != null && ` · Problem reduced ${ia.reduction_percentage}%`}
                                            </span>
                                            {ia.methodology_notes && (
                                                <p className="text-xs text-muted-foreground mt-1">{ia.methodology_notes}</p>
                                            )}
                                        </div>
                                        {isOfficer && ia.status !== 'verified' && (
                                            <button
                                                onClick={() => handleVerifyImpact(ia.id)}
                                                className="flex items-center gap-1 text-xs bg-emerald-600 text-white px-3 py-1 rounded"
                                            >
                                                <CheckCircle className="h-3.5 w-3.5" /> Verify Impact
                                            </button>
                                        )}
                                    </div>
                                ))}

                                <form onSubmit={handleAddImpact} className="grid grid-cols-2 md:grid-cols-6 gap-3 pt-3 border-t">
                                    <div>
                                        <label className="text-xs text-muted-foreground">Stage</label>
                                        <select
                                            value={impactForm.measurement_stage}
                                            onChange={(e) => setImpactForm({ ...impactForm, measurement_stage: e.target.value })}
                                            className="w-full border rounded px-2 py-1 text-sm bg-background"
                                        >
                                            <option value="PLANNED">PLANNED</option>
                                            <option value="ESTIMATED">ESTIMATED</option>
                                            <option value="MEASURED">MEASURED</option>
                                        </select>
                                    </div>
                                    <div>
                                        <label className="text-xs text-muted-foreground">Beneficiaries</label>
                                        <input
                                            type="number"
                                            value={impactForm.raw_beneficiaries_count}
                                            onChange={(e) => setImpactForm({ ...impactForm, raw_beneficiaries_count: Number(e.target.value) })}
                                            className="w-full border rounded px-2 py-1 text-sm bg-background"
                                        />
                                    </div>
                                    <div>
                                        <label className="text-xs text-muted-foreground">Baseline</label>
                                        <input
                                            type="number"
                                            value={impactForm.baseline_value}
                                            onChange={(e) => setImpactForm({ ...impactForm, baseline_value: Number(e.target.value) })}
                                            className="w-full border rounded px-2 py-1 text-sm bg-background"
                                        />
                                    </div>
                                    <div>
                                        <label className="text-xs text-muted-foreground">Post-Deployment</label>
                                        <input
                                            type="number"
                                            value={impactForm.post_deployment_value}
                                            onChange={(e) => setImpactForm({ ...impactForm, post_deployment_value: Number(e.target.value) })}
                                            className="w-full border rounded px-2 py-1 text-sm bg-background"
                                        />
                                    </div>
                                    <div>
                                        <label className="text-xs text-muted-foreground">Methodology</label>
                                        <input
                                            placeholder="Field survey / sensor logs"
                                            value={impactForm.methodology_notes}
                                            onChange={(e) => setImpactForm({ ...impactForm, methodology_notes: e.target.value })}
                                            className="w-full border rounded px-2 py-1 text-sm bg-background"
                                        />
                                    </div>
                                    <div className="flex items-end">
                                        <button type="submit" className="w-full bg-primary text-primary-foreground py-1.5 rounded text-sm font-medium">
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
    );
}

