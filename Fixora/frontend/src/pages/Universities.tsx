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
    Trash2,
    CheckCircle2,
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

// ─── Tab 1: Partner Organizations ─────────────────────────────────────────────

type PartnerOrgType = 'university' | 'industry_company' | 'startup' | 'csr_org';

interface DeptDraft {
    name: string;
    code: string;
    head_of_department: string;
}

interface FacultyDraft {
    name: string;
    designation: string;
    expertise_areas: string;
}

interface LabDraft {
    name: string;
    code: string;
    capabilities: string;
}

interface PartnerFormState {
    org_type: PartnerOrgType;
    name: string;
    aishe_code: string;
    aishe_university_id: number | null;
    state: string;
    district: string;
    city: string;
    website: string;
    description: string;
    areas_of_expertise: string;
    // University nested drafts
    departments: DeptDraft[];
    faculty_profiles: FacultyDraft[];
    laboratories: LabDraft[];
    // Industry / Startup / CSR fields
    sector_or_domain: string;
    startup_stage: string;
    technologies_or_products: string;
    services_capabilities: string;
    collaboration_interests: string;
    funding_support_details: string;
    mentorship_available: boolean;
    funding_available: boolean;
    equipment_available: boolean;
    api_access_available: boolean;
    deployment_support: boolean;
}

const INITIAL_PARTNER_FORM: PartnerFormState = {
    org_type: 'university',
    name: '',
    aishe_code: '',
    aishe_university_id: null,
    state: '',
    district: '',
    city: '',
    website: '',
    description: '',
    areas_of_expertise: '',
    departments: [],
    faculty_profiles: [],
    laboratories: [],
    sector_or_domain: '',
    startup_stage: 'Seed',
    technologies_or_products: '',
    services_capabilities: '',
    collaboration_interests: '',
    funding_support_details: '',
    mentorship_available: true,
    funding_available: false,
    equipment_available: false,
    api_access_available: false,
    deployment_support: true,
};

function splitCsv(raw: string): string[] {
    return raw
        .split(',')
        .map((s) => s.trim())
        .filter(Boolean);
}

