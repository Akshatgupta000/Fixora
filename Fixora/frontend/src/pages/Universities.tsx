import { useEffect, useState, useCallback } from 'react';
import api from '@/services/api';
import { useAuthStore } from '@/store/auth';
import {
    Organization,
    AISHEUniversity,
    AISHECollege,
    AISHEStats,
    PaginatedUniversities,
    PaginatedColleges,
} from '@/types/civic';
import { toast } from 'sonner';
import {
    GraduationCap,
    Building2,
    FlaskConical,
    Plus,
    Sparkles,
    Search,
    ChevronLeft,
    ChevronRight,
    AlertCircle,
    RefreshCw,
    BookOpen,
    School,
} from 'lucide-react';
import { useDebounce } from '@/hooks/useDebounce';

// ─── helpers ────────────────────────────────────────────────────────────────

type TabId = 'partners' | 'universities' | 'colleges';

const PAGE_SIZE = 20;

function statusBadgeClasses(status: string): string {
    switch (status) {
        case 'MATCHED':
            return 'bg-green-100 text-green-800';
        case 'MISSING_PARENT_CODE':
            return 'bg-orange-100 text-orange-800';
        case 'INVALID_PARENT_CODE':
        case 'UNIVERSITY_NOT_FOUND':
            return 'bg-red-100 text-red-800';
        case 'UNIVERSITY_NAME_MISMATCH':
            return 'bg-yellow-100 text-yellow-800';
        case 'NEEDS_REVIEW':
        default:
            return 'bg-gray-100 text-gray-700';
    }
}

// ─── Spinner / Empty / Error shared widgets ──────────────────────────────────

function Spinner() {
    return (
        <div className="flex justify-center py-16">
            <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary" />
        </div>
    );
}

function EmptyState({ message }: { message: string }) {
    return (
        <div className="bg-card border rounded-xl p-10 text-center text-muted-foreground flex flex-col items-center gap-3">
            <BookOpen className="h-10 w-10 opacity-30" />
            <p className="text-sm">{message}</p>
        </div>
    );
}

function ErrorState({ onRetry }: { onRetry: () => void }) {
    return (
        <div className="bg-card border border-red-200 rounded-xl p-10 text-center flex flex-col items-center gap-3 text-red-600">
            <AlertCircle className="h-8 w-8" />
            <p className="text-sm font-medium">Failed to load data.</p>
            <button
                onClick={onRetry}
                className="flex items-center gap-1.5 text-sm border border-red-300 px-3 py-1.5 rounded-md hover:bg-red-50"
            >
                <RefreshCw className="h-4 w-4" /> Retry
            </button>
        </div>
    );
}

// ─── Pagination controls ─────────────────────────────────────────────────────

function Pagination({
    page,
    total,
    pageSize,
    onChange,
}: {
    page: number;
    total: number;
    pageSize: number;
    onChange: (p: number) => void;
}) {
    const totalPages = Math.max(1, Math.ceil(total / pageSize));
    if (totalPages <= 1) return null;

    // show at most 7 page numbers
    const range: (number | '...')[] = [];
    if (totalPages <= 7) {
        for (let i = 1; i <= totalPages; i++) range.push(i);
    } else {
        range.push(1);
        if (page > 3) range.push('...');
        for (let i = Math.max(2, page - 1); i <= Math.min(totalPages - 1, page + 1); i++) range.push(i);
        if (page < totalPages - 2) range.push('...');
        range.push(totalPages);
    }

    return (
        <div className="flex items-center justify-center gap-1 mt-6">
            <button
                disabled={page === 1}
                onClick={() => onChange(page - 1)}
                className="p-1.5 rounded hover:bg-muted disabled:opacity-40"
            >
                <ChevronLeft className="h-4 w-4" />
            </button>
            {range.map((r, i) =>
                r === '...' ? (
                    <span key={`ellipsis-${i}`} className="px-2 text-muted-foreground text-sm">…</span>
                ) : (
                    <button
                        key={r}
                        onClick={() => onChange(r as number)}
                        className={`w-8 h-8 text-sm rounded ${
                            r === page ? 'bg-primary text-primary-foreground font-semibold' : 'hover:bg-muted'
                        }`}
                    >
                        {r}
                    </button>
                )
            )}
            <button
                disabled={page === totalPages}
                onClick={() => onChange(page + 1)}
                className="p-1.5 rounded hover:bg-muted disabled:opacity-40"
            >
                <ChevronRight className="h-4 w-4" />
            </button>
        </div>
    );
}

