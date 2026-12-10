import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { toast } from 'sonner';
import { BadgeCheck, MapPin, Plus, Search, Users } from 'lucide-react';
import api from '@/services/api';
import { useAuthStore } from '@/store/auth';

interface GroupItem {
    id: number;
    name: string;
    slug: string;
    description: string | null;
    category: string;
    location: string | null;
    visibility: 'public' | 'private';
    verification_status: string;
    verification_type: string | null;
    member_count: number;
}

const CATEGORIES = [
    { value: '', label: 'All Categories' },
    { value: 'local_community', label: 'Local Community' },
    { value: 'university', label: 'University / College' },
    { value: 'ngo', label: 'NGO / Nonprofit' },
    { value: 'residential_society', label: 'Residential Society' },
    { value: 'student_club', label: 'Student Club' },
    { value: 'environmental', label: 'Environmental Group' },
    { value: 'youth_organization', label: 'Youth Organization' },
    { value: 'interest_based', label: 'Interest-Based' },
    { value: 'other', label: 'Other' },
];

const cardSurface =
    'rounded-3xl border border-white/80 bg-white/90 shadow-[0_12px_32px_-12px_rgba(30,64,175,0.16)] backdrop-blur-sm';

export default function GroupsPage() {
    const userId = useAuthStore((s) => s.user?.id);
    const [groups, setGroups] = useState<GroupItem[]>([]);
    const [joinedGroupIds, setJoinedGroupIds] = useState<Set<number>>(new Set());
    const [loading, setLoading] = useState(true);
    const [search, setSearch] = useState('');
    const [category, setCategory] = useState('');
    const [locationFilter, setLocationFilter] = useState('');
    const [mineOnly, setMineOnly] = useState(false);
    const [page, setPage] = useState(1);
    const PAGE_SIZE = 12;

    const [showCreate, setShowCreate] = useState(false);
    const [creating, setCreating] = useState(false);
    const [form, setForm] = useState({
        name: '',
        category: 'local_community',
        location: '',
        visibility: 'public' as 'public' | 'private',
        description: '',
        rules: '',
    });

    const loadGroups = useCallback(async () => {
        setLoading(true);
        try {
            const params: Record<string, string | number | boolean> = {
                page,
                page_size: PAGE_SIZE,
            };
            if (search.trim()) params.search = search.trim();
            if (category) params.category = category;
            if (locationFilter.trim()) params.location = locationFilter.trim();
            if (mineOnly) params.mine = true;
            const { data } = await api.get<GroupItem[]>('/api/v1/groups', { params });
            setGroups(data);
            if (userId) {
                const { data: myGroups } = await api.get<GroupItem[]>('/api/v1/groups', {
                    params: { mine: true, page_size: 100 },
                });
                setJoinedGroupIds(new Set(myGroups.map((g) => g.id)));
            } else {
                setJoinedGroupIds(new Set());
            }
        } catch {
            toast.error('Could not load communities.');
        } finally {
            setLoading(false);
        }
    }, [search, category, locationFilter, mineOnly, page, userId]);

    useEffect(() => {
        setPage(1);
    }, [search, category, locationFilter, mineOnly]);

    useEffect(() => {
        void loadGroups();
    }, [loadGroups]);

    const handleCreate = async (e: React.FormEvent) => {
        e.preventDefault();
        if (!form.name.trim() || creating) return;
        setCreating(true);
        try {
            await api.post('/api/v1/groups', form);
            toast.success('Community group created!');
            setShowCreate(false);
            setForm({
                name: '',
                category: 'local_community',
                location: '',
                visibility: 'public',
                description: '',
                rules: '',
            });
            await loadGroups();
        } catch (err: unknown) {
            const detail = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
            toast.error(typeof detail === 'string' ? detail : 'Failed to create group.');
        } finally {
            setCreating(false);
        }
    };

    const handleJoin = async (groupId: number) => {
        try {
            const { data } = await api.post<{ status: string }>(`/api/v1/groups/${groupId}/join`);
            toast.success(
                data.status === 'active'
                    ? 'Joined community!'
                    : 'Join request sent to group admins.',
            );
            await loadGroups();
        } catch (err: unknown) {
            const detail = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
            toast.error(typeof detail === 'string' ? detail : 'Could not join group.');
        }
    };

    return (
        <div
            className="min-h-full px-4 py-6 sm:px-6 lg:px-8"
            style={{
                background:
                    'linear-gradient(180deg, #DBEAFE 0%, #E0F2FE 40%, #F0F9FF 75%, #EFF6FF 100%)',
            }}
        >
            <div className="mx-auto max-w-[1440px] space-y-6">
                <header className="flex flex-wrap items-end justify-between gap-4 border-b border-blue-200/60 pb-5">
                    <div>
                        <span className="mb-2 inline-flex items-center gap-1.5 rounded-full bg-white/85 px-3 py-1 text-xs font-medium text-blue-900 ring-1 ring-blue-100">
                            <Users className="h-3.5 w-3.5 text-blue-700" />
                            Communities &amp; Groups
                        </span>
                        <h1 className="font-serif text-3xl text-blue-950 sm:text-4xl">
                            Organize Together for Local Impact
                        </h1>
                        <p className="mt-1 text-sm text-slate-600">
                            Join neighbourhood groups, university clubs, NGOs, and civic collectives—or start your own.
                        </p>
                    </div>

                    <button
                        type="button"
                        onClick={() => setShowCreate((v) => !v)}
                        className="inline-flex items-center gap-2 rounded-full bg-yellow-400 px-5 py-2.5 text-sm font-semibold text-slate-900 shadow-xs transition-colors hover:bg-yellow-300"
                    >
                        <Plus className="h-4 w-4" />
                        {showCreate ? 'Close Form' : 'Create Group'}
                    </button>
                </header>

                {showCreate && (
                    <form onSubmit={handleCreate} className={`${cardSurface} space-y-4 p-6`}>
                        <h2 className="font-serif text-2xl text-blue-950">Start a Community Group</h2>
                        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                            <div>
                                <label className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-600">
                                    Group Name *
                                </label>
                                <input
                                    required
                                    value={form.name}
                                    onChange={(e) => setForm({ ...form, name: e.target.value })}
                                    placeholder="e.g. Indiranagar Green Volunteers"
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
                                    {CATEGORIES.filter((c) => c.value).map((c) => (
                                        <option key={c.value} value={c.value}>
                                            {c.label}
                                        </option>
                                    ))}
                                </select>
                            </div>
                            <div>
                                <label className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-600">
                                    Location
                                </label>
                                <input
                                    value={form.location}
                                    onChange={(e) => setForm({ ...form, location: e.target.value })}
                                    placeholder="City or Neighbourhood"
                                    className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm"
                                />
                            </div>
                            <div>
                                <label className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-600">
                                    Visibility
                                </label>
                                <select
                                    value={form.visibility}
                                    onChange={(e) =>
                                        setForm({ ...form, visibility: e.target.value as 'public' | 'private' })
                                    }
                                    className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm"
                                >
                                    <option value="public">Public (anyone can join)</option>
                                    <option value="private">Private (approval required)</option>
                                </select>
                            </div>
                        </div>
                        <div className="grid gap-4 sm:grid-cols-2">
                            <div>
                                <label className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-600">
                                    Description
                                </label>
                                <textarea
                                    rows={2}
                                    value={form.description}
                                    onChange={(e) => setForm({ ...form, description: e.target.value })}
                                    placeholder="What does this community focus on?"
                                    className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm"
                                />
                            </div>
                            <div>
                                <label className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-600">
                                    Community Rules (optional)
                                </label>
                                <textarea
                                    rows={2}
                                    value={form.rules}
                                    onChange={(e) => setForm({ ...form, rules: e.target.value })}
                                    placeholder="Guidelines for members..."
                                    className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm"
                                />
                            </div>
                        </div>
                        <div className="flex justify-end">
                            <button
                                type="submit"
                                disabled={creating}
                                className="rounded-full bg-blue-700 px-6 py-2 text-sm font-semibold text-white hover:bg-blue-800 disabled:opacity-50"
                            >
                                {creating ? 'Creating…' : 'Create Community'}
                            </button>
                        </div>
                    </form>
                )}

                {/* Filters */}
                <div className={`${cardSurface} flex flex-wrap items-center gap-3 p-4`}>
                    <div className="relative min-w-[200px] flex-1">
                        <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
                        <input
                            value={search}
                            onChange={(e) => setSearch(e.target.value)}
                            placeholder="Search communities..."
                            className="w-full rounded-xl border border-slate-200 bg-white py-2 pl-9 pr-3 text-sm"
                        />
                    </div>
                    <select
                        value={category}
                        onChange={(e) => setCategory(e.target.value)}
                        className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm"
                    >
                        {CATEGORIES.map((c) => (
                            <option key={c.value} value={c.value}>
                                {c.label}
                            </option>
                        ))}
                    </select>
                    <input
                        value={locationFilter}
                        onChange={(e) => setLocationFilter(e.target.value)}
                        placeholder="Filter by location..."
                        className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm"
                    />
                    <label className="inline-flex cursor-pointer items-center gap-2 text-sm text-slate-700">
                        <input
                            type="checkbox"
                            checked={mineOnly}
                            onChange={(e) => setMineOnly(e.target.checked)}
                            className="rounded"
                        />
                        My groups only
                    </label>
                </div>

                {/* Group Grid */}
                {loading ? (
                    <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                        {[0, 1, 2].map((i) => (
                            <div key={i} className={`${cardSurface} h-48 animate-pulse p-6`} />
                        ))}
                    </div>
                ) : groups.length === 0 ? (
                    <div className={`${cardSurface} p-12 text-center`}>
                        <Users className="mx-auto h-9 w-9 text-blue-400" />
                        <h2 className="mt-3 font-serif text-2xl text-blue-950">No communities found</h2>
                        <p className="mt-1 text-sm text-slate-600">
                            Start the first community group in your area to collaborate on local issues.
                        </p>
                    </div>
                ) : (
                    <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
                        {groups.map((g) => (
                            <div
                                key={g.id}
                                className={`${cardSurface} flex flex-col justify-between p-6 transition-all hover:-translate-y-0.5`}
                            >
                                <div>
                                    <div className="flex items-center justify-between gap-2 text-xs">
                                        <span className="rounded-full bg-blue-50 px-2.5 py-0.5 font-medium capitalize text-blue-800">
                                            {g.category.replace(/_/g, ' ')}
                                        </span>
                                        {g.verification_status === 'verified' ? (
                                            <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-0.5 font-medium text-emerald-700">
                                                <BadgeCheck className="h-3.5 w-3.5" /> Verified
                                            </span>
                                        ) : (
                                            <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-slate-600">
                                                Unverified
                                            </span>
                                        )}
                                    </div>
                                    <Link to={`/groups/${g.id}`}>
                                        <h3 className="mt-3 font-serif text-2xl text-blue-950 hover:text-blue-700">
                                            {g.name}
                                        </h3>
                                    </Link>
                                    {g.description && (
                                        <p className="mt-2 line-clamp-2 text-sm text-slate-600">{g.description}</p>
                                    )}
                                </div>

                                <div className="mt-5 flex items-center justify-between border-t border-blue-50 pt-4 text-xs text-slate-600">
                                    <div className="flex items-center gap-3">
                                        <span className="inline-flex items-center gap-1">
                                            <Users className="h-3.5 w-3.5 text-blue-600" />
                                            {g.member_count} members
                                        </span>
                                        {g.location && (
                                            <span className="inline-flex items-center gap-1">
                                                <MapPin className="h-3.5 w-3.5 text-blue-600" />
                                                {g.location}
                                            </span>
                                        )}
                                    </div>
                                    <div className="flex items-center gap-2">
                                        {joinedGroupIds.has(g.id) ? (
                                            <span className="rounded-full bg-emerald-100 px-3 py-1 font-semibold text-emerald-800">
                                                Joined
                                            </span>
                                        ) : (
                                            <button
                                                type="button"
                                                onClick={() => handleJoin(g.id)}
                                                className="rounded-full bg-yellow-400 px-3 py-1 font-semibold text-slate-900 hover:bg-yellow-300"
                                            >
                                                {g.visibility === 'public' ? 'Join' : 'Request'}
                                            </button>
                                        )}
                                        <Link
                                            to={`/groups/${g.id}`}
                                            className="rounded-full border border-blue-200 px-3 py-1 font-medium text-blue-800 hover:bg-blue-50"
                                        >
                                            Open
                                        </Link>
                                    </div>
                                </div>
                            </div>
                        ))}
                    </div>
                )}

                {!loading && (page > 1 || groups.length === PAGE_SIZE) && (
                    <div className="flex items-center justify-center gap-3 pt-2">
                        <button
                            type="button"
                            disabled={page === 1}
                            onClick={() => setPage((p) => Math.max(1, p - 1))}
                            className="rounded-full border border-blue-200 bg-white px-4 py-1.5 text-xs font-medium text-blue-900 disabled:opacity-40"
                        >
                            Previous
                        </button>
                        <span className="text-xs font-medium text-slate-600">Page {page}</span>
                        <button
                            type="button"
                            disabled={groups.length < PAGE_SIZE}
                            onClick={() => setPage((p) => p + 1)}
                            className="rounded-full border border-blue-200 bg-white px-4 py-1.5 text-xs font-medium text-blue-900 disabled:opacity-40"
                        >
                            Next
                        </button>
                    </div>
                )}
            </div>
        </div>
    );
}

