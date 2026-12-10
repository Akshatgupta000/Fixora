import { useCallback, useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { toast } from 'sonner';
import { FolderKanban, MapPin, Plus, Search, Users } from 'lucide-react';
import api from '@/services/api';
import { useAuthStore } from '@/store/auth';

interface CommunityProjectItem {
    id: number;
    title: string;
    description: string | null;
    category: string | null;
    location: string | null;
    status: string;
    progress_pct: number;
    required_volunteers: number;
    required_skills: string[];
    volunteers_count: number;
    owner_name: string | null;
    owner_group_name: string | null;
}

interface MyGroupOption {
    id: number;
    name: string;
    my_role: string;
}

const cardSurface =
    'rounded-3xl border border-white/80 bg-white/90 shadow-[0_12px_32px_-12px_rgba(30,64,175,0.16)] backdrop-blur-sm';

export default function CommunityProjectsPage() {
    const userId = useAuthStore((s) => s.user?.id);
    const [searchParams, setSearchParams] = useSearchParams();
    const linkedIssueId = searchParams.get('issue_id');
    const [projects, setProjects] = useState<CommunityProjectItem[]>([]);
    const [myGroups, setMyGroups] = useState<MyGroupOption[]>([]);
    const [loading, setLoading] = useState(true);
    const [search, setSearch] = useState('');
    const [locationFilter, setLocationFilter] = useState('');
    const [openOnly, setOpenOnly] = useState(false);
    const [scope, setScope] = useState<'discover' | 'mine' | 'joined'>('discover');

    const [showCreate, setShowCreate] = useState(Boolean(linkedIssueId));
    const [creating, setCreating] = useState(false);
    const [form, setForm] = useState({
        title: '',
        category: 'Environment',
        location: '',
        visibility: 'public' as 'public' | 'private',
        description: '',
        objectives: '',
        required_volunteers: 10,
        skillsText: '',
        owner_group_id: '',
        requires_approval: true,
    });

    const loadProjects = useCallback(async () => {
        setLoading(true);
        try {
            const params: Record<string, string | boolean> = { scope };
            if (search.trim()) params.search = search.trim();
            if (locationFilter.trim()) params.location = locationFilter.trim();
            if (openOnly) params.open_for_volunteers = true;
            const { data } = await api.get<CommunityProjectItem[]>('/api/v1/projects/discover', { params });
            setProjects(data);
        } catch {
            toast.error('Could not load community projects.');
        } finally {
            setLoading(false);
        }
    }, [search, locationFilter, openOnly, scope, userId]);

    useEffect(() => {
        void loadProjects();
    }, [loadProjects]);

    useEffect(() => {
        api.get<{ groups_joined: MyGroupOption[] }>('/api/v1/profile/community')
            .then((r) =>
                setMyGroups(
                    (r.data.groups_joined || []).filter((g) =>
                        ['owner', 'admin', 'project_lead'].includes(g.my_role),
                    ),
                ),
            )
            .catch(() => {});
    }, []);

    const handleCreate = async (e: React.FormEvent) => {
        e.preventDefault();
        if (!form.title.trim() || creating) return;
        setCreating(true);
        try {
            await api.post('/api/v1/projects/community', {
                title: form.title.trim(),
                category: form.category,
                location: form.location.trim() || null,
                visibility: form.visibility,
                description: form.description.trim() || null,
                objectives: form.objectives.trim() || null,
                required_volunteers: Number(form.required_volunteers) || 0,
                required_skills: form.skillsText
                    .split(',')
                    .map((s) => s.trim())
                    .filter(Boolean),
                owner_group_id: form.owner_group_id ? Number(form.owner_group_id) : null,
                requires_approval: form.requires_approval,
                issue_ids: linkedIssueId ? [Number(linkedIssueId)] : [],
            });
            toast.success('Community project started!');
            if (linkedIssueId) {
                setSearchParams({});
            }
            setShowCreate(false);
            setForm({
                title: '',
                category: 'Environment',
                location: '',
                visibility: 'public',
                description: '',
                objectives: '',
                required_volunteers: 10,
                skillsText: '',
                owner_group_id: '',
                requires_approval: true,
            });
            await loadProjects();
        } catch (err: unknown) {
            const msg = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
            toast.error(typeof msg === 'string' ? msg : 'Could not create project.');
        } finally {
            setCreating(false);
        }
    };

    return (
        <div
            className="min-h-full px-4 py-6 sm:px-6 lg:px-8"
            style={{
                background: 'linear-gradient(180deg, #DBEAFE 0%, #E0F2FE 40%, #F0F9FF 75%, #EFF6FF 100%)',
            }}
        >
            <div className="mx-auto max-w-[1440px] space-y-6">
                <header className="flex flex-wrap items-end justify-between gap-4 border-b border-blue-200/60 pb-5">
                    <div>
                        <span className="mb-2 inline-flex items-center gap-1.5 rounded-full bg-white/85 px-3 py-1 text-xs font-medium text-blue-900 ring-1 ring-blue-100">
                            <FolderKanban className="h-3.5 w-3.5 text-blue-700" />
                            Community Projects
                        </span>
                        <h1 className="font-serif text-3xl text-blue-950 sm:text-4xl">
                            Turn Shared Issues into Real Action
                        </h1>
                        <p className="mt-1 text-sm text-slate-600">
                            Start an initiative individually or through a community group, recruit volunteers, and track impact.
                        </p>
                    </div>
                    <button
                        type="button"
                        onClick={() => setShowCreate((v) => !v)}
                        className="inline-flex items-center gap-2 rounded-full bg-yellow-400 px-5 py-2.5 text-sm font-semibold text-slate-900 shadow-xs transition-colors hover:bg-yellow-300"
                    >
                        <Plus className="h-4 w-4" />
                        {showCreate ? 'Close Form' : 'Start a Project'}
                    </button>
                </header>

                {showCreate && (
                    <form onSubmit={handleCreate} className={`${cardSurface} space-y-4 p-6`}>
                        <h2 className="font-serif text-2xl text-blue-950">Start a Community Project</h2>
                        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                            <div>
                                <label className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-600">
                                    Project Name *
                                </label>
                                <input
                                    required
                                    value={form.title}
                                    onChange={(e) => setForm({ ...form, title: e.target.value })}
                                    placeholder="e.g. Neighbourhood Solar Streetlights"
                                    className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm"
                                />
                            </div>
                            <div>
                                <label className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-600">
                                    Category
                                </label>
                                <select
                                    value={form.category}
                                    onChange={(e) => setForm({ ...form, category: e.target.value })}
                                    className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm"
                                >
                                    <option value="Environment">Environment</option>
                                    <option value="Roads & Infrastructure">Roads &amp; Infrastructure</option>
                                    <option value="Waste Management">Waste Management</option>
                                    <option value="Water Supply">Water Supply</option>
                                    <option value="Education">Education</option>
                                    <option value="Public Health">Public Health</option>
                                    <option value="Public Safety">Public Safety</option>
                                    <option value="Community Development">Community Development</option>
                                </select>
                            </div>
                            <div>
                                <label className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-600">
                                    Location
                                </label>
                                <input
                                    value={form.location}
                                    onChange={(e) => setForm({ ...form, location: e.target.value })}
                                    placeholder="City / Ward"
                                    className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm"
                                />
                            </div>
                            <div>
                                <label className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-600">
                                    Ownership
                                </label>
                                <select
                                    value={form.owner_group_id}
                                    onChange={(e) => setForm({ ...form, owner_group_id: e.target.value })}
                                    className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm"
                                >
                                    <option value="">Individual Initiative (Me)</option>
                                    {myGroups.map((g) => (
                                        <option key={g.id} value={g.id}>
                                            Group: {g.name}
                                        </option>
                                    ))}
                                </select>
                            </div>
                        </div>

                        <div className="grid gap-4 sm:grid-cols-3">
                            <div>
                                <label className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-600">
                                    Volunteers Needed
                                </label>
                                <input
                                    type="number"
                                    min={0}
                                    value={form.required_volunteers}
                                    onChange={(e) =>
                                        setForm({ ...form, required_volunteers: Number(e.target.value) })
                                    }
                                    className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm"
                                />
                            </div>
                            <div className="sm:col-span-2">
                                <label className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-600">
                                    Required Skills (comma-separated)
                                </label>
                                <input
                                    value={form.skillsText}
                                    onChange={(e) => setForm({ ...form, skillsText: e.target.value })}
                                    placeholder="gardening, carpentry, logistics, photography"
                                    className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm"
                                />
                            </div>
                        </div>

                        <div className="grid gap-4 sm:grid-cols-2">
                            <textarea
                                rows={2}
                                value={form.description}
                                onChange={(e) => setForm({ ...form, description: e.target.value })}
                                placeholder="Describe what this project aims to fix..."
                                className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm"
                            />
                            <textarea
                                rows={2}
                                value={form.objectives}
                                onChange={(e) => setForm({ ...form, objectives: e.target.value })}
                                placeholder="Key objectives & expected outcomes..."
                                className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm"
                            />
                        </div>

                        <div className="flex flex-wrap items-center justify-between gap-3">
                            <label className="inline-flex items-center gap-2 text-sm text-slate-700">
                                <input
                                    type="checkbox"
                                    checked={form.requires_approval}
                                    onChange={(e) => setForm({ ...form, requires_approval: e.target.checked })}
                                />
                                Require volunteer approval before joining
                            </label>
                            <button
                                type="submit"
                                disabled={creating}
                                className="rounded-full bg-blue-700 px-6 py-2 text-sm font-semibold text-white hover:bg-blue-800 disabled:opacity-50"
                            >
                                {creating ? 'Creating…' : 'Launch Project'}
                            </button>
                        </div>
                    </form>
                )}

                {/* Scope Tabs + Filters */}
                <div className="flex flex-wrap gap-2">
                    {[
                        { key: 'discover' as const, label: 'Discover Projects' },
                        { key: 'mine' as const, label: 'My Projects' },
                        { key: 'joined' as const, label: 'Joined Projects' },
                    ].map((tab) => (
                        <button
                            key={tab.key}
                            type="button"
                            onClick={() => setScope(tab.key)}
                            className={`rounded-full px-4 py-1.5 text-xs font-semibold transition-colors ${
                                scope === tab.key
                                    ? 'bg-blue-600 text-white shadow-xs'
                                    : 'bg-white/85 text-slate-700 hover:bg-blue-50'
                            }`}
                        >
                            {tab.label}
                        </button>
                    ))}
                </div>

                <div className={`${cardSurface} flex flex-wrap items-center gap-3 p-4`}>
                    <div className="relative min-w-[200px] flex-1">
                        <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
                        <input
                            value={search}
                            onChange={(e) => setSearch(e.target.value)}
                            placeholder="Search projects..."
                            className="w-full rounded-xl border border-slate-200 bg-white py-2 pl-9 pr-3 text-sm"
                        />
                    </div>
                    <input
                        value={locationFilter}
                        onChange={(e) => setLocationFilter(e.target.value)}
                        placeholder="Filter by location..."
                        className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm"
                    />
                    <label className="inline-flex cursor-pointer items-center gap-2 text-sm text-slate-700">
                        <input
                            type="checkbox"
                            checked={openOnly}
                            onChange={(e) => setOpenOnly(e.target.checked)}
                        />
                        Open for volunteers
                    </label>
                </div>

                {loading ? (
                    <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                        {[0, 1, 2].map((i) => (
                            <div key={i} className={`${cardSurface} h-52 animate-pulse p-6`} />
                        ))}
                    </div>
                ) : projects.length === 0 ? (
                    <div className={`${cardSurface} p-12 text-center`}>
                        <FolderKanban className="mx-auto h-9 w-9 text-blue-400" />
                        <h2 className="mt-3 font-serif text-2xl text-blue-950">No projects found</h2>
                        <p className="mt-1 text-sm text-slate-600">
                            Be the first to start a collaborative community initiative.
                        </p>
                    </div>
                ) : (
                    <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
                        {projects.map((p) => (
                            <Link
                                key={p.id}
                                to={`/community-projects/${p.id}`}
                                className={`${cardSurface} flex flex-col justify-between p-6 transition-all hover:-translate-y-0.5 hover:border-blue-300`}
                            >
                                <div>
                                    <div className="flex items-center justify-between gap-2 text-xs">
                                        <span className="rounded-full bg-blue-50 px-2.5 py-0.5 font-medium text-blue-800">
                                            {p.category || 'Community'}
                                        </span>
                                        <span className="rounded-full bg-amber-50 px-2.5 py-0.5 font-medium capitalize text-amber-800">
                                            {p.status.replace(/_/g, ' ')}
                                        </span>
                                    </div>
                                    <h3 className="mt-3 font-serif text-2xl text-blue-950">{p.title}</h3>
                                    {p.description && (
                                        <p className="mt-2 line-clamp-2 text-sm text-slate-600">{p.description}</p>
                                    )}
                                    <p className="mt-2 text-xs text-slate-500">
                                        Led by {p.owner_group_name || p.owner_name || 'Community Member'}
                                    </p>
                                </div>

                                <div className="mt-5 space-y-2 border-t border-blue-50 pt-4 text-xs text-slate-600">
                                    <div className="h-1.5 overflow-hidden rounded-full bg-blue-100">
                                        <div
                                            className="h-full rounded-full bg-blue-700"
                                            style={{ width: `${p.progress_pct}%` }}
                                        />
                                    </div>
                                    <div className="flex items-center justify-between">
                                        <span className="inline-flex items-center gap-1">
                                            <Users className="h-3.5 w-3.5 text-blue-600" />
                                            {p.volunteers_count}
                                            {p.required_volunteers > 0 ? ` / ${p.required_volunteers}` : ''} members
                                        </span>
                                        {p.location && (
                                            <span className="inline-flex items-center gap-1">
                                                <MapPin className="h-3.5 w-3.5 text-blue-600" />
                                                {p.location}
                                            </span>
                                        )}
                                    </div>
                                </div>
                            </Link>
                        ))}
                    </div>
                )}
            </div>
        </div>
    );
}