// ─── Tab 1: Partner Organizations (existing UI) ───────────────────────────────

function PartnerOrgsTab() {
    const { user } = useAuthStore();
    const isOfficer = user?.role === 'admin' || user?.role === 'government_officer';
    const [orgs, setOrgs] = useState<Organization[]>([]);
    const [loading, setLoading] = useState(true);
    const [showForm, setShowForm] = useState(false);
    const [form, setForm] = useState({
        name: '',
        org_type: 'university',
        district: 'Downtown',
        description: '',
        areas_of_expertise: '',
    });

    const loadOrgs = useCallback(() => {
        setLoading(true);
        api.get('/api/v1/organizations')
            .then((r) => setOrgs(r.data))
            .catch(() => toast.error('Failed to load organizations'))
            .finally(() => setLoading(false));
    }, []);

    useEffect(() => {
        loadOrgs();
    }, [loadOrgs]);

    const handleSeed = async () => {
        try {
            const { data } = await api.post('/api/v1/organizations/seed-examples');
            toast.success(data.message);
            loadOrgs();
        } catch {
            toast.error('Failed to seed sample organizations');
        }
    };

    const handleCreate = async (e: React.FormEvent) => {
        e.preventDefault();
        try {
            await api.post('/api/v1/organizations', {
                ...form,
                areas_of_expertise: form.areas_of_expertise.split(',').map((s) => s.trim()).filter(Boolean),
            });
            toast.success('Organization registered');
            setShowForm(false);
            setForm({ name: '', org_type: 'university', district: 'Downtown', description: '', areas_of_expertise: '' });
            loadOrgs();
        } catch {
            toast.error('Failed to register organization');
        }
    };

    return (
        <div className="space-y-6">
            <div className="flex flex-wrap items-center justify-between gap-4">
                <p className="text-sm text-muted-foreground">
                    Academic departments, faculty expertise, research labs, and industry capabilities connected to civic challenges.
                </p>
                <div className="flex gap-2">
                    {isOfficer && (
                        <button
                            onClick={handleSeed}
                            className="flex items-center gap-1.5 border px-3 py-2 rounded-md text-sm hover:bg-muted"
                        >
                            <Sparkles className="h-4 w-4" /> Seed Sample Institutions
                        </button>
                    )}
                    <button
                        onClick={() => setShowForm(!showForm)}
                        className="flex items-center gap-1.5 bg-primary text-primary-foreground px-4 py-2 rounded-md text-sm font-medium hover:bg-primary/90"
                    >
                        <Plus className="h-4 w-4" /> Register Partner
                    </button>
                </div>
            </div>

            {showForm && (
                <form onSubmit={handleCreate} className="bg-card border rounded-xl p-6 space-y-4">
                    <h2 className="font-semibold">Register University or Industry Partner</h2>
                    <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                        <input
                            required
                            placeholder="Organization name"
                            value={form.name}
                            onChange={(e) => setForm({ ...form, name: e.target.value })}
                            className="border rounded-md px-3 py-2 text-sm bg-background"
                        />
                        <select
                            value={form.org_type}
                            onChange={(e) => setForm({ ...form, org_type: e.target.value })}
                            className="border rounded-md px-3 py-2 text-sm bg-background"
                        >
                            <option value="university">University</option>
                            <option value="industry_company">Industry Company</option>
                            <option value="startup">Startup</option>
                            <option value="csr_org">CSR Organization</option>
                        </select>
                        <input
                            placeholder="District"
                            value={form.district}
                            onChange={(e) => setForm({ ...form, district: e.target.value })}
                            className="border rounded-md px-3 py-2 text-sm bg-background"
                        />
                    </div>
                    <input
                        placeholder="Expertise areas (comma-separated, e.g. Water Quality, IoT, Public Works)"
                        value={form.areas_of_expertise}
                        onChange={(e) => setForm({ ...form, areas_of_expertise: e.target.value })}
                        className="w-full border rounded-md px-3 py-2 text-sm bg-background"
                    />
                    <textarea
                        placeholder="Description & capabilities"
                        value={form.description}
                        onChange={(e) => setForm({ ...form, description: e.target.value })}
                        className="w-full border rounded-md px-3 py-2 text-sm bg-background"
                        rows={2}
                    />
                    <div className="flex gap-2">
                        <button type="submit" className="bg-primary text-primary-foreground px-4 py-2 rounded-md text-sm font-medium">
                            Save
                        </button>
                        <button type="button" onClick={() => setShowForm(false)} className="border px-4 py-2 rounded-md text-sm">
                            Cancel
                        </button>
                    </div>
                </form>
            )}

            {loading ? (
                <Spinner />
            ) : orgs.length === 0 ? (
                <div className="bg-card border rounded-xl p-10 text-center text-muted-foreground">
                    No partner organizations registered yet.
                </div>
            ) : (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    {orgs.map((org) => (
                        <div key={org.id} className="bg-card border rounded-xl p-6 space-y-3">
                            <div className="flex items-start justify-between gap-2">
                                <div className="flex items-center gap-2">
                                    {org.org_type === 'university' ? (
                                        <GraduationCap className="h-5 w-5 text-blue-600" />
                                    ) : (
                                        <Building2 className="h-5 w-5 text-purple-600" />
                                    )}
                                    <div>
                                        <h3 className="font-semibold">{org.name}</h3>
                                        <p className="text-xs text-muted-foreground capitalize">
                                            {org.org_type.replace('_', ' ')} · {org.district}
                                        </p>
                                    </div>
                                </div>
                                <div className="flex items-center gap-1.5">
                                    {org.is_sample_data && (
                                        <span className="text-[11px] px-2 py-0.5 rounded-full bg-amber-100 text-amber-800">
                                            Dev Sample
                                        </span>
                                    )}
                                    <span className="text-xs px-2 py-0.5 rounded-full bg-green-100 text-green-800 capitalize">
                                        {org.verified_status}
                                    </span>
                                </div>
                            </div>

                            {org.description && <p className="text-sm text-muted-foreground">{org.description}</p>}

                            {org.areas_of_expertise && org.areas_of_expertise.length > 0 && (
                                <div className="flex flex-wrap gap-1.5">
                                    {org.areas_of_expertise.map((area) => (
                                        <span key={area} className="text-xs px-2 py-0.5 rounded bg-muted">
                                            {area}
                                        </span>
                                    ))}
                                </div>
                            )}

                            {org.departments.length > 0 && (
                                <div className="text-xs text-muted-foreground">
                                    <strong>Departments:</strong> {org.departments.map((d) => d.name).join(', ')}
                                </div>
                            )}
                            {org.faculty_profiles.length > 0 && (
                                <div className="text-xs text-muted-foreground">
                                    <strong>Faculty:</strong>{' '}
                                    {org.faculty_profiles.map((f) => `${f.name} (${f.designation})`).join(', ')}
                                </div>
                            )}
                            {org.laboratories.length > 0 && (
                                <div className="text-xs text-muted-foreground flex items-center gap-1">
                                    <FlaskConical className="h-3.5 w-3.5" />
                                    <span>
                                        <strong>Labs:</strong> {org.laboratories.map((l) => l.name).join(', ')}
                                    </span>
                                </div>
                            )}
                        </div>
                    ))}
                </div>
            )}
        </div>
    );
}

