import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import api from '@/services/api';
import {
    AISHEOutreachItem,
    CollaborationItem,
    InnovationChallenge,
    ProblemCluster,
    SmartMatchRecommendation,
} from '@/types/civic';
import { toast } from 'sonner';
import {
    Sparkles,
    CheckCircle,
    XCircle,
    Bookmark,
    Handshake,
    Building2,
    GraduationCap,
    ChevronDown,
    ChevronUp,
    PlusCircle,
    ArrowRight,
} from 'lucide-react';

const CATEGORY_BADGES: Record<string, string> = {
    STRONG_MATCH: 'bg-emerald-500/15 text-emerald-700 border-emerald-500/30',
    MODERATE_MATCH: 'bg-blue-500/15 text-blue-700 border-blue-500/30',
    SUPPORTING_MATCH: 'bg-amber-500/15 text-amber-700 border-amber-500/30',
    LOW_MATCH: 'bg-muted text-muted-foreground border-border',
};

const COLLAB_STATUS_COLORS: Record<string, string> = {
    DRAFT: 'bg-muted text-muted-foreground',
    PENDING_APPROVAL: 'bg-amber-500/15 text-amber-700',
    APPROVED: 'bg-blue-500/15 text-blue-700',
    ACCEPTED_BY_PARTNER: 'bg-indigo-500/15 text-indigo-700',
    IN_PROGRESS: 'bg-purple-500/15 text-purple-700',
    PILOT: 'bg-cyan-500/15 text-cyan-700',
    COMPLETED: 'bg-emerald-500/15 text-emerald-700',
    REJECTED: 'bg-destructive/15 text-destructive',
    ON_HOLD: 'bg-orange-500/15 text-orange-700',
    CANCELLED: 'bg-muted text-muted-foreground',
};