function PartnerOrgsTab() {
    const { user } = useAuthStore();
    const isOfficer = user?.role === 'admin' || user?.role === 'government_officer';
    const [orgs, setOrgs] = useState<Organization[]>([]);
    const [loading, setLoading] = useState(true);
    const [showForm, setShowForm] = useState(false);
    const [submitting, setSubmitting] = useState(false);
    const [formError, setFormError] = useState<string | null>(null);
    const [form, setForm] = useState<PartnerFormState>(INITIAL_PARTNER_FORM);

    // AISHE University quick-search for prefilling
    const [aisheQuery, setAisheQuery] = useState('');
    const debouncedAisheQuery = useDebounce(aisheQuery, 350);
    const [aisheResults, setAisheResults] = useState<AISHEUniversity[]>([]);
    const [aisheSearching, setAisheSearching] = useState(false);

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

    useEffect(() => {
        if (form.org_type !== 'university' || debouncedAisheQuery.trim().length < 2) {
            setAisheResults([]);
            return;
        }
        setAisheSearching(true);
        api.get<PaginatedUniversities>('/api/v1/aishe/universities', {
            params: { search: debouncedAisheQuery.trim(), page: 1, page_size: 8 },
        })
            .then((r) => setAisheResults(r.data.items))
            .catch(() => setAisheResults([]))
            .finally(() => setAisheSearching(false));
    }, [debouncedAisheQuery, form.org_type]);

    const handleSelectAisheUni = (uni: AISHEUniversity) => {
        setForm((prev) => ({
            ...prev,
            name: uni.name,
            aishe_code: uni.aishe_code,
            aishe_university_id: uni.id,
            state: uni.state ?? prev.state,
            district: uni.district ?? prev.district,
            website: uni.website ?? prev.website,
        }));
        setAisheQuery('');
        setAisheResults([]);
        toast.success(`Prefilled from AISHE (${uni.aishe_code})`);
    };

    const handleOrgTypeChange = (nextType: PartnerOrgType) => {
        setFormError(null);
        setForm((prev) => ({
            ...INITIAL_PARTNER_FORM,
            org_type: nextType,
            name: prev.name,
            state: prev.state,
            district: prev.district,
            city: prev.city,
            description: prev.description,
            funding_available: nextType === 'csr_org',
            mentorship_available: nextType !== 'csr_org',
        }));
    };

    const handleSeed = async () => {
        try {
            const { data } = await api.post('/api/v1/organizations/seed-examples');
            toast.success(data.message);
            loadOrgs();
        } catch {
            toast.error('Failed to seed sample organizations');
        }
    };

    const validateForm = (): string | null => {
        if (form.name.trim().length < 2) return 'Organization name must be at least 2 characters.';
        if (!form.state.trim()) return 'State is required.';
        if (!form.district.trim()) return 'District is required.';
        if (form.org_type === 'industry_company' && !form.sector_or_domain.trim()) {
            return 'Industry sector is required for Industry Company registration.';
        }
        if (form.org_type === 'startup') {
            if (!form.sector_or_domain.trim()) return 'Industry / domain is required for Startup registration.';
            if (!form.startup_stage.trim()) return 'Startup stage is required.';
        }
        if (form.org_type === 'csr_org' && !form.sector_or_domain.trim()) {
            return 'CSR focus areas are required for CSR Organization registration.';
        }
        for (const d of form.departments) {
            if (!d.name.trim() || !d.code.trim()) return 'Each academic department requires both a name and a code.';
        }
        for (const f of form.faculty_profiles) {
            if (!f.name.trim()) return 'Each faculty entry requires a name.';
        }
        for (const l of form.laboratories) {
            if (!l.name.trim() || !l.code.trim()) return 'Each research laboratory requires both a name and a code.';
        }
        return null;
    };

    const handleCreate = async (e: React.FormEvent) => {
        e.preventDefault();
        setFormError(null);
        const validationMsg = validateForm();
        if (validationMsg) {
            setFormError(validationMsg);
            return;
        }

        const expertiseList = splitCsv(form.areas_of_expertise);
        const domainList = splitCsv(form.sector_or_domain);
        const techList = splitCsv(form.technologies_or_products);

        const payload: Record<string, unknown> = {
            name: form.name.trim(),
            org_type: form.org_type,
            state: form.state.trim(),
            district: form.district.trim(),
            city: form.city.trim() || undefined,
            website: form.website.trim() || undefined,
            description: form.description.trim() || undefined,
            areas_of_expertise:
                expertiseList.length > 0
                    ? expertiseList
                    : form.org_type !== 'university'
                      ? Array.from(new Set([...domainList, ...techList]))
                      : [],
        };

        if (form.org_type === 'university') {
            if (form.aishe_university_id) payload.aishe_university_id = form.aishe_university_id;
            if (form.aishe_code.trim()) payload.aishe_code = form.aishe_code.trim().toUpperCase();
            payload.departments = form.departments.map((d) => ({
                name: d.name.trim(),
                code: d.code.trim(),
                head_of_department: d.head_of_department.trim() || undefined,
            }));
            payload.faculty_profiles = form.faculty_profiles.map((f) => ({
                name: f.name.trim(),
                designation: f.designation.trim() || 'Professor',
                expertise_areas: splitCsv(f.expertise_areas),
            }));
            payload.laboratories = form.laboratories.map((l) => ({
                name: l.name.trim(),
                code: l.code.trim(),
                capabilities: splitCsv(l.capabilities),
            }));
        } else {
            const details: Record<string, unknown> = {
                collaboration_interests: splitCsv(form.collaboration_interests),
            };
            if (form.city.trim()) details.city = form.city.trim();
            if (form.org_type === 'industry_company') {
                details.industry_sector = form.sector_or_domain.trim();
                details.services_capabilities = form.services_capabilities.trim() || undefined;
            } else if (form.org_type === 'startup') {
                details.industry_domain = form.sector_or_domain.trim();
                details.startup_stage = form.startup_stage.trim();
            } else if (form.org_type === 'csr_org') {
                details.csr_focus_areas = domainList;
                details.funding_support_capabilities = form.funding_support_details.trim() || undefined;
            }

            payload.industry_capability = {
                domains: domainList,
                tech_stack: techList,
                mentorship_available: form.mentorship_available,
                funding_available: form.funding_available,
                equipment_available: form.equipment_available,
                api_access_available: form.api_access_available,
                deployment_support: form.deployment_support,
                details,
            };
        }

        setSubmitting(true);
        try {
            await api.post('/api/v1/organizations', payload);
            toast.success('Partner organization registered');
            setShowForm(false);
            setForm(INITIAL_PARTNER_FORM);
            setFormError(null);
            loadOrgs();
        } catch (err: unknown) {
            const detail = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
            const msg = typeof detail === 'string' ? detail : 'Failed to register organization. Please check your inputs and login status.';
            setFormError(msg);
            toast.error(msg);
        } finally {
            setSubmitting(false);
        }
    };

    const nameLabel =
        form.org_type === 'industry_company'
            ? 'Company Name'
            : form.org_type === 'startup'
              ? 'Startup Name'
              : 'Organization Name';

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
                        onClick={() => {
                            setShowForm(!showForm);
                            setFormError(null);
                        }}
                        className="flex items-center gap-1.5 bg-primary text-primary-foreground px-4 py-2 rounded-md text-sm font-medium hover:bg-primary/90"
                    >
                        <Plus className="h-4 w-4" /> Register Partner
                    </button>
                </div>
            </div>

            {showForm && (
                <form onSubmit={handleCreate} className="bg-card border rounded-xl p-6 space-y-5">
                    <div className="flex flex-wrap items-center justify-between gap-3 border-b pb-3">
                        <div>
                            <h2 className="font-semibold">Register University or Industry Partner</h2>
                            <p className="text-xs text-muted-foreground">
                                Select an organization type to display tailored registration fields. Fields marked * are required.
                            </p>
                        </div>
                        <div className="w-full sm:w-64">
                            <label className="block text-xs font-medium mb-1">Organization Type *</label>
                            <select
                                value={form.org_type}
                                onChange={(e) => handleOrgTypeChange(e.target.value as PartnerOrgType)}
                                className="w-full border rounded-md px-3 py-2 text-sm bg-background"
                            >
                                <option value="university">University</option>
                                <option value="industry_company">Industry Company</option>
                                <option value="startup">Startup</option>
                                <option value="csr_org">CSR Organization</option>
                            </select>
                        </div>
                    </div>

                    {formError && (
                        <div className="flex items-center gap-2 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700">
                            <AlertCircle className="h-4 w-4 flex-shrink-0" />
                            <span>{formError}</span>
                        </div>
                    )}

                    {/* University AISHE Prefill */}
                    {form.org_type === 'university' && (
                        <div className="rounded-lg border bg-muted/30 p-4 space-y-3">
                            <div className="flex flex-wrap items-center justify-between gap-2">
                                <label className="text-xs font-semibold">Link & Prefill from AISHE University Directory (Optional)</label>
                                {form.aishe_code && (
                                    <span className="inline-flex items-center gap-1 text-xs px-2 py-0.5 rounded bg-blue-50 text-blue-700 border border-blue-200">
                                        <CheckCircle2 className="h-3 w-3" /> Linked: {form.aishe_code}
                                    </span>
                                )}
                            </div>
                            <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                                <div className="md:col-span-2 relative">
                                    <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
                                    <input
                                        type="text"
                                        placeholder="Search AISHE university by name or code (e.g. U-0496)…"
                                        value={aisheQuery}
                                        onChange={(e) => setAisheQuery(e.target.value)}
                                        className="w-full border rounded-md pl-9 pr-3 py-2 text-sm bg-background"
                                    />
                                    {(aisheSearching || aisheResults.length > 0) && (
                                        <div className="absolute z-20 mt-1 w-full rounded-md border bg-card shadow-lg max-h-56 overflow-y-auto">
                                            {aisheSearching ? (
                                                <div className="p-3 text-xs text-muted-foreground">Searching AISHE directory…</div>
                                            ) : (
                                                aisheResults.map((uni) => (
                                                    <button
                                                        type="button"
                                                        key={uni.id}
                                                        onClick={() => handleSelectAisheUni(uni)}
                                                        className="w-full text-left px-3 py-2 text-xs hover:bg-muted border-b last:border-b-0 flex items-center justify-between gap-2"
                                                    >
                                                        <span className="font-medium truncate">{uni.name}</span>
                                                        <span className="font-mono text-[11px] text-blue-700 flex-shrink-0">
                                                            {uni.aishe_code} · {uni.state}
                                                        </span>
                                                    </button>
                                                ))
                                            )}
                                        </div>
                                    )}
                                </div>
                                <input
                                    placeholder="Or enter AISHE Code (e.g. U-0496)"
                                    value={form.aishe_code}
                                    onChange={(e) =>
                                        setForm({
                                            ...form,
                                            aishe_code: e.target.value.toUpperCase(),
                                            aishe_university_id: null,
                                        })
                                    }
                                    className="border rounded-md px-3 py-2 text-sm bg-background font-mono"
                                />
                            </div>
                        </div>
                    )}

                    {/* Common Core Identity & Location */}
                    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
                        <div className="md:col-span-2">
                            <label className="block text-xs font-medium mb-1">{nameLabel} *</label>
                            <input
                                required
                                placeholder={`Enter ${nameLabel.toLowerCase()}`}
                                value={form.name}
                                onChange={(e) => setForm({ ...form, name: e.target.value })}
                                className="w-full border rounded-md px-3 py-2 text-sm bg-background"
                            />
                        </div>
                        <div>
                            <label className="block text-xs font-medium mb-1">State *</label>
                            <input
                                required
                                placeholder="e.g. Maharashtra"
                                value={form.state}
                                onChange={(e) => setForm({ ...form, state: e.target.value })}
                                className="w-full border rounded-md px-3 py-2 text-sm bg-background"
                            />
                        </div>
                        <div>
                            <label className="block text-xs font-medium mb-1">District *</label>
                            <input
                                required
                                placeholder="e.g. Pune"
                                value={form.district}
                                onChange={(e) => setForm({ ...form, district: e.target.value })}
                                className="w-full border rounded-md px-3 py-2 text-sm bg-background"
                            />
                        </div>
                        <div>
                            <label className="block text-xs font-medium mb-1">City</label>
                            <input
                                placeholder="e.g. Pune"
                                value={form.city}
                                onChange={(e) => setForm({ ...form, city: e.target.value })}
                                className="w-full border rounded-md px-3 py-2 text-sm bg-background"
                            />
                        </div>
                        <div>
                            <label className="block text-xs font-medium mb-1">Website</label>
                            <input
                                placeholder="https://…"
                                value={form.website}
                                onChange={(e) => setForm({ ...form, website: e.target.value })}
                                className="w-full border rounded-md px-3 py-2 text-sm bg-background"
                            />
                        </div>

                        {form.org_type === 'university' && (
                            <div className="md:col-span-2">
                                <label className="block text-xs font-medium mb-1">Expertise Areas (comma-separated)</label>
                                <input
                                    placeholder="e.g. Water Quality, IoT, Urban Mobility"
                                    value={form.areas_of_expertise}
                                    onChange={(e) => setForm({ ...form, areas_of_expertise: e.target.value })}
                                    className="w-full border rounded-md px-3 py-2 text-sm bg-background"
                                />
                            </div>
                        )}

                        {form.org_type === 'industry_company' && (
                            <div className="md:col-span-2">
                                <label className="block text-xs font-medium mb-1">Industry Sector * (comma-separated)</label>
                                <input
                                    required
                                    placeholder="e.g. CleanTech, Smart Infrastructure, Water Management"
                                    value={form.sector_or_domain}
                                    onChange={(e) => setForm({ ...form, sector_or_domain: e.target.value })}
                                    className="w-full border rounded-md px-3 py-2 text-sm bg-background"
                                />
                            </div>
                        )}

                        {form.org_type === 'startup' && (
                            <>
                                <div>
                                    <label className="block text-xs font-medium mb-1">Industry / Domain * (comma-separated)</label>
                                    <input
                                        required
                                        placeholder="e.g. GovTech, Waste Management"
                                        value={form.sector_or_domain}
                                        onChange={(e) => setForm({ ...form, sector_or_domain: e.target.value })}
                                        className="w-full border rounded-md px-3 py-2 text-sm bg-background"
                                    />
                                </div>
                                <div>
                                    <label className="block text-xs font-medium mb-1">Startup Stage *</label>
                                    <select
                                        value={form.startup_stage}
                                        onChange={(e) => setForm({ ...form, startup_stage: e.target.value })}
                                        className="w-full border rounded-md px-3 py-2 text-sm bg-background"
                                    >
                                        <option value="Idea">Idea</option>
                                        <option value="MVP">MVP</option>
                                        <option value="Seed">Seed</option>
                                        <option value="Early Growth">Early Growth</option>
                                        <option value="Scale-up">Scale-up</option>
                                    </select>
                                </div>
                            </>
                        )}

                        {form.org_type === 'csr_org' && (
                            <div className="md:col-span-2">
                                <label className="block text-xs font-medium mb-1">CSR Focus Areas * (comma-separated)</label>
                                <input
                                    required
                                    placeholder="e.g. Rural Sanitation, Public Health, Education"
                                    value={form.sector_or_domain}
                                    onChange={(e) => setForm({ ...form, sector_or_domain: e.target.value })}
                                    className="w-full border rounded-md px-3 py-2 text-sm bg-background"
                                />
                            </div>
                        )}
                    </div>

                    {/* Org-specific detailed fields */}
                    {form.org_type === 'industry_company' && (
                        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                            <div>
                                <label className="block text-xs font-medium mb-1">Technologies & Expertise (comma-separated)</label>
                                <input
                                    placeholder="e.g. SCADA, LoRaWAN, Computer Vision"
                                    value={form.technologies_or_products}
                                    onChange={(e) => setForm({ ...form, technologies_or_products: e.target.value })}
                                    className="w-full border rounded-md px-3 py-2 text-sm bg-background"
                                />
                            </div>
                            <div>
                                <label className="block text-xs font-medium mb-1">Collaboration Interests (comma-separated)</label>
                                <input
                                    placeholder="e.g. Pilot Deployments, Co-R&D, Sensor Sponsorship"
                                    value={form.collaboration_interests}
                                    onChange={(e) => setForm({ ...form, collaboration_interests: e.target.value })}
                                    className="w-full border rounded-md px-3 py-2 text-sm bg-background"
                                />
                            </div>
                            <div className="md:col-span-2">
                                <label className="block text-xs font-medium mb-1">Services & Capabilities</label>
                                <input
                                    placeholder="Describe engineering, field deployment, or testing services"
                                    value={form.services_capabilities}
                                    onChange={(e) => setForm({ ...form, services_capabilities: e.target.value })}
                                    className="w-full border rounded-md px-3 py-2 text-sm bg-background"
                                />
                            </div>
                        </div>
                    )}

                    {form.org_type === 'startup' && (
                        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                            <div>
                                <label className="block text-xs font-medium mb-1">Products & Technologies (comma-separated)</label>
                                <input
                                    placeholder="e.g. Edge AI Cameras, Smart Meters"
                                    value={form.technologies_or_products}
                                    onChange={(e) => setForm({ ...form, technologies_or_products: e.target.value })}
                                    className="w-full border rounded-md px-3 py-2 text-sm bg-background"
                                />
                            </div>
                            <div>
                                <label className="block text-xs font-medium mb-1">Expertise (comma-separated)</label>
                                <input
                                    placeholder="e.g. Rapid Prototyping, GIS Analytics"
                                    value={form.areas_of_expertise}
                                    onChange={(e) => setForm({ ...form, areas_of_expertise: e.target.value })}
                                    className="w-full border rounded-md px-3 py-2 text-sm bg-background"
                                />
                            </div>
                            <div>
                                <label className="block text-xs font-medium mb-1">Collaboration Interests (comma-separated)</label>
                                <input
                                    placeholder="e.g. Civic Pilots, University Lab Access"
                                    value={form.collaboration_interests}
                                    onChange={(e) => setForm({ ...form, collaboration_interests: e.target.value })}
                                    className="w-full border rounded-md px-3 py-2 text-sm bg-background"
                                />
                            </div>
                        </div>
                    )}

                    {form.org_type === 'csr_org' && (
                        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                            <div>
                                <label className="block text-xs font-medium mb-1">Funding or Support Capabilities</label>
                                <input
                                    placeholder="e.g. CSR Grants up to ₹25L, Hardware Procurement"
                                    value={form.funding_support_details}
                                    onChange={(e) => setForm({ ...form, funding_support_details: e.target.value })}
                                    className="w-full border rounded-md px-3 py-2 text-sm bg-background"
                                />
                            </div>
                            <div>
                                <label className="block text-xs font-medium mb-1">Collaboration Interests (comma-separated)</label>
                                <input
                                    placeholder="e.g. District Water Projects, Municipal Innovation"
                                    value={form.collaboration_interests}
                                    onChange={(e) => setForm({ ...form, collaboration_interests: e.target.value })}
                                    className="w-full border rounded-md px-3 py-2 text-sm bg-background"
                                />
                            </div>
                        </div>
                    )}

                    {form.org_type !== 'university' && (
                        <div className="flex flex-wrap gap-4 text-xs pt-1">
                            {[
                                ['mentorship_available', 'Mentorship Available'],
                                ['funding_available', 'Funding Available'],
                                ['equipment_available', 'Equipment Available'],
                                ['api_access_available', 'API / Data Access'],
                                ['deployment_support', 'Deployment Support'],
                            ].map(([key, label]) => (
                                <label key={key} className="inline-flex items-center gap-1.5 cursor-pointer">
                                    <input
                                        type="checkbox"
                                        checked={Boolean(form[key as keyof PartnerFormState])}
                                        onChange={(e) => setForm({ ...form, [key]: e.target.checked })}
                                        className="rounded border-gray-300"
                                    />
                                    <span>{label}</span>
                                </label>
                            ))}
                        </div>
                    )}

                    {/* University Nested Sections: Departments, Faculty, Labs */}
                    {form.org_type === 'university' && (
                        <div className="space-y-4 pt-1">
                            {/* Academic Departments */}
                            <div className="rounded-lg border p-3 space-y-2">
                                <div className="flex items-center justify-between">
                                    <span className="text-xs font-semibold">Academic Departments</span>
                                    <button
                                        type="button"
                                        onClick={() =>
                                            setForm({
                                                ...form,
                                                departments: [...form.departments, { name: '', code: '', head_of_department: '' }],
                                            })
                                        }
                                        className="text-xs text-primary hover:underline flex items-center gap-1"
                                    >
                                        <Plus className="h-3.5 w-3.5" /> Add Department
                                    </button>
                                </div>
                                {form.departments.map((dept, idx) => (
                                    <div key={idx} className="grid grid-cols-1 md:grid-cols-7 gap-2 items-center">
                                        <input
                                            placeholder="Department name *"
                                            value={dept.name}
                                            onChange={(e) => {
                                                const next = [...form.departments];
                                                next[idx] = { ...dept, name: e.target.value };
                                                setForm({ ...form, departments: next });
                                            }}
                                            className="md:col-span-3 border rounded px-2.5 py-1.5 text-xs bg-background"
                                        />
                                        <input
                                            placeholder="Code (e.g. CSE) *"
                                            value={dept.code}
                                            onChange={(e) => {
                                                const next = [...form.departments];
                                                next[idx] = { ...dept, code: e.target.value };
                                                setForm({ ...form, departments: next });
                                            }}
                                            className="md:col-span-1 border rounded px-2.5 py-1.5 text-xs bg-background"
                                        />
                                        <input
                                            placeholder="Head of Department"
                                            value={dept.head_of_department}
                                            onChange={(e) => {
                                                const next = [...form.departments];
                                                next[idx] = { ...dept, head_of_department: e.target.value };
                                                setForm({ ...form, departments: next });
                                            }}
                                            className="md:col-span-2 border rounded px-2.5 py-1.5 text-xs bg-background"
                                        />
                                        <button
                                            type="button"
                                            onClick={() =>
                                                setForm({
                                                    ...form,
                                                    departments: form.departments.filter((_, i) => i !== idx),
                                                })
                                            }
                                            className="text-red-500 hover:text-red-700 justify-self-end p-1"
                                            aria-label="Remove department"
                                        >
                                            <Trash2 className="h-4 w-4" />
                                        </button>
                                    </div>
                                ))}
                            </div>

                            {/* Faculty Expertise */}
                            <div className="rounded-lg border p-3 space-y-2">
                                <div className="flex items-center justify-between">
                                    <span className="text-xs font-semibold">Faculty Expertise</span>
                                    <button
                                        type="button"
                                        onClick={() =>
                                            setForm({
                                                ...form,
                                                faculty_profiles: [
                                                    ...form.faculty_profiles,
                                                    { name: '', designation: 'Professor', expertise_areas: '' },
                                                ],
                                            })
                                        }
                                        className="text-xs text-primary hover:underline flex items-center gap-1"
                                    >
                                        <Plus className="h-3.5 w-3.5" /> Add Faculty
                                    </button>
                                </div>
                                {form.faculty_profiles.map((fac, idx) => (
                                    <div key={idx} className="grid grid-cols-1 md:grid-cols-7 gap-2 items-center">
                                        <input
                                            placeholder="Faculty name *"
                                            value={fac.name}
                                            onChange={(e) => {
                                                const next = [...form.faculty_profiles];
                                                next[idx] = { ...fac, name: e.target.value };
                                                setForm({ ...form, faculty_profiles: next });
                                            }}
                                            className="md:col-span-2 border rounded px-2.5 py-1.5 text-xs bg-background"
                                        />
                                        <input
                                            placeholder="Designation"
                                            value={fac.designation}
                                            onChange={(e) => {
                                                const next = [...form.faculty_profiles];
                                                next[idx] = { ...fac, designation: e.target.value };
                                                setForm({ ...form, faculty_profiles: next });
                                            }}
                                            className="md:col-span-2 border rounded px-2.5 py-1.5 text-xs bg-background"
                                        />
                                        <input
                                            placeholder="Expertise areas (comma-separated)"
                                            value={fac.expertise_areas}
                                            onChange={(e) => {
                                                const next = [...form.faculty_profiles];
                                                next[idx] = { ...fac, expertise_areas: e.target.value };
                                                setForm({ ...form, faculty_profiles: next });
                                            }}
                                            className="md:col-span-2 border rounded px-2.5 py-1.5 text-xs bg-background"
                                        />
                                        <button
                                            type="button"
                                            onClick={() =>
                                                setForm({
                                                    ...form,
                                                    faculty_profiles: form.faculty_profiles.filter((_, i) => i !== idx),
                                                })
                                            }
                                            className="text-red-500 hover:text-red-700 justify-self-end p-1"
                                            aria-label="Remove faculty"
                                        >
                                            <Trash2 className="h-4 w-4" />
                                        </button>
                                    </div>
                                ))}
                            </div>

                            {/* Research Laboratories */}
                            <div className="rounded-lg border p-3 space-y-2">
                                <div className="flex items-center justify-between">
                                    <span className="text-xs font-semibold">Research Laboratories</span>
                                    <button
                                        type="button"
                                        onClick={() =>
                                            setForm({
                                                ...form,
                                                laboratories: [...form.laboratories, { name: '', code: '', capabilities: '' }],
                                            })
                                        }
                                        className="text-xs text-primary hover:underline flex items-center gap-1"
                                    >
                                        <Plus className="h-3.5 w-3.5" /> Add Lab
                                    </button>
                                </div>
                                {form.laboratories.map((lab, idx) => (
                                    <div key={idx} className="grid grid-cols-1 md:grid-cols-7 gap-2 items-center">
                                        <input
                                            placeholder="Lab name *"
                                            value={lab.name}
                                            onChange={(e) => {
                                                const next = [...form.laboratories];
                                                next[idx] = { ...lab, name: e.target.value };
                                                setForm({ ...form, laboratories: next });
                                            }}
                                            className="md:col-span-2 border rounded px-2.5 py-1.5 text-xs bg-background"
                                        />
                                        <input
                                            placeholder="Code (e.g. LAB-01) *"
                                            value={lab.code}
                                            onChange={(e) => {
                                                const next = [...form.laboratories];
                                                next[idx] = { ...lab, code: e.target.value };
                                                setForm({ ...form, laboratories: next });
                                            }}
                                            className="md:col-span-1 border rounded px-2.5 py-1.5 text-xs bg-background"
                                        />
                                        <input
                                            placeholder="Capabilities (comma-separated)"
                                            value={lab.capabilities}
                                            onChange={(e) => {
                                                const next = [...form.laboratories];
                                                next[idx] = { ...lab, capabilities: e.target.value };
                                                setForm({ ...form, laboratories: next });
                                            }}
                                            className="md:col-span-3 border rounded px-2.5 py-1.5 text-xs bg-background"
                                        />
                                        <button
                                            type="button"
                                            onClick={() =>
                                                setForm({
                                                    ...form,
                                                    laboratories: form.laboratories.filter((_, i) => i !== idx),
                                                })
                                            }
                                            className="text-red-500 hover:text-red-700 justify-self-end p-1"
                                            aria-label="Remove lab"
                                        >
                                            <Trash2 className="h-4 w-4" />
                                        </button>
                                    </div>
                                ))}
                            </div>
                        </div>
                    )}

                    <div>
                        <label className="block text-xs font-medium mb-1">Description & Capabilities</label>
                        <textarea
                            placeholder="Describe organizational mission, capabilities, and civic collaboration readiness"
                            value={form.description}
                            onChange={(e) => setForm({ ...form, description: e.target.value })}
                            className="w-full border rounded-md px-3 py-2 text-sm bg-background"
                            rows={3}
                        />
                    </div>

                    <div className="flex gap-2">
                        <button
                            type="submit"
                            disabled={submitting}
                            className="bg-primary text-primary-foreground px-4 py-2 rounded-md text-sm font-medium disabled:opacity-50"
                        >
                            {submitting ? 'Registering…' : 'Save Partner'}
                        </button>
                        <button
                            type="button"
                            disabled={submitting}
                            onClick={() => {
                                setShowForm(false);
                                setFormError(null);
                            }}
                            className="border px-4 py-2 rounded-md text-sm"
                        >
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
                                        <GraduationCap className="h-5 w-5 text-blue-600 flex-shrink-0" />
                                    ) : (
                                        <Building2 className="h-5 w-5 text-purple-600 flex-shrink-0" />
                                    )}
                                    <div>
                                        <h3 className="font-semibold">{org.name}</h3>
                                        <p className="text-xs text-muted-foreground capitalize">
                                            {org.org_type.replace('_', ' ')} · {[org.address, org.district, org.state].filter(Boolean).join(', ')}
                                        </p>
                                    </div>
                                </div>
                                <div className="flex flex-wrap items-center gap-1.5 justify-end">
                                    {org.aishe_university && (
                                        <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-blue-50 text-blue-700 border border-blue-200">
                                            {org.aishe_university.aishe_code}
                                        </span>
                                    )}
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

                            {org.industry_capability && (
                                <div className="text-xs text-muted-foreground space-y-1">
                                    {org.industry_capability.tech_stack.length > 0 && (
                                        <div>
                                            <strong>Tech / Products:</strong> {org.industry_capability.tech_stack.join(', ')}
                                        </div>
                                    )}
                                    {typeof org.industry_capability.details?.startup_stage === 'string' && (
                                        <div>
                                            <strong>Stage:</strong> {org.industry_capability.details.startup_stage}
                                        </div>
                                    )}
                                    {Array.isArray(org.industry_capability.details?.collaboration_interests) &&
                                        org.industry_capability.details.collaboration_interests.length > 0 && (
                                            <div>
                                                <strong>Collaboration:</strong>{' '}
                                                {(org.industry_capability.details.collaboration_interests as string[]).join(', ')}
                                            </div>
                                        )}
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