// ─── Tab 2: AISHE University Directory ───────────────────────────────────────

function AISHEUniversitiesTab() {
    const [stats, setStats] = useState<AISHEStats | null>(null);
    const [data, setData] = useState<PaginatedUniversities | null>(null);
    const [loading, setLoading] = useState(true);
    const [statsLoading, setStatsLoading] = useState(true);
    const [error, setError] = useState(false);

    const [search, setSearch] = useState('');
    const [stateFilter, setStateFilter] = useState('');
    const [typeFilter, setTypeFilter] = useState('');
    const [page, setPage] = useState(1);

    const debouncedSearch = useDebounce(search, 400);

    // unique states derived from current result set
    const [knownStates, setKnownStates] = useState<string[]>([]);
    const [knownTypes, setKnownTypes] = useState<string[]>([]);

    const loadStats = useCallback(() => {
        setStatsLoading(true);
        api.get<AISHEStats>('/api/v1/aishe/stats')
            .then((r) => setStats(r.data))
            .catch(() => setStats(null))
            .finally(() => setStatsLoading(false));
    }, []);

    const loadData = useCallback(() => {
        setLoading(true);
        setError(false);
        const params: Record<string, string | number> = {
            page,
            page_size: PAGE_SIZE,
        };
        if (debouncedSearch) params.search = debouncedSearch;
        if (stateFilter) params.state = stateFilter;
        if (typeFilter) params.university_type = typeFilter;

        api.get<PaginatedUniversities>('/api/v1/aishe/universities', { params })
            .then((r) => {
                setData(r.data);
                // accumulate unique states & types
                setKnownStates((prev) => {
                    const set = new Set(prev);
                    r.data.items.forEach((u) => { if (u.state) set.add(u.state); });
                    return Array.from(set).sort();
                });
                setKnownTypes((prev) => {
                    const set = new Set(prev);
                    r.data.items.forEach((u) => { if (u.university_type) set.add(u.university_type); });
                    return Array.from(set).sort();
                });
            })
            .catch(() => setError(true))
            .finally(() => setLoading(false));
    }, [page, debouncedSearch, stateFilter, typeFilter]);

    useEffect(() => { loadStats(); }, [loadStats]);
    useEffect(() => { setPage(1); }, [debouncedSearch, stateFilter, typeFilter]);
    useEffect(() => { loadData(); }, [loadData]);

    return (
        <div className="space-y-6">
            {/* Stats bar */}
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                {[
                    { label: 'Universities', value: stats?.total_universities, icon: GraduationCap, color: 'text-blue-600' },
                    { label: 'Colleges', value: stats?.total_colleges, icon: School, color: 'text-purple-600' },
                    { label: 'States Covered', value: stats?.states_covered, icon: Building2, color: 'text-green-600' },
                    { label: 'Unmatched Colleges', value: stats?.unmatched_colleges, icon: AlertCircle, color: 'text-orange-500' },
                ].map(({ label, value, icon: Icon, color }) => (
                    <div key={label} className="bg-card border rounded-xl p-4 flex items-center gap-3">
                        <Icon className={`h-7 w-7 ${color} flex-shrink-0`} />
                        <div>
                            <p className="text-xs text-muted-foreground">{label}</p>
                            <p className="text-xl font-bold">
                                {statsLoading ? (
                                    <span className="inline-block h-5 w-12 rounded bg-muted animate-pulse" />
                                ) : (
                                    (value ?? '—').toLocaleString()
                                )}
                            </p>
                        </div>
                    </div>
                ))}
            </div>

            {/* Search & Filters */}
            <div className="flex flex-wrap gap-3">
                <div className="relative flex-1 min-w-[200px]">
                    <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
                    <input
                        type="text"
                        placeholder="Search universities…"
                        value={search}
                        onChange={(e) => setSearch(e.target.value)}
                        className="w-full border rounded-md pl-9 pr-3 py-2 text-sm bg-background"
                    />
                </div>
                <select
                    value={stateFilter}
                    onChange={(e) => setStateFilter(e.target.value)}
                    className="border rounded-md px-3 py-2 text-sm bg-background min-w-[160px]"
                >
                    <option value="">All States</option>
                    {knownStates.map((s) => <option key={s} value={s}>{s}</option>)}
                </select>
                <select
                    value={typeFilter}
                    onChange={(e) => setTypeFilter(e.target.value)}
                    className="border rounded-md px-3 py-2 text-sm bg-background min-w-[180px]"
                >
                    <option value="">All Types</option>
                    {knownTypes.map((t) => <option key={t} value={t}>{t}</option>)}
                </select>
            </div>

            {/* Content */}
            {loading ? (
                <Spinner />
            ) : error ? (
                <ErrorState onRetry={loadData} />
            ) : !data || data.items.length === 0 ? (
                <EmptyState message="No data available yet — import AISHE dataset first." />
            ) : (
                <>
                    <p className="text-xs text-muted-foreground">
                        Showing {(page - 1) * PAGE_SIZE + 1}–{Math.min(page * PAGE_SIZE, data.total)} of {data.total.toLocaleString()} universities
                    </p>
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                        {data.items.map((u) => (
                            <div key={u.id} className="bg-card border rounded-xl p-5 space-y-2 hover:shadow-sm transition-shadow">
                                <div className="flex items-start justify-between gap-2">
                                    <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-blue-50 text-blue-700 border border-blue-200 flex-shrink-0">
                                        {u.aishe_code}
                                    </span>
                                    {u.university_type && (
                                        <span className="text-[11px] px-2 py-0.5 rounded-full bg-purple-100 text-purple-800 capitalize">
                                            {u.university_type}
                                        </span>
                                    )}
                                </div>
                                <h3 className="font-semibold text-sm leading-snug">{u.name}</h3>
                                <div className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-muted-foreground">
                                    {u.state && <span>{u.state}</span>}
                                    {u.district && <span>· {u.district}</span>}
                                    {u.establishment_year && (
                                        <span className="ml-auto text-xs text-muted-foreground">Est. {u.establishment_year}</span>
                                    )}
                                </div>
                            </div>
                        ))}
                    </div>
                    <Pagination page={page} total={data.total} pageSize={PAGE_SIZE} onChange={setPage} />
                </>
            )}
        </div>
    );
}