export default function MatchingPage() {
    const [tab, setTab] = useState<'matching' | 'collaborations'>('matching');
    const [challenges, setChallenges] = useState<InnovationChallenge[]>([]);
    const [clusters, setClusters] = useState<ProblemCluster[]>([]);
    const [selectedChallengeId, setSelectedChallengeId] = useState<number | null>(null);
    const [selectedChallenge, setSelectedChallenge] = useState<InnovationChallenge | null>(null);

    const [matches, setMatches] = useState<SmartMatchRecommendation[]>([]);
    const [aisheOutreach, setAisheOutreach] = useState<AISHEOutreachItem[]>([]);
    const [eligibilityDiagnostics, setEligibilityDiagnostics] = useState<{
        total_registered_partners: number;
        verified_eligible_partners: number;
        pending_or_draft_partners: number;
        excluded_rejected_or_suspended: number;
        summary: string;
    } | null>(null);
    const [collaborations, setCollaborations] = useState<CollaborationItem[]>([]);
    const [expandedMatchId, setExpandedMatchId] = useState<number | null>(null);
    const [running, setRunning] = useState(false);

    // Filters
    const [orgTypes, setOrgTypes] = useState<string[]>([]);
    const [verifiedOnly, setVerifiedOnly] = useState(false);
    const [aisheOnly, setAisheOnly] = useState(false);
    const [minScore, setMinScore] = useState(0);

    // Challenge from cluster
    const [clusterToConvert, setClusterToConvert] = useState<number>(0);

    // Collaboration modal state
    const [collabTarget, setCollabTarget] = useState<SmartMatchRecommendation | null>(null);
    const [collabType, setCollabType] = useState('RESEARCH');
    const [collabDesc, setCollabDesc] = useState('');
    const [collabCommitment, setCollabCommitment] = useState('');
    const [collabAutoApprove, setCollabAutoApprove] = useState(true);

    const loadChallenges = async () => {
        try {
            const { data } = await api.get('/api/v1/challenges');
            setChallenges(data);
            if (data.length > 0 && !selectedChallengeId) {
                setSelectedChallengeId(data[0].id);
            }
        } catch {
            toast.error('Failed to load innovation challenges');
        }
    };

    const loadClusters = async () => {
        try {
            const { data } = await api.get('/api/v1/clusters');
            setClusters(data);
        } catch {
            // Optional if no clusters exist yet
        }
    };

    const loadCollaborations = async () => {
        try {
            const { data } = await api.get('/api/v1/matching/collaborations');
            setCollaborations(data);
        } catch {
            toast.error('Failed to load collaborations');
        }
    };

    const loadMatchesForChallenge = async (challengeId: number) => {
        try {
            const { data } = await api.get(`/api/v1/matching/challenges/${challengeId}`);
            setSelectedChallenge(data.challenge);
            setMatches(data.matches || []);
            setAisheOutreach(data.aishe_outreach || []);
            setEligibilityDiagnostics(data.eligibility_diagnostics || null);
            setEligibilityDiagnostics(data.eligibility_diagnostics || null);
        } catch {
            toast.error('Failed to load match results');
        }
    };

    useEffect(() => {
        loadChallenges();
        loadClusters();
        loadCollaborations();
    }, []); // eslint-disable-line react-hooks/exhaustive-deps

    useEffect(() => {
        if (selectedChallengeId) {
            loadMatchesForChallenge(selectedChallengeId);
        }
    }, [selectedChallengeId]);

    const handleRunMatching = async () => {
        if (!selectedChallengeId) return;
        setRunning(true);
        try {
            const { data } = await api.post(`/api/v1/matching/challenges/${selectedChallengeId}/run`, {
                org_types: orgTypes.length > 0 ? orgTypes : null,
                verified_only: verifiedOnly,
                aishe_linked_only: aisheOnly,
                min_score: minScore,
            });
            setMatches(data.matches || []);
            setAisheOutreach(data.aishe_outreach || []);
            setEligibilityDiagnostics(data.eligibility_diagnostics || null);
            toast.success(`Smart Matching completed: ${data.total_matches} partners ranked (${data.strong_matches} strong matches)`);
        } catch (err: unknown) {
            const detail = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
            toast.error(typeof detail === 'string' ? detail : 'Smart matching failed');
        } finally {
            setRunning(false);
        }
    };

    const handleConvertCluster = async () => {
        if (!clusterToConvert) return;
        try {
            const { data } = await api.post('/api/v1/matching/challenges/from-source', {
                cluster_id: clusterToConvert,
            });
            toast.success(`Created challenge ${data.reference_number} with extracted capabilities`);
            setClusterToConvert(0);
            await loadChallenges();
            setSelectedChallengeId(data.id);
        } catch (err: unknown) {
            const detail = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
            toast.error(typeof detail === 'string' ? detail : 'Failed to create challenge from cluster');
        }
    };

    const handleReviewMatch = async (matchId: number, adminStatus: 'approved' | 'shortlisted' | 'rejected') => {
        try {
            await api.patch(`/api/v1/matching/recommendations/${matchId}/review`, {
                admin_status: adminStatus,
                review_notes: `Marked ${adminStatus} by admin in Smart Matching Dashboard`,
            });
            toast.success(`Match marked ${adminStatus}`);
            if (selectedChallengeId) loadMatchesForChallenge(selectedChallengeId);
        } catch {
            toast.error('Failed to update match status');
        }
    };

    const handleInitiateCollab = async (e: React.FormEvent) => {
        e.preventDefault();
        if (!collabTarget) return;
        try {
            await api.post(`/api/v1/matching/recommendations/${collabTarget.id}/collaborate`, {
                collaboration_type: collabType,
                description: collabDesc,
                resource_commitment: collabCommitment || null,
                auto_approve: collabAutoApprove,
            });
            toast.success(`Collaboration request created for ${collabTarget.organization_name}`);
            setCollabTarget(null);
            setCollabDesc('');
            setCollabCommitment('');
            loadCollaborations();
            setTab('collaborations');
        } catch (err: unknown) {
            const detail = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
            toast.error(typeof detail === 'string' ? detail : 'Failed to initiate collaboration');
        }
    };

    const handleTransitionCollab = async (collabId: number, nextStatus: string, createProject = false) => {
        try {
            await api.patch(`/api/v1/matching/collaborations/${collabId}/status`, {
                status: nextStatus,
                create_project: createProject,
                status_notes: `Transitioned to ${nextStatus}`,
            });
            toast.success(`Collaboration updated to ${nextStatus}${createProject ? ' & Project workspace created' : ''}`);
            loadCollaborations();
        } catch (err: unknown) {
            const detail = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
            toast.error(typeof detail === 'string' ? detail : 'Failed to update collaboration status');
        }
    };

    const toggleOrgType = (t: string) => {
        setOrgTypes((prev) => (prev.includes(t) ? prev.filter((x) => x !== t) : [...prev, t]));
    };

    return (
        <div className="p-6 max-w-7xl mx-auto space-y-6">
            <div className="flex flex-wrap items-center justify-between gap-4">
                <div>
                    <h1 className="text-2xl font-bold flex items-center gap-2">
                        <Sparkles className="h-6 w-6 text-primary" /> University &amp; Industry Smart Matching
                    </h1>
                    <p className="text-sm text-muted-foreground">
                        Explainable 8-dimension capability matching, AISHE outreach discovery, and collaboration lifecycle management.
                    </p>
                </div>
                <div className="flex items-center gap-2 bg-muted p-1 rounded-lg">
                    <button
                        onClick={() => setTab('matching')}
                        className={`px-3 py-1.5 rounded-md text-xs font-medium ${tab === 'matching' ? 'bg-background shadow-sm' : 'text-muted-foreground'}`}
                    >
                        Smart Matching ({matches.length})
                    </button>
                    <button
                        onClick={() => setTab('collaborations')}
                        className={`px-3 py-1.5 rounded-md text-xs font-medium ${tab === 'collaborations' ? 'bg-background shadow-sm' : 'text-muted-foreground'}`}
                    >
                        Collaborations ({collaborations.length})
                    </button>
                </div>
            </div>

            {tab === 'matching' && (
                <div className="space-y-6">
                    {/* Challenge selector & Cluster converter */}
                    <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
                        <div className="lg:col-span-2 bg-card border rounded-lg p-4 space-y-3">
                            <div className="flex flex-wrap items-center justify-between gap-2">
                                <label className="text-sm font-semibold">Select Innovation Challenge</label>
                                {selectedChallenge && (
                                    <span className="text-xs px-2 py-0.5 rounded bg-primary/10 text-primary font-mono">
                                        {selectedChallenge.reference_number} · {selectedChallenge.domain} · {selectedChallenge.district}
                                    </span>
                                )}
                            </div>
                            <select
                                value={selectedChallengeId ?? ''}
                                onChange={(e) => setSelectedChallengeId(Number(e.target.value))}
                                className="w-full px-3 py-2 border rounded-md bg-background text-sm"
                            >
                                {challenges.length === 0 && <option value="">No challenges available</option>}
                                {challenges.map((c) => (
                                    <option key={c.id} value={c.id}>
                                        {c.reference_number} — {c.title} ({c.domain} / {c.district})
                                    </option>
                                ))}
                            </select>

                            {selectedChallenge && (
                                <div className="text-xs text-muted-foreground space-y-1.5 pt-1">
                                    <p>{selectedChallenge.description}</p>
                                    <div className="flex flex-wrap gap-1.5 pt-1">
                                        {(selectedChallenge.required_capabilities?.length
                                            ? selectedChallenge.required_capabilities
                                            : selectedChallenge.required_expertise
                                        ).map((cap) => (
                                            <span key={cap} className="px-2 py-0.5 rounded-full bg-secondary text-secondary-foreground">
                                                {cap}
                                            </span>
                                        ))}
                                    </div>
                                </div>
                            )}
                        </div>

                        <div className="bg-card border rounded-lg p-4 space-y-3">
                            <div className="text-sm font-semibold flex items-center gap-1.5">
                                <PlusCircle className="h-4 w-4 text-primary" /> Generate Challenge from Cluster
                            </div>
                            <p className="text-xs text-muted-foreground">
                                Automatically extract domain, capabilities, and suggested partner types from a Problem Cluster.
                            </p>
                            <select
                                value={clusterToConvert}
                                onChange={(e) => setClusterToConvert(Number(e.target.value))}
                                className="w-full px-3 py-2 border rounded-md bg-background text-sm"
                            >
                                <option value={0}>Select cluster…</option>
                                {clusters.map((cl) => (
                                    <option key={cl.id} value={cl.id}>
                                        {cl.name} ({cl.domain} · {cl.district})
                                    </option>
                                ))}
                            </select>
                            <button
                                onClick={handleConvertCluster}
                                disabled={!clusterToConvert}
                                className="w-full px-3 py-2 bg-secondary text-secondary-foreground rounded-md text-xs font-medium disabled:opacity-50"
                            >
                                Extract Capabilities &amp; Create Challenge
                            </button>
                        </div>
                    </div>

                    {/* Matching Controls & Filters */}
                    <div className="bg-card border rounded-lg p-4 flex flex-wrap items-center justify-between gap-4">
                        <div className="flex flex-wrap items-center gap-3 text-xs">
                            <span className="font-semibold text-muted-foreground">Partner Types:</span>
                            {[
                                { id: 'university', label: 'Universities' },
                                { id: 'industry_company', label: 'Industry' },
                                { id: 'startup', label: 'Startups' },
                                { id: 'csr_org', label: 'CSR Orgs' },
                            ].map((opt) => (
                                <label key={opt.id} className="flex items-center gap-1.5 cursor-pointer">
                                    <input
                                        type="checkbox"
                                        checked={orgTypes.includes(opt.id)}
                                        onChange={() => toggleOrgType(opt.id)}
                                    />
                                    {opt.label}
                                </label>
                            ))}
                            <label className="flex items-center gap-1.5 cursor-pointer ml-2">
                                <input type="checkbox" checked={verifiedOnly} onChange={(e) => setVerifiedOnly(e.target.checked)} />
                                Verified Only
                            </label>
                            <label className="flex items-center gap-1.5 cursor-pointer">
                                <input type="checkbox" checked={aisheOnly} onChange={(e) => setAisheOnly(e.target.checked)} />
                                AISHE-Linked Only
                            </label>
                            <label className="flex items-center gap-1.5 ml-2">
                                Min Score:
                                <input
                                    type="number"
                                    min={0}
                                    max={100}
                                    value={minScore}
                                    onChange={(e) => setMinScore(Number(e.target.value))}
                                    className="w-16 px-2 py-1 border rounded bg-background"
                                />
                            </label>
                        </div>

                        <button
                            onClick={handleRunMatching}
                            disabled={!selectedChallengeId || running}
                            className="inline-flex items-center gap-2 px-4 py-2 bg-primary text-primary-foreground rounded-md text-sm font-medium disabled:opacity-50"
                        >
                            <Sparkles className="h-4 w-4" />
                            {running ? 'Running 8-Dim Match…' : 'Run Smart Matching'}
                        </button>
                    </div>

                    {/* Ranked Matches */}
                    <div className="space-y-3">
                        <h2 className="text-base font-semibold">Ranked Partner Recommendations ({matches.length})</h2>
                        {matches.length === 0 ? (
                            <div className="bg-card border rounded-lg p-8 text-center text-sm text-muted-foreground space-y-2">
                                <p>
                                    No eligible partner matches found for this challenge yet. Click <strong>Run Smart Matching</strong> to score registered partners.
                                </p>
                                {eligibilityDiagnostics && (
                                    <div className="text-xs bg-muted/40 rounded p-3 max-w-xl mx-auto space-y-1">
                                        <p className="font-medium text-foreground">{eligibilityDiagnostics.summary}</p>
                                        <p>
                                            Registered: {eligibilityDiagnostics.total_registered_partners} · Verified Eligible: {eligibilityDiagnostics.verified_eligible_partners} · Pending/Draft: {eligibilityDiagnostics.pending_or_draft_partners} · Excluded (Rejected/Suspended): {eligibilityDiagnostics.excluded_rejected_or_suspended}
                                        </p>
                                        <Link to="/universities" className="inline-flex items-center gap-1 text-primary hover:underline pt-1">
                                            Register &amp; Verify Partners in AISHE Directory <ArrowRight className="h-3 w-3" />
                                        </Link>
                                    </div>
                                )}
                            </div>
                        ) : (
                            matches.map((m) => {
                                const isExpanded = expandedMatchId === m.id;
                                return (
                                    <div key={m.id} className="bg-card border rounded-lg p-4 space-y-3">
                                        <div className="flex flex-wrap items-start justify-between gap-4">
                                            <div className="space-y-1">
                                                <div className="flex flex-wrap items-center gap-2">
                                                    <span className="text-xs font-mono px-2 py-0.5 rounded bg-muted">#{m.rank}</span>
                                                    {m.org_type === 'university' ? (
                                                        <GraduationCap className="h-4 w-4 text-primary" />
                                                    ) : (
                                                        <Building2 className="h-4 w-4 text-primary" />
                                                    )}
                                                    <h3 className="font-semibold text-base">{m.organization_name}</h3>
                                                    <span className={`text-[11px] px-2 py-0.5 rounded-full border font-medium ${CATEGORY_BADGES[m.match_category] || CATEGORY_BADGES.LOW_MATCH}`}>
                                                        {m.match_category.replace('_', ' ')}
                                                    </span>
                                                    <span className="text-[11px] px-2 py-0.5 rounded bg-secondary text-secondary-foreground uppercase">
                                                        {m.org_type.replace('_', ' ')}
                                                    </span>
                                                    {m.aishe_linked && (
                                                        <span className="text-[11px] px-2 py-0.5 rounded bg-indigo-500/15 text-indigo-700 font-medium">
                                                            AISHE Linked
                                                        </span>
                                                    )}
                                                    {(m.verified_status === 'VERIFIED' || m.verified_status === 'verified') ? (
                                                        <span className="text-[11px] px-2 py-0.5 rounded bg-emerald-500/15 text-emerald-700">
                                                            Verified
                                                        </span>
                                                    ) : (
                                                        <span className="text-[11px] px-2 py-0.5 rounded bg-amber-500/15 text-amber-700">
                                                            {m.verified_status.replace('_', ' ')}
                                                        </span>
                                                    )}
                                                </div>
                                                <p className="text-xs text-muted-foreground">
                                                    {m.district}, {m.state} · Recommended Mode: <strong>{m.recommended_collaboration_type}</strong> · Confidence: <strong>{m.confidence_level}</strong> ({Math.round(m.score_coverage * 100)}% profile coverage)
                                                </p>
                                                <p className="text-xs">{m.why_recommended}</p>
                                            </div>

                                            <div className="text-right space-y-1">
                                                <div className="text-2xl font-bold text-primary">{m.total_score.toFixed(1)}<span className="text-xs font-normal text-muted-foreground">/100</span></div>
                                                <div className="text-[11px] uppercase font-medium text-muted-foreground">
                                                    Status: <span className="text-foreground">{m.admin_status.replace('_', ' ')}</span>
                                                </div>
                                            </div>
                                        </div>

                                        {/* Matched vs Missing capabilities */}
                                        <div className="flex flex-wrap gap-4 text-xs">
                                            {m.matched_capabilities.length > 0 && (
                                                <div className="flex flex-wrap items-center gap-1">
                                                    <span className="text-emerald-700 font-medium">Matched:</span>
                                                    {m.matched_capabilities.map((c) => (
                                                        <span key={c} className="px-2 py-0.5 rounded bg-emerald-500/10 text-emerald-700">{c}</span>
                                                    ))}
                                                </div>
                                            )}
                                            {m.missing_capabilities.length > 0 && (
                                                <div className="flex flex-wrap items-center gap-1">
                                                    <span className="text-amber-700 font-medium">Gaps:</span>
                                                    {m.missing_capabilities.map((c) => (
                                                        <span key={c} className="px-2 py-0.5 rounded bg-amber-500/10 text-amber-700">{c}</span>
                                                    ))}
                                                </div>
                                            )}
                                        </div>

                                        {/* Actions */}
                                        <div className="flex flex-wrap items-center justify-between gap-2 pt-2 border-t">
                                            <div className="flex flex-wrap gap-2">
                                                <button
                                                    onClick={() => handleReviewMatch(m.id, 'approved')}
                                                    className="inline-flex items-center gap-1 px-2.5 py-1 rounded border text-xs hover:bg-emerald-500/10 text-emerald-700"
                                                >
                                                    <CheckCircle className="h-3.5 w-3.5" /> Approve
                                                </button>
                                                <button
                                                    onClick={() => handleReviewMatch(m.id, 'shortlisted')}
                                                    className="inline-flex items-center gap-1 px-2.5 py-1 rounded border text-xs hover:bg-blue-500/10 text-blue-700"
                                                >
                                                    <Bookmark className="h-3.5 w-3.5" /> Shortlist
                                                </button>
                                                <button
                                                    onClick={() => handleReviewMatch(m.id, 'rejected')}
                                                    className="inline-flex items-center gap-1 px-2.5 py-1 rounded border text-xs hover:bg-destructive/10 text-destructive"
                                                >
                                                    <XCircle className="h-3.5 w-3.5" /> Reject
                                                </button>
                                                {m.admin_status !== 'rejected' && (
                                                    <button
                                                        onClick={() => {
                                                            setCollabTarget(m);
                                                            setCollabType(m.recommended_collaboration_type || 'RESEARCH');
                                                            setCollabDesc(`Collaboration with ${m.organization_name} on ${selectedChallenge?.title || 'challenge'}`);
                                                        }}
                                                        className="inline-flex items-center gap-1 px-3 py-1 rounded bg-primary text-primary-foreground text-xs font-medium"
                                                    >
                                                        <Handshake className="h-3.5 w-3.5" /> Initiate Collaboration
                                                    </button>
                                                )}
                                            </div>
                                            <button
                                                onClick={() => setExpandedMatchId(isExpanded ? null : m.id)}
                                                className="inline-flex items-center gap-1 text-xs text-muted-foreground hover:text-foreground"
                                            >
                                                {isExpanded ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
                                                {isExpanded ? 'Hide 8-Dimension Breakdown' : 'View 8-Dimension Breakdown'}
                                            </button>
                                        </div>

                                        {isExpanded && (
                                            <div className="grid grid-cols-1 md:grid-cols-2 gap-3 pt-2 border-t bg-muted/20 p-3 rounded-md">
                                                {m.dimension_breakdown.map((dim) => (
                                                    <div key={dim.dimension} className="space-y-1 text-xs">
                                                        <div className="flex justify-between">
                                                            <span className="font-medium">{dim.label} ({Math.round(dim.weight * 100)}%)</span>
                                                            <span className="font-mono">{dim.raw_score.toFixed(0)}/100 (+{dim.weighted_contribution.toFixed(1)})</span>
                                                        </div>
                                                        <div className="h-2 w-full bg-muted rounded-full overflow-hidden">
                                                            <div
                                                                className="h-full bg-primary rounded-full"
                                                                style={{ width: `${Math.min(100, dim.raw_score)}%` }}
                                                            />
                                                        </div>
                                                        {dim.evidence?.length > 0 && (
                                                            <p className="text-[11px] text-muted-foreground">{dim.evidence.join(', ')}</p>
                                                        )}
                                                    </div>
                                                ))}
                                            </div>
                                        )}
                                    </div>
                                );
                            })
                        )}
                    </div>

                    {/* AISHE Directory Outreach Discovery */}
                    {aisheOutreach.length > 0 && (
                        <div className="bg-card border rounded-lg p-4 space-y-3">
                            <div className="flex flex-wrap items-center justify-between gap-2">
                                <div>
                                    <h2 className="text-sm font-semibold">
                                        AISHE Outreach Discovery — Unregistered Institutions ({selectedChallenge?.district})
                                    </h2>
                                    <p className="text-xs text-muted-foreground">
                                        Directory-based outreach candidates only. Not verified Smart Matching partners — register and verify capabilities before formal matching.
                                    </p>
                                </div>
                                <Link to="/universities" className="text-xs text-primary hover:underline inline-flex items-center gap-1">
                                    Browse Full AISHE Directory <ArrowRight className="h-3 w-3" />
                                </Link>
                            </div>
                            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
                                {aisheOutreach.map((item) => (
                                    <div key={`${item.aishe_kind}-${item.aishe_id}`} className="border rounded-lg p-3 text-xs space-y-2 flex flex-col justify-between">
                                        <div className="space-y-1">
                                            <div className="flex items-center justify-between gap-2">
                                                <span className="font-mono px-1.5 py-0.5 rounded bg-blue-50 text-blue-700 border border-blue-200 text-[10px]">
                                                    {item.aishe_code}
                                                </span>
                                                <span className="px-1.5 py-0.5 rounded bg-amber-500/15 text-amber-800 text-[10px] font-medium">
                                                    AISHE Outreach Candidate — Not a Registered Partner
                                                </span>
                                            </div>
                                            <div className="font-semibold text-sm leading-snug">{item.name}</div>
                                            <div className="text-muted-foreground">
                                                {item.institution_type} · {[item.district, item.state].filter(Boolean).join(', ')}
                                            </div>
                                            {item.match_reasons && item.match_reasons.length > 0 && (
                                                <div className="text-[11px] text-foreground/80">
                                                    <strong>Why surfaced:</strong> {item.match_reasons.join(' · ')}
                                                </div>
                                            )}
                                            {item.data_limitation_note && (
                                                <p className="text-[10px] text-muted-foreground italic">{item.data_limitation_note}</p>
                                            )}
                                        </div>
                                        <Link
                                            to={`/universities?aishe_code=${encodeURIComponent(item.aishe_code)}`}
                                            className="inline-flex items-center justify-center gap-1 px-2.5 py-1.5 rounded bg-secondary text-secondary-foreground hover:bg-secondary/80 font-medium text-[11px]"
                                        >
                                            Register as Partner <ArrowRight className="h-3 w-3" />
                                        </Link>
                                    </div>
                                ))}
                            </div>
                        </div>
                    )}
                </div>
            )}

            {tab === 'collaborations' && (
                <div className="space-y-3">
                    <h2 className="text-base font-semibold">Collaboration Workflow Tracker ({collaborations.length})</h2>
                    {collaborations.length === 0 ? (
                        <div className="bg-card border rounded-lg p-8 text-center text-sm text-muted-foreground">
                            No collaborations initiated yet. Approve a smart match and click <strong>Initiate Collaboration</strong>.
                        </div>
                    ) : (
                        collaborations.map((c) => (
                            <div key={c.id} className="bg-card border rounded-lg p-4 flex flex-wrap items-start justify-between gap-4">
                                <div className="space-y-1 max-w-2xl">
                                    <div className="flex flex-wrap items-center gap-2">
                                        <span className="font-semibold text-sm">{c.organization_name || `Org #${c.industry_org_id}`}</span>
                                        <span className={`text-[11px] px-2 py-0.5 rounded font-medium ${COLLAB_STATUS_COLORS[c.status] || 'bg-muted'}`}>
                                            {c.status}
                                        </span>
                                        <span className="text-[11px] px-2 py-0.5 rounded bg-secondary text-secondary-foreground">
                                            {c.collaboration_type}
                                        </span>
                                    </div>
                                    {c.challenge_title && (
                                        <div className="text-xs text-muted-foreground">Challenge: <strong>{c.challenge_title}</strong></div>
                                    )}
                                    <p className="text-xs">{c.description}</p>
                                    {c.resource_commitment && (
                                        <p className="text-xs text-muted-foreground">Commitment: {c.resource_commitment}</p>
                                    )}
                                    {c.project_id && (
                                        <Link to="/projects" className="inline-flex items-center gap-1 text-xs text-primary hover:underline pt-1">
                                            Open Linked Project #{c.project_id} <ArrowRight className="h-3 w-3" />
                                        </Link>
                                    )}
                                </div>

                                <div className="flex flex-wrap gap-2">
                                    {c.status === 'PENDING_APPROVAL' && (
                                        <>
                                            <button
                                                onClick={() => handleTransitionCollab(c.id, 'APPROVED')}
                                                className="px-2.5 py-1 rounded bg-primary text-primary-foreground text-xs font-medium"
                                            >
                                                Approve
                                            </button>
                                            <button
                                                onClick={() => handleTransitionCollab(c.id, 'REJECTED')}
                                                className="px-2.5 py-1 rounded border text-destructive text-xs"
                                            >
                                                Reject
                                            </button>
                                        </>
                                    )}
                                    {c.status === 'APPROVED' && (
                                        <button
                                            onClick={() => handleTransitionCollab(c.id, 'ACCEPTED_BY_PARTNER')}
                                            className="px-2.5 py-1 rounded bg-indigo-600 text-white text-xs font-medium"
                                        >
                                            Mark Partner Accepted
                                        </button>
                                    )}
                                    {(c.status === 'ACCEPTED_BY_PARTNER' || c.status === 'APPROVED') && (
                                        <button
                                            onClick={() => handleTransitionCollab(c.id, 'IN_PROGRESS', !c.project_id)}
                                            className="px-2.5 py-1 rounded bg-purple-600 text-white text-xs font-medium"
                                        >
                                            {c.project_id ? 'Start Execution' : 'Start & Create Project'}
                                        </button>
                                    )}
                                    {c.status === 'IN_PROGRESS' && (
                                        <button
                                            onClick={() => handleTransitionCollab(c.id, 'PILOT')}
                                            className="px-2.5 py-1 rounded bg-cyan-600 text-white text-xs font-medium"
                                        >
                                            Move to Pilot
                                        </button>
                                    )}
                                    {c.status === 'PILOT' && (
                                        <button
                                            onClick={() => handleTransitionCollab(c.id, 'COMPLETED')}
                                            className="px-2.5 py-1 rounded bg-emerald-600 text-white text-xs font-medium"
                                        >
                                            Mark Completed
                                        </button>
                                    )}
                                </div>
                            </div>
                        ))
                    )}
                </div>
            )}

            {/* Initiate Collaboration Modal */}
            {collabTarget && (
                <div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4">
                    <form onSubmit={handleInitiateCollab} className="bg-card border rounded-lg p-6 max-w-lg w-full space-y-4 shadow-xl">
                        <h3 className="text-lg font-semibold">Initiate Collaboration</h3>
                        <p className="text-xs text-muted-foreground">
                            Partner: <strong>{collabTarget.organization_name}</strong> ({collabTarget.total_score.toFixed(1)}/100)
                        </p>
                        <div className="space-y-1">
                            <label className="text-xs font-medium">Collaboration Type</label>
                            <select
                                value={collabType}
                                onChange={(e) => setCollabType(e.target.value)}
                                className="w-full px-3 py-2 border rounded-md bg-background text-sm"
                            >
                                {['RESEARCH', 'PROTOTYPE', 'PILOT', 'FUNDING', 'DEPLOYMENT', 'MENTORSHIP', 'JOINT_CONSORTIUM'].map((t) => (
                                    <option key={t} value={t}>{t}</option>
                                ))}
                            </select>
                        </div>
                        <div className="space-y-1">
                            <label className="text-xs font-medium">Scope &amp; Description</label>
                            <textarea
                                required
                                rows={3}
                                value={collabDesc}
                                onChange={(e) => setCollabDesc(e.target.value)}
                                className="w-full px-3 py-2 border rounded-md bg-background text-sm"
                            />
                        </div>
                        <div className="space-y-1">
                            <label className="text-xs font-medium">Resource / Lab / Funding Commitment</label>
                            <input
                                value={collabCommitment}
                                onChange={(e) => setCollabCommitment(e.target.value)}
                                placeholder="e.g., 2 faculty mentors, IoT water lab access, ₹2L CSR grant"
                                className="w-full px-3 py-2 border rounded-md bg-background text-sm"
                            />
                        </div>
                        <label className="flex items-center gap-2 text-xs">
                            <input
                                type="checkbox"
                                checked={collabAutoApprove}
                                onChange={(e) => setCollabAutoApprove(e.target.checked)}
                            />
                            Auto-approve immediately as Admin
                        </label>
                        <div className="flex justify-end gap-2 pt-2">
                            <button
                                type="button"
                                onClick={() => setCollabTarget(null)}
                                className="px-3 py-1.5 border rounded-md text-xs"
                            >
                                Cancel
                            </button>
                            <button type="submit" className="px-4 py-1.5 bg-primary text-primary-foreground rounded-md text-xs font-medium">
                                Create Collaboration
                            </button>
                        </div>
                    </form>
                </div>
            )}
        </div>
    );
}
