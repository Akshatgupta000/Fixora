import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import api from '@/services/api';
import { useAuthStore } from '@/store/auth';
import { ProblemCluster } from '@/types/civic';
import { toast } from 'sonner';
import { Layers, SlidersHorizontal, CheckCircle, Scissors, Users } from 'lucide-react';

export default function ClustersPage() {
    const { user } = useAuthStore();
    const isOfficer = user?.role === 'admin' || user?.role === 'government_officer';
    const [clusters, setClusters] = useState<ProblemCluster[]>([]);
    const [loading, setLoading] = useState(true);
    const [running, setRunning] = useState(false);

    const loadClusters = () => {
        setLoading(true);
        api.get('/api/v1/clusters')
            .then((r) => setClusters(r.data))
            .catch(() => toast.error('Failed to load issue clusters'))
            .finally(() => setLoading(false));
    };

    useEffect(() => {
        loadClusters();
    }, []);

    const handleAutoCluster = async () => {
        setRunning(true);
        try {
            const { data } = await api.post('/api/v1/clusters/auto-cluster');
            toast.success(`Auto-clustering finished: ${data.length} new cluster(s) created.`);
            loadClusters();
        } catch (err: unknown) {
            const detail = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
            toast.error(typeof detail === 'string' ? detail : 'Auto-clustering failed');
        } finally {
            setRunning(false);
        }
    };

    const handleApprove = async (clusterId: number, status: string) => {
        try {
            await api.patch(`/api/v1/clusters/${clusterId}`, { status });
            toast.success(`Cluster marked ${status}`);
            loadClusters();
        } catch {
            toast.error('Failed to update cluster');
        }
    };

    const handleSplit = async (cluster: ProblemCluster) => {
        if (cluster.members.length < 2) {
            toast.error('Need at least 2 reports to split a cluster.');
            return;
        }
        const extractId = cluster.members[cluster.members.length - 1].feedback_id;
        try {
            await api.post(`/api/v1/clusters/${cluster.id}/split`, {
                feedback_ids: [extractId],
                new_name: `${cluster.name} (Split #${extractId})`,
            });
            toast.success('Cluster split successfully');
            loadClusters();
        } catch {
            toast.error('Failed to split cluster');
        }
    };

    return (
        <div className="p-8 space-y-6">
            <div className="flex flex-wrap items-center justify-between gap-4">
                <div>
                    <h1 className="text-2xl font-bold flex items-center gap-2">
                        <Layers className="h-6 w-6 text-primary" /> Civic Issue Clusters
                    </h1>
                    <p className="text-sm text-muted-foreground">
                        Related civic reports grouped by domain, location, and semantic similarity with deduplicated population impact.
                    </p>
                </div>
                {isOfficer && (
                    <button
                        onClick={handleAutoCluster}
                        disabled={running}
                        className="flex items-center gap-2 bg-primary text-primary-foreground px-4 py-2 rounded-md text-sm font-medium hover:bg-primary/90 disabled:opacity-50"
                    >
                        <SlidersHorizontal className="h-4 w-4" />
                        {running ? 'Clustering…' : 'Run Auto-Clustering'}
                    </button>
                )}
            </div>

            {loading ? (
                <div className="flex justify-center py-12">
                    <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary" />
                </div>
            ) : clusters.length === 0 ? (
                <div className="bg-card border rounded-xl p-10 text-center text-muted-foreground">
                    No issue clusters yet. Submit related feedback reports and run auto-clustering.
                </div>
            ) : (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    {clusters.map((cl) => (
                        <div key={cl.id} className="bg-card border rounded-xl p-6 space-y-4">
                            <div className="flex items-start justify-between gap-3">
                                <div>
                                    <span className="text-xs font-medium px-2 py-0.5 rounded-full bg-blue-100 text-blue-800">
                                        {cl.domain}
                                    </span>
                                    <h3 className="font-semibold text-lg mt-2">{cl.name}</h3>
                                    <p className="text-xs text-muted-foreground">{cl.district} · Priority: {cl.priority.toUpperCase()}</p>
                                </div>
                                <span className="text-xs px-2 py-1 rounded-full bg-muted capitalize font-medium">
                                    {cl.status}
                                </span>
                            </div>

                            {cl.summary && <p className="text-sm text-muted-foreground">{cl.summary}</p>}

                            <div className="grid grid-cols-3 gap-2 bg-muted/40 rounded-lg p-3 text-center">
                                <div>
                                    <div className="text-lg font-bold">{cl.members.length}</div>
                                    <div className="text-xs text-muted-foreground">Reports</div>
                                </div>
                                <div>
                                    <div className="text-lg font-bold">{cl.raw_total_population}</div>
                                    <div className="text-xs text-muted-foreground">Raw Pop.</div>
                                </div>
                                <div>
                                    <div className="text-lg font-bold text-primary flex items-center justify-center gap-1">
                                        <Users className="h-4 w-4" />
                                        {cl.deduplicated_population}
                                    </div>
                                    <div className="text-xs text-muted-foreground">Deduped Pop.</div>
                                </div>
                            </div>

                            <div className="flex flex-wrap gap-2">
                                {cl.members.map((m) => (
                                    <Link
                                        key={m.id}
                                        to={`/feedback/${m.feedback_id}`}
                                        className="text-xs px-2 py-1 rounded bg-muted hover:bg-muted/80"
                                    >
                                        Report #{m.feedback_id} ({Math.round(m.similarity_score * 100)}%)
                                    </Link>
                                ))}
                            </div>

                            {isOfficer && (
                                <div className="flex flex-wrap gap-2 pt-2 border-t">
                                    <button
                                        onClick={() => handleApprove(cl.id, 'active')}
                                        className="flex items-center gap-1 text-xs px-3 py-1.5 rounded-md bg-emerald-600 text-white hover:bg-emerald-700"
                                    >
                                        <CheckCircle className="h-3.5 w-3.5" /> Approve Active
                                    </button>
                                    {cl.members.length >= 2 && (
                                        <button
                                            onClick={() => handleSplit(cl)}
                                            className="flex items-center gap-1 text-xs px-3 py-1.5 rounded-md border hover:bg-muted"
                                        >
                                            <Scissors className="h-3.5 w-3.5" /> Split Last Report
                                        </button>
                                    )}
                                </div>
                            )}
                        </div>
                    ))}
                </div>
            )}
        </div>
    );
}

