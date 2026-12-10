import { useEffect, useState } from 'react';
import api from '@/services/api';
import { useAuthStore } from '@/store/auth';
import { IndustryMatch, InnovationChallenge, Proposal, Team, UniversityMatch } from '@/types/civic';
import { toast } from 'sonner';
import { Trophy, Plus, Sparkles, Users, FileText, CheckCircle, XCircle } from 'lucide-react';

export default function ChallengesPage() {
    const { user } = useAuthStore();
    const isOfficer = user?.role === 'admin';
    const [challenges, setChallenges] = useState<InnovationChallenge[]>([]);
    const [selectedId, setSelectedId] = useState<number | null>(null);
    const [detail, setDetail] = useState<{
        challenge: InnovationChallenge;
        proposals: Proposal[];
        teams: Team[];
        university_recommendations: UniversityMatch[];
        industry_recommendations: IndustryMatch[];
    } | null>(null);
    const [showCreate, setShowCreate] = useState(false);
    const [form, setForm] = useState({
        title: '',
        description: '',
        domain: 'Public Works',
        district: 'Downtown',
        priority: 'high',
        required_expertise: 'Public Works, IoT',
        estimated_beneficiaries: 500,
    });

    const [teamName, setTeamName] = useState('');
    const [propForm, setPropForm] = useState({
        team_id: 0,
        title: '',
        problem_understanding: '',
        proposed_solution: '',
        technical_approach: '',
        implementation_plan: '',
    });

    const loadChallenges = () => {
        api.get('/api/v1/challenges')
            .then((r) => setChallenges(r.data))
            .catch(() => toast.error('Failed to load challenges'));
    };

    const loadDetail = (id: number) => {
        setSelectedId(id);
        api.get(`/api/v1/challenges/${id}`)
            .then((r) => setDetail(r.data))
            .catch(() => toast.error('Failed to load challenge details'));
    };

    useEffect(() => {
        loadChallenges();
    }, []);

    const handleCreateChallenge = async (e: React.FormEvent) => {
        e.preventDefault();
        try {
            const { data } = await api.post('/api/v1/challenges', {
                ...form,
                required_expertise: form.required_expertise.split(',').map((s) => s.trim()).filter(Boolean),
            });
            toast.success('Innovation Challenge created');
            setShowCreate(false);
            loadChallenges();
            loadDetail(data.id);
        } catch (err: unknown) {
            const detail = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
            toast.error(typeof detail === 'string' ? detail : 'Failed to create challenge');
        }
    };

    const handleMatch = async (type: 'universities' | 'industry') => {
        if (!selectedId) return;
        try {
            await api.post(`/api/v1/challenges/${selectedId}/match-${type}`);
            toast.success(`Explainable ${type} matching completed`);
            loadDetail(selectedId);
        } catch {
            toast.error('Matching failed');
        }
    };

    const handleCreateTeam = async (e: React.FormEvent) => {
        e.preventDefault();
        if (!selectedId || !teamName.trim()) return;
        try {
            await api.post('/api/v1/teams', { name: teamName, challenge_id: selectedId });
            toast.success('Team created');
            setTeamName('');
            loadDetail(selectedId);
        } catch {
            toast.error('Failed to create team');
        }
    };

    const handleSubmitProposal = async (e: React.FormEvent) => {
        e.preventDefault();
        if (!selectedId || !propForm.team_id) {
            toast.error('Select a team first');
            return;
        }
        try {
            await api.post('/api/v1/proposals', { ...propForm, challenge_id: selectedId });
            toast.success('Proposal submitted');
            setPropForm({
                team_id: 0,
                title: '',
                problem_understanding: '',
                proposed_solution: '',
                technical_approach: '',
                implementation_plan: '',
            });
            loadDetail(selectedId);
        } catch (err: unknown) {
            const detail = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
            toast.error(typeof detail === 'string' ? detail : 'Failed to submit proposal');
        }
    };

    const handleReviewProposal = async (proposalId: number, decision: 'approved' | 'rejected') => {
        try {
            await api.post(`/api/v1/proposals/${proposalId}/review`, {
                decision,
                feedback: `Proposal ${decision} by officer.`,
            });
            toast.success(`Proposal ${decision}`);
            if (selectedId) loadDetail(selectedId);
        } catch {
            toast.error('Failed to review proposal');
        }
    };

    return (
        <div className="p-8 space-y-6">
            <div className="flex flex-wrap items-center justify-between gap-4">
                <div>
                    <h1 className="text-2xl font-bold flex items-center gap-2">
                        <Trophy className="h-6 w-6 text-primary" /> Civic Innovation Challenges
                    </h1>
                    <p className="text-sm text-muted-foreground">
                        Connect verified civic problems with universities, student teams, and industry partners.
                    </p>
                </div>
                {isOfficer && (
                    <button
                        onClick={() => setShowCreate(!showCreate)}
                        className="flex items-center gap-1.5 bg-primary text-primary-foreground px-4 py-2 rounded-md text-sm font-medium"
                    >
                        <Plus className="h-4 w-4" /> New Challenge
                    </button>
                )}
            </div>

            {showCreate && (
                <form onSubmit={handleCreateChallenge} className="bg-card border rounded-xl p-6 space-y-4">
                    <h2 className="font-semibold">Create Innovation Challenge</h2>
                    <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                        <input
                            required
                            placeholder="Challenge title"
                            value={form.title}
                            onChange={(e) => setForm({ ...form, title: e.target.value })}
                            className="border rounded-md px-3 py-2 text-sm bg-background"
                        />
                        <input
                            required
                            placeholder="Domain (e.g. Public Works)"
                            value={form.domain}
                            onChange={(e) => setForm({ ...form, domain: e.target.value })}
                            className="border rounded-md px-3 py-2 text-sm bg-background"
                        />
                        <input
                            placeholder="District"
                            value={form.district}
                            onChange={(e) => setForm({ ...form, district: e.target.value })}
                            className="border rounded-md px-3 py-2 text-sm bg-background"
                        />
                    </div>
                    <input
                        placeholder="Required expertise (comma-separated)"
                        value={form.required_expertise}
                        onChange={(e) => setForm({ ...form, required_expertise: e.target.value })}
                        className="w-full border rounded-md px-3 py-2 text-sm bg-background"
                    />
                    <textarea
                        required
                        placeholder="Problem statement & challenge description (min 10 chars)"
                        value={form.description}
                        onChange={(e) => setForm({ ...form, description: e.target.value })}
                        className="w-full border rounded-md px-3 py-2 text-sm bg-background"
                        rows={3}
                    />
                    <div className="flex gap-2">
                        <button type="submit" className="bg-primary text-primary-foreground px-4 py-2 rounded-md text-sm font-medium">
                            Launch Challenge
                        </button>
                        <button type="button" onClick={() => setShowCreate(false)} className="border px-4 py-2 rounded-md text-sm">
                            Cancel
                        </button>
                    </div>
                </form>
            )}

            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                <div className="space-y-3">
                    {challenges.length === 0 ? (
                        <div className="bg-card border rounded-xl p-6 text-sm text-muted-foreground text-center">
                            No challenges yet.
                        </div>
                    ) : (
                        challenges.map((c) => (
                            <button
                                key={c.id}
                                onClick={() => loadDetail(c.id)}
                                className={`w-full text-left bg-card border rounded-xl p-4 transition-colors hover:border-primary ${
                                    selectedId === c.id ? 'border-primary ring-1 ring-primary' : ''
                                }`}
                            >
                                <div className="flex items-center justify-between text-xs text-muted-foreground mb-1">
                                    <span>{c.reference_number}</span>
                                    <span className="uppercase font-medium">{c.status}</span>
                                </div>
                                <p className="font-semibold text-sm">{c.title}</p>
                                <p className="text-xs text-muted-foreground mt-1">{c.domain} · {c.district}</p>
                            </button>
                        ))
                    )}
                </div>

                <div className="lg:col-span-2">
                    {!detail ? (
                        <div className="bg-card border rounded-xl p-10 text-center text-muted-foreground text-sm">
                            Select a challenge to view explainable university/industry matches, teams, and proposals.
                        </div>
                    ) : (
                        <div className="space-y-6">
                            <div className="bg-card border rounded-xl p-6 space-y-3">
                                <div className="flex items-start justify-between gap-4">
                                    <div>
                                        <span className="text-xs font-mono text-muted-foreground">{detail.challenge.reference_number}</span>
                                        <h2 className="text-xl font-bold">{detail.challenge.title}</h2>
                                    </div>
                                    <div className="flex gap-2">
                                        <button
                                            onClick={() => handleMatch('universities')}
                                            className="flex items-center gap-1 text-xs bg-blue-600 text-white px-3 py-1.5 rounded-md hover:bg-blue-700"
                                        >
                                            <Sparkles className="h-3.5 w-3.5" /> Match Universities
                                        </button>
                                        <button
                                            onClick={() => handleMatch('industry')}
                                            className="flex items-center gap-1 text-xs bg-purple-600 text-white px-3 py-1.5 rounded-md hover:bg-purple-700"
                                        >
                                            <Sparkles className="h-3.5 w-3.5" /> Match Industry
                                        </button>
                                    </div>
                                </div>
                                <p className="text-sm text-muted-foreground">{detail.challenge.description}</p>
                            </div>

                            {detail.university_recommendations.length > 0 && (
                                <div className="bg-card border rounded-xl p-6 space-y-3">
                                    <h3 className="font-semibold text-sm">Explainable University Recommendations</h3>
                                    <div className="space-y-3">
                                        {detail.university_recommendations.map((m) => (
                                            <div key={m.university_id} className="border rounded-lg p-3 space-y-1">
                                                <div className="flex items-center justify-between text-sm font-medium">
                                                    <span>Rank #{m.rank} · University #{m.university_id}</span>
                                                    <span className="text-primary font-bold">{m.total_score}/100</span>
                                                </div>
                                                <p className="text-xs text-muted-foreground">{m.why_recommended}</p>
                                            </div>
                                        ))}
                                    </div>
                                </div>
                            )}

                            <div className="bg-card border rounded-xl p-6 space-y-4">
                                <h3 className="font-semibold text-sm flex items-center gap-2">
                                    <Users className="h-4 w-4" /> Teams ({detail.teams.length})
                                </h3>
                                <form onSubmit={handleCreateTeam} className="flex gap-2">
                                    <input
                                        placeholder="New team name"
                                        value={teamName}
                                        onChange={(e) => setTeamName(e.target.value)}
                                        className="flex-1 border rounded-md px-3 py-1.5 text-sm bg-background"
                                    />
                                    <button type="submit" className="bg-primary text-primary-foreground px-3 py-1.5 rounded-md text-sm">
                                        Create Team
                                    </button>
                                </form>
                                {detail.teams.map((t) => (
                                    <div key={t.id} className="text-xs bg-muted/40 rounded px-3 py-2">
                                        <strong>{t.name}</strong> · {t.members.length} member(s)
                                    </div>
                                ))}
                            </div>

                            <div className="bg-card border rounded-xl p-6 space-y-4">
                                <h3 className="font-semibold text-sm flex items-center gap-2">
                                    <FileText className="h-4 w-4" /> Proposals ({detail.proposals.length})
                                </h3>
                                {detail.proposals.map((p) => (
                                    <div key={p.id} className="border rounded-lg p-4 space-y-2">
                                        <div className="flex items-center justify-between">
                                            <span className="font-medium text-sm">{p.title}</span>
                                            <span className="text-xs px-2 py-0.5 rounded-full bg-muted capitalize">{p.status}</span>
                                        </div>
                                        <p className="text-xs text-muted-foreground">{p.proposed_solution}</p>
                                        {isOfficer && p.status === 'submitted' && (
                                            <div className="flex gap-2 pt-1">
                                                <button
                                                    onClick={() => handleReviewProposal(p.id, 'approved')}
                                                    className="flex items-center gap-1 text-xs bg-emerald-600 text-white px-2.5 py-1 rounded"
                                                >
                                                    <CheckCircle className="h-3.5 w-3.5" /> Approve
                                                </button>
                                                <button
                                                    onClick={() => handleReviewProposal(p.id, 'rejected')}
                                                    className="flex items-center gap-1 text-xs bg-red-600 text-white px-2.5 py-1 rounded"
                                                >
                                                    <XCircle className="h-3.5 w-3.5" /> Reject
                                                </button>
                                            </div>
                                        )}
                                    </div>
                                ))}

                                {detail.teams.length > 0 && (
                                    <form onSubmit={handleSubmitProposal} className="space-y-3 pt-3 border-t">
                                        <p className="text-xs font-semibold uppercase text-muted-foreground">Submit New Proposal</p>
                                        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                                            <select
                                                value={propForm.team_id}
                                                onChange={(e) => setPropForm({ ...propForm, team_id: Number(e.target.value) })}
                                                className="border rounded-md px-3 py-1.5 text-sm bg-background"
                                            >
                                                <option value={0}>Select team…</option>
                                                {detail.teams.map((t) => (
                                                    <option key={t.id} value={t.id}>{t.name}</option>
                                                ))}
                                            </select>
                                            <input
                                                required
                                                placeholder="Proposal title"
                                                value={propForm.title}
                                                onChange={(e) => setPropForm({ ...propForm, title: e.target.value })}
                                                className="border rounded-md px-3 py-1.5 text-sm bg-background"
                                            />
                                        </div>
                                        <input
                                            required
                                            placeholder="Problem understanding (min 10 chars)"
                                            value={propForm.problem_understanding}
                                            onChange={(e) => setPropForm({ ...propForm, problem_understanding: e.target.value })}
                                            className="w-full border rounded-md px-3 py-1.5 text-sm bg-background"
                                        />
                                        <input
                                            required
                                            placeholder="Proposed solution (min 10 chars)"
                                            value={propForm.proposed_solution}
                                            onChange={(e) => setPropForm({ ...propForm, proposed_solution: e.target.value })}
                                            className="w-full border rounded-md px-3 py-1.5 text-sm bg-background"
                                        />
                                        <input
                                            required
                                            placeholder="Technical approach (min 10 chars)"
                                            value={propForm.technical_approach}
                                            onChange={(e) => setPropForm({ ...propForm, technical_approach: e.target.value })}
                                            className="w-full border rounded-md px-3 py-1.5 text-sm bg-background"
                                        />
                                        <input
                                            required
                                            placeholder="Implementation plan (min 10 chars)"
                                            value={propForm.implementation_plan}
                                            onChange={(e) => setPropForm({ ...propForm, implementation_plan: e.target.value })}
                                            className="w-full border rounded-md px-3 py-1.5 text-sm bg-background"
                                        />
                                        <button type="submit" className="bg-primary text-primary-foreground px-4 py-1.5 rounded-md text-sm font-medium">
                                            Submit Proposal
                                        </button>
                                    </form>
                                )}
                            </div>
                        </div>
                    )}
                </div>
            </div>
        </div>
    );
}