// ─── Tab 3: AISHE College Directory ──────────────────────────────────────────

function AISHECollegesTab() {
    const [data, setData] = useState<PaginatedColleges | null>(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(false);

    const [search, setSearch] = useState('');
    const [stateFilter, setStateFilter] = useState('');
    const [statusFilter, setStatusFilter] = useState('');
    const [page, setPage] = useState(1);

    const debouncedSearch = useDebounce(search, 400);

    const [knownStates, setKnownStates] = useState<string[]>([]);

    const loadData = useCallback(() => {
        setLoading(true);
        setError(false);
        const params: Record<string, string | number> = {
            page,
            page_size: PAGE_SIZE,
        };
        if (debouncedSearch) params.search = debouncedSearch;
        if (stateFilter) params.state = stateFilter;
        if (statusFilter) params.parent_relationship_status = statusFilter;

        api.get<PaginatedColleges>('/api/v1/aishe/colleges', { params })
            .then((r) => {
                setData(r.data);
                setKnownStates((prev) => {
                    const set = new Set(prev);
                    r.data.items.forEach((c) => { if (c.state) set.add(c.state); });
                    return Array.from(set).sort();
                });
            })
            .catch(() => setError(true))
            .finally(() => setLoading(false));
    }, [page, debouncedSearch, stateFilter, statusFilter]);

    useEffect(() => { setPage(1); }, [debouncedSearch, stateFilter, statusFilter]);
    useEffect(() => { loadData(); }, [loadData]);

    const RELATIONSHIP_STATUSES = [
        { value: 'MATCHED', label: 'Matched' },
        { value: 'MISSING_PARENT_CODE', label: 'Missing Parent Code' },
        { value: 'INVALID_PARENT_CODE', label: 'Invalid Parent Code' },
        { value: 'UNIVERSITY_NOT_FOUND', label: 'University Not Found' },
        { value: 'UNIVERSITY_NAME_MISMATCH', label: 'Name Mismatch' },
        { value: 'NEEDS_REVIEW', label: 'Needs Review' },
    ];

    return (
        <div className="space-y-6">
            {/* Search & Filters */}
            <div className="flex flex-wrap gap-3">
                <div className="relative flex-1 min-w-[200px]">
                    <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
                    <input
                        type="text"
                        placeholder="Search colleges…"
                        value={search}
                        onChange={(e) => setSearch(e.target.value)}
                        className="w-full border rounded-md pl-9 pr-3 py-2 text-sm bg-background"
                    />
                </div>
                <select
                    value={stateFilter}
                    onChange={(e) => setStateFilter(e.target.value)}
                    className="border rounded-md px-3 py-2 text-sm bg-background min-w-[160px]"
                >
                    <option value="">All States</option>
                    {knownStates.map((s) => <option key={s} value={s}>{s}</option>)}
                </select>
                <select
                    value={statusFilter}
                    onChange={(e) => setStatusFilter(e.target.value)}
                    className="border rounded-md px-3 py-2 text-sm bg-background min-w-[200px]"
                >
                    <option value="">All Statuses</option>
                    {RELATIONSHIP_STATUSES.map(({ value, label }) => (
                        <option key={value} value={value}>{label}</option>
                    ))}
                </select>
            </div>

            {/* Content */}
            {loading ? (
                <Spinner />
            ) : error ? (
                <ErrorState onRetry={loadData} />
            ) : !data || data.items.length === 0 ? (
                <EmptyState message="No data available yet — import AISHE dataset first." />
            ) : (
                <>
                    <p className="text-xs text-muted-foreground">
                        Showing {(page - 1) * PAGE_SIZE + 1}–{Math.min(page * PAGE_SIZE, data.total)} of {data.total.toLocaleString()} colleges
                    </p>
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                        {data.items.map((c) => (
                            <div key={c.id} className="bg-card border rounded-xl p-5 space-y-2 hover:shadow-sm transition-shadow">
                                <div className="flex items-start justify-between gap-2">
                                    <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-indigo-50 text-indigo-700 border border-indigo-200 flex-shrink-0">
                                        {c.aishe_code}
                                    </span>
                                    <span className={`text-[11px] px-2 py-0.5 rounded-full font-medium ${statusBadgeClasses(c.parent_relationship_status)}`}>
                                        {c.parent_relationship_status.replace(/_/g, ' ')}
                                    </span>
                                </div>
                                <h3 className="font-semibold text-sm leading-snug">{c.name}</h3>
                                <div className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-muted-foreground">
                                    {c.state && <span>{c.state}</span>}
                                    {c.district && <span>· {c.district}</span>}
                                    {c.management && (
                                        <span className="text-xs px-2 py-0.5 rounded bg-muted ml-auto">{c.management}</span>
                                    )}
                                </div>
                                {c.reported_university_name && (
                                    <p className="text-xs text-muted-foreground truncate">
                                        <span className="font-medium">Parent:</span> {c.reported_university_name}
                                    </p>
                                )}
                            </div>
                        ))}
                    </div>
                    <Pagination page={page} total={data.total} pageSize={PAGE_SIZE} onChange={setPage} />
                </>
            )}
        </div>
    );
}

// ─── Root page ───────────────────────────────────────────────────────────────

const TABS: { id: TabId; label: string; icon: React.ElementType }[] = [
    { id: 'partners', label: 'Partner Organizations', icon: Building2 },
    { id: 'universities', label: 'AISHE Universities', icon: GraduationCap },
    { id: 'colleges', label: 'AISHE Colleges', icon: School },
];

export default function UniversitiesPage() {
    const [activeTab, setActiveTab] = useState<TabId>('partners');

    return (
        <div className="p-8 space-y-6">
            {/* Page header */}
            <div>
                <h1 className="text-2xl font-bold flex items-center gap-2">
                    <GraduationCap className="h-6 w-6 text-primary" />
                    Universities &amp; Industry Partners
                </h1>
                <p className="text-sm text-muted-foreground mt-1">
                    Partner organizations, AISHE university directory, and affiliated college data.
                </p>
            </div>

            {/* Tab bar */}
            <div className="border-b flex gap-0">
                {TABS.map(({ id, label, icon: Icon }) => (
                    <button
                        key={id}
                        onClick={() => setActiveTab(id)}
                        className={`flex items-center gap-1.5 px-4 py-2.5 text-sm font-medium border-b-2 transition-colors -mb-px ${
                            activeTab === id
                                ? 'border-primary text-primary'
                                : 'border-transparent text-muted-foreground hover:text-foreground hover:border-muted-foreground/40'
                        }`}
                    >
                        <Icon className="h-4 w-4" />
                        {label}
                    </button>
                ))}
            </div>

            {/* Tab content */}
            {activeTab === 'partners' && <PartnerOrgsTab />}
            {activeTab === 'universities' && <AISHEUniversitiesTab />}
            {activeTab === 'colleges' && <AISHECollegesTab />}
        </div>
    );
}
