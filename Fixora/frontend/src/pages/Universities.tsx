import { useEffect, useState, useCallback } from 'react';
import { useSearchParams } from 'react-router-dom';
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
    ShieldCheck,
    ShieldAlert,
    Ban,
    Edit3,
    ExternalLink,
    X,
    XCircle,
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
    aishe_college_id: number | null;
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
    aishe_college_id: null,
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

function orgVerificationBadge(status: string): { label: string; cls: string } {
    const up = (status || '').toUpperCase();
    switch (up) {
        case 'VERIFIED':
            return { label: 'Verified', cls: 'bg-emerald-100 text-emerald-800 border-emerald-200' };
        case 'PENDING_VERIFICATION':
        case 'PENDING':
            return { label: 'Pending Verification', cls: 'bg-amber-100 text-amber-800 border-amber-200' };
        case 'DRAFT':
            return { label: 'Draft', cls: 'bg-gray-100 text-gray-700 border-gray-200' };
        case 'UNVERIFIED':
            return { label: 'Unverified', cls: 'bg-slate-100 text-slate-700 border-slate-200' };
        case 'REJECTED':
            return { label: 'Rejected', cls: 'bg-red-100 text-red-800 border-red-200' };
        case 'SUSPENDED':
            return { label: 'Suspended', cls: 'bg-orange-100 text-orange-800 border-orange-200' };
        default:
            return { label: status, cls: 'bg-gray-100 text-gray-700 border-gray-200' };
    }
}

function PartnerOrgsTab({
    prefillAisheUni,
    onClearPrefill,
    prefillAisheCollege,
    onClearPrefillCollege,
    openPartnerId,
    onClearOpenPartnerId,
}: {
    prefillAisheUni: AISHEUniversity | null;
    onClearPrefill: () => void;
    prefillAisheCollege: AISHECollege | null;
    onClearPrefillCollege: () => void;
    openPartnerId: number | null;
    onClearOpenPartnerId: () => void;
}) {
    const { user } = useAuthStore();
    const isOfficer = user?.role === 'admin';
    const [orgs, setOrgs] = useState<Organization[]>([]);
    const [loading, setLoading] = useState(true);
    const [showForm, setShowForm] = useState(false);
    const [submitting, setSubmitting] = useState(false);
    const [formError, setFormError] = useState<string | null>(null);
    const [form, setForm] = useState<PartnerFormState>(INITIAL_PARTNER_FORM);

    // Partner filters
    const [partnerSearch, setPartnerSearch] = useState('');
    const debouncedPartnerSearch = useDebounce(partnerSearch, 300);
    const [filterType, setFilterType] = useState('');
    const [filterStatus, setFilterStatus] = useState('');
    const [filterAisheOnly, setFilterAisheOnly] = useState(false);

    // Selected Partner Detail / Verification / Capability Modal
    const [selectedOrg, setSelectedOrg] = useState<Organization | null>(null);
    const [verifyNotes, setVerifyNotes] = useState('');
    const [editMode, setEditMode] = useState(false);
    const [editForm, setEditForm] = useState({
        website: '',
        contact_email: '',
        contact_phone: '',
        areas_of_expertise: '',
        available_resources: '',
        capacity_status: 'available',
        max_active_projects: 5,
        available_for_matching: true,
    });
    const [newDept, setNewDept] = useState({ name: '', code: '', source_url: '' });
    const [newFac, setNewFac] = useState({ name: '', designation: 'Professor', expertise_areas: '', source_url: '' });
    const [newLab, setNewLab] = useState({ name: '', code: '', capabilities: '', equipment_list: '', source_url: '' });
    const [modalTab, setModalTab] = useState<'overview' | 'departments' | 'faculty' | 'labs' | 'industry' | 'import'>('overview');
    const [capSearch, setCapSearch] = useState('');
    const [showArchivedCaps, setShowArchivedCaps] = useState(false);
    const [csvText, setCsvText] = useState('kind,name,code,domains_or_expertise,equipment,source_url\n');
    const [csvLoading, setCsvLoading] = useState<'preview' | 'commit' | null>(null);
    const [csvPreview, setCsvPreview] = useState<{
        valid_count: number;
        duplicate_count: number;
        error_count: number;
        valid_rows: Array<{ row: number; kind: string; name: string; code: string; tags: string[] }>;
        duplicate_rows: Array<{ row: number; kind: string; name: string; reason: string }>;
        error_rows: Array<{ row: number; name: string; error: string }>;
    } | null>(null);
    const [industryCapEditMode, setIndustryCapEditMode] = useState(false);
    const [industryCapForm, setIndustryCapForm] = useState({
        domains: '',
        tech_stack: '',
        services_capabilities: '',
        collaboration_interests: '',
        mentorship_available: true,
        funding_available: false,
        equipment_available: false,
        api_access_available: false,
        deployment_support: true,
    });

    // AISHE University quick-search for prefilling
    const [aisheQuery, setAisheQuery] = useState('');
    const debouncedAisheQuery = useDebounce(aisheQuery, 350);
    const [aisheResults, setAisheResults] = useState<AISHEUniversity[]>([]);
    const [aisheSearching, setAisheSearching] = useState(false);

    const loadOrgs = useCallback(() => {
        setLoading(true);
        const params: Record<string, unknown> = {};
        if (debouncedPartnerSearch.trim()) params.search = debouncedPartnerSearch.trim();
        if (filterType) params.org_type = filterType;
        if (filterStatus) params.verified_status = filterStatus;
        if (filterAisheOnly) params.aishe_linked = true;
        api.get('/api/v1/organizations', { params })
            .then((r) => setOrgs(r.data))
            .catch(() => toast.error('Failed to load organizations'))
            .finally(() => setLoading(false));
    }, [debouncedPartnerSearch, filterType, filterStatus, filterAisheOnly]);

    useEffect(() => {
        loadOrgs();
    }, [loadOrgs]);

    const openOrgDetail = useCallback(async (orgId: number, preserveTab = false) => {
        try {
            const { data } = await api.get<Organization>(`/api/v1/organizations/${orgId}`);
            setSelectedOrg(data);
            if (!preserveTab) {
                setModalTab('overview');
                setCapSearch('');
                setCsvPreview(null);
            }
            setVerifyNotes(data.verification_notes ?? '');
            setEditMode(false);
            setEditForm({
                website: data.website ?? '',
                contact_email: data.contact_email ?? '',
                contact_phone: data.contact_phone ?? '',
                areas_of_expertise: (data.areas_of_expertise || []).join(', '),
                available_resources: (data.available_resources || []).join(', '),
                capacity_status: data.capacity_status || 'available',
                max_active_projects: data.max_active_projects ?? 5,
                available_for_matching: data.available_for_matching ?? true,
            });
            const ic = data.industry_capability;
            const details = (ic?.details || {}) as Record<string, unknown>;
            setIndustryCapEditMode(false);
            setIndustryCapForm({
                domains: (ic?.domains || []).join(', '),
                tech_stack: (ic?.tech_stack || []).join(', '),
                services_capabilities: typeof details.services_capabilities === 'string' ? details.services_capabilities : '',
                collaboration_interests: Array.isArray(details.collaboration_interests)
                    ? (details.collaboration_interests as string[]).join(', ')
                    : '',
                mentorship_available: ic?.mentorship_available ?? true,
                funding_available: ic?.funding_available ?? false,
                equipment_available: ic?.equipment_available ?? false,
                api_access_available: ic?.api_access_available ?? false,
                deployment_support: ic?.deployment_support ?? true,
            });
        } catch {
            toast.error('Failed to load partner organization details');
        }
    }, []);

    useEffect(() => {
        if (prefillAisheUni) {
            setShowForm(true);
            setForm({
                ...INITIAL_PARTNER_FORM,
                org_type: 'university',
                name: prefillAisheUni.name,
                aishe_code: prefillAisheUni.aishe_code,
                aishe_university_id: prefillAisheUni.id,
                aishe_college_id: null,
                state: prefillAisheUni.state ?? '',
                district: prefillAisheUni.district ?? '',
                city: prefillAisheUni.location ?? '',
                website: prefillAisheUni.website ?? '',
            });
            onClearPrefill();
        }
    }, [prefillAisheUni, onClearPrefill]);

    useEffect(() => {
        if (prefillAisheCollege) {
            setShowForm(true);
            setForm({
                ...INITIAL_PARTNER_FORM,
                org_type: 'university',
                name: prefillAisheCollege.name,
                aishe_code: prefillAisheCollege.aishe_code,
                aishe_university_id: null,
                aishe_college_id: prefillAisheCollege.id,
                state: prefillAisheCollege.state ?? '',
                district: prefillAisheCollege.district ?? '',
                city: prefillAisheCollege.location ?? '',
                website: prefillAisheCollege.website ?? '',
            });
            onClearPrefillCollege();
        }
    }, [prefillAisheCollege, onClearPrefillCollege]);

    useEffect(() => {
        if (openPartnerId) {
            openOrgDetail(openPartnerId);
            onClearOpenPartnerId();
        }
    }, [openPartnerId, openOrgDetail, onClearOpenPartnerId]);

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
            if (form.org_type === 'university' && form.aishe_college_id) {
                await api.post(`/api/v1/organizations/from-aishe-college/${form.aishe_college_id}`, payload);
                toast.success('AISHE college registered as Partner Organization (Pending Verification)');
            } else if (form.org_type === 'university' && (form.aishe_university_id || form.aishe_code.trim())) {
                const target = form.aishe_university_id ?? form.aishe_code.trim().toUpperCase();
                await api.post(`/api/v1/organizations/from-aishe/${target}`, payload);
                toast.success('AISHE university registered as Partner Organization (Pending Verification)');
            } else {
                await api.post('/api/v1/organizations', payload);
                toast.success('Partner organization registered (Pending Verification)');
            }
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

    const handleVerifyOrg = async (orgId: number, status: 'VERIFIED' | 'REJECTED' | 'SUSPENDED' | 'PENDING_VERIFICATION') => {
        try {
            await api.patch(`/api/v1/organizations/${orgId}/verification`, {
                status,
                verification_notes: verifyNotes.trim() || `Status updated to ${status} by Admin`,
            });
            toast.success(`Organization marked ${status.replace('_', ' ')}`);
            loadOrgs();
            openOrgDetail(orgId);
        } catch (err: unknown) {
            const detail = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
            toast.error(typeof detail === 'string' ? detail : 'Verification update failed');
        }
    };

    const handleSaveEditOrg = async (e: React.FormEvent) => {
        e.preventDefault();
        if (!selectedOrg) return;
        try {
            await api.patch(`/api/v1/organizations/${selectedOrg.id}`, {
                website: editForm.website.trim() || null,
                contact_email: editForm.contact_email.trim() || null,
                contact_phone: editForm.contact_phone.trim() || null,
                areas_of_expertise: splitCsv(editForm.areas_of_expertise),
                available_resources: splitCsv(editForm.available_resources),
                capacity_status: editForm.capacity_status,
                max_active_projects: editForm.max_active_projects,
                available_for_matching: editForm.available_for_matching,
            });
            toast.success('Partner profile updated');
            setEditMode(false);
            loadOrgs();
            openOrgDetail(selectedOrg.id);
        } catch (err: unknown) {
            const detail = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
            toast.error(typeof detail === 'string' ? detail : 'Failed to update profile');
        }
    };

    const handleAddDept = async (e: React.FormEvent) => {
        e.preventDefault();
        if (!selectedOrg || !newDept.name.trim() || !newDept.code.trim()) return;
        try {
            await api.post(`/api/v1/organizations/${selectedOrg.id}/departments`, {
                name: newDept.name.trim(),
                code: newDept.code.trim().toUpperCase(),
                source_url: newDept.source_url.trim() || undefined,
            });
            toast.success('Department added');
            setNewDept({ name: '', code: '', source_url: '' });
            openOrgDetail(selectedOrg.id, true);
            loadOrgs();
        } catch (err: unknown) {
            const detail = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
            toast.error(typeof detail === 'string' ? detail : 'Failed to add department');
        }
    };

    const handleVerifyCapability = async (
        capType: 'department' | 'faculty' | 'laboratory' | 'industry',
        capId: number,
        status: 'VERIFIED' | 'REJECTED' | 'PENDING_VERIFICATION'
    ) => {
        if (!selectedOrg) return;
        try {
            await api.patch(`/api/v1/organizations/${selectedOrg.id}/capabilities/${capType}/${capId}/verify`, {
                status,
                verification_notes: `${capType} marked ${status} by Admin`,
            });
            toast.success(`Capability marked ${status}`);
            openOrgDetail(selectedOrg.id, true);
            loadOrgs();
        } catch (err: unknown) {
            const detail = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
            toast.error(typeof detail === 'string' ? detail : 'Failed to update capability verification');
        }
    };

    const handleArchiveCapability = async (
        capType: 'departments' | 'faculty' | 'laboratories',
        capId: number,
        archived: boolean
    ) => {
        if (!selectedOrg) return;
        try {
            await api.patch(`/api/v1/organizations/${selectedOrg.id}/${capType}/${capId}`, {
                is_archived: archived,
            });
            toast.success(archived ? 'Capability archived' : 'Capability restored');
            openOrgDetail(selectedOrg.id, true);
            loadOrgs();
        } catch (err: unknown) {
            const detail = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
            toast.error(typeof detail === 'string' ? detail : 'Failed to update archive state');
        }
    };

    const handlePreviewCsvImport = async () => {
        if (!selectedOrg || !csvText.trim() || csvLoading) return;
        setCsvLoading('preview');
        try {
            const { data } = await api.post(`/api/v1/organizations/${selectedOrg.id}/capabilities/import-preview`, {
                csv_text: csvText,
            });
            setCsvPreview(data);
        } catch (err: unknown) {
            const detail = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
            toast.error(typeof detail === 'string' ? detail : 'CSV preview failed');
        } finally {
            setCsvLoading(null);
        }
    };

    const handleCommitCsvImport = async () => {
        if (!selectedOrg || !csvText.trim() || csvLoading) return;
        setCsvLoading('commit');
        try {
            const { data } = await api.post(`/api/v1/organizations/${selectedOrg.id}/capabilities/import-commit`, {
                csv_text: csvText,
            });
            toast.success(`Imported ${data.inserted_count} capability record(s) as Pending Verification`);
            setCsvPreview(null);
            openOrgDetail(selectedOrg.id, true);
            loadOrgs();
        } catch (err: unknown) {
            const detail = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
            toast.error(typeof detail === 'string' ? detail : 'CSV import failed');
        } finally {
            setCsvLoading(null);
        }
    };

    const handleDeleteDept = async (deptId: number) => {
        if (!selectedOrg) return;
        try {
            await api.delete(`/api/v1/organizations/${selectedOrg.id}/departments/${deptId}`);
            toast.success('Department removed');
            openOrgDetail(selectedOrg.id);
            loadOrgs();
        } catch {
            toast.error('Failed to remove department');
        }
    };

    const handleAddFac = async (e: React.FormEvent) => {
        e.preventDefault();
        if (!selectedOrg || !newFac.name.trim()) return;
        try {
            await api.post(`/api/v1/organizations/${selectedOrg.id}/faculty`, {
                name: newFac.name.trim(),
                designation: newFac.designation.trim() || 'Professor',
                expertise_areas: splitCsv(newFac.expertise_areas),
                source_url: newFac.source_url.trim() || undefined,
            });
            toast.success('Faculty capability added');
            setNewFac({ name: '', designation: 'Professor', expertise_areas: '', source_url: '' });
            openOrgDetail(selectedOrg.id);
            loadOrgs();
        } catch {
            toast.error('Failed to add faculty');
        }
    };

    const handleDeleteFac = async (facId: number) => {
        if (!selectedOrg) return;
        try {
            await api.delete(`/api/v1/organizations/${selectedOrg.id}/faculty/${facId}`);
            toast.success('Faculty removed');
            openOrgDetail(selectedOrg.id);
            loadOrgs();
        } catch {
            toast.error('Failed to remove faculty');
        }
    };

    const handleAddLab = async (e: React.FormEvent) => {
        e.preventDefault();
        if (!selectedOrg || !newLab.name.trim() || !newLab.code.trim()) return;
        try {
            await api.post(`/api/v1/organizations/${selectedOrg.id}/laboratories`, {
                name: newLab.name.trim(),
                code: newLab.code.trim().toUpperCase(),
                capabilities: splitCsv(newLab.capabilities),
                equipment_list: splitCsv(newLab.equipment_list),
                source_url: newLab.source_url.trim() || undefined,
            });
            toast.success('Laboratory added');
            setNewLab({ name: '', code: '', capabilities: '', equipment_list: '', source_url: '' });
            openOrgDetail(selectedOrg.id);
            loadOrgs();
        } catch {
            toast.error('Failed to add laboratory');
        }
    };

    const handleDeleteLab = async (labId: number) => {
        if (!selectedOrg) return;
        try {
            await api.delete(`/api/v1/organizations/${selectedOrg.id}/laboratories/${labId}`);
            toast.success('Laboratory removed');
            openOrgDetail(selectedOrg.id);
            loadOrgs();
        } catch {
            toast.error('Failed to remove laboratory');
        }
    };

    const handleSaveIndustryCapability = async (e: React.FormEvent) => {
        e.preventDefault();
        if (!selectedOrg) return;
        const domains = splitCsv(industryCapForm.domains);
        const techStack = splitCsv(industryCapForm.tech_stack);
        if (domains.length === 0 && techStack.length === 0) {
            toast.error('Please specify at least one domain or technology stack item.');
            return;
        }
        try {
            const existingDetails = (selectedOrg.industry_capability?.details || {}) as Record<string, unknown>;
            await api.put(`/api/v1/organizations/${selectedOrg.id}/industry-capability`, {
                domains,
                tech_stack: techStack,
                mentorship_available: industryCapForm.mentorship_available,
                funding_available: industryCapForm.funding_available,
                equipment_available: industryCapForm.equipment_available,
                api_access_available: industryCapForm.api_access_available,
                deployment_support: industryCapForm.deployment_support,
                details: {
                    ...existingDetails,
                    services_capabilities: industryCapForm.services_capabilities.trim() || undefined,
                    collaboration_interests: splitCsv(industryCapForm.collaboration_interests),
                },
            });
            toast.success('Industry capabilities saved');
            setIndustryCapEditMode(false);
            openOrgDetail(selectedOrg.id);
            loadOrgs();
        } catch (err: unknown) {
            const detail = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
            toast.error(typeof detail === 'string' ? detail : 'Failed to save industry capabilities');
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

            {/* Partner Filters */}
            <div className="bg-card border rounded-lg p-3 flex flex-wrap items-center gap-3">
                <div className="relative flex-1 min-w-[200px]">
                    <Search className="h-4 w-4 absolute left-3 top-2.5 text-muted-foreground" />
                    <input
                        placeholder="Search partner name, district, or state…"
                        value={partnerSearch}
                        onChange={(e) => setPartnerSearch(e.target.value)}
                        className="w-full pl-9 pr-3 py-1.5 border rounded-md text-sm bg-background"
                    />
                </div>
                <select
                    value={filterType}
                    onChange={(e) => setFilterType(e.target.value)}
                    className="border rounded-md px-2.5 py-1.5 text-sm bg-background"
                >
                    <option value="">All Types</option>
                    <option value="university">Universities</option>
                    <option value="industry_company">Industry Companies</option>
                    <option value="startup">Startups</option>
                    <option value="csr_org">CSR / Foundations</option>
                </select>
                <select
                    value={filterStatus}
                    onChange={(e) => setFilterStatus(e.target.value)}
                    className="border rounded-md px-2.5 py-1.5 text-sm bg-background"
                >
                    <option value="">All Verification Statuses</option>
                    <option value="VERIFIED">Verified</option>
                    <option value="PENDING_VERIFICATION">Pending Verification</option>
                    <option value="DRAFT">Draft</option>
                    <option value="REJECTED">Rejected</option>
                    <option value="SUSPENDED">Suspended</option>
                </select>
                <label className="flex items-center gap-1.5 text-xs cursor-pointer">
                    <input
                        type="checkbox"
                        checked={filterAisheOnly}
                        onChange={(e) => setFilterAisheOnly(e.target.checked)}
                    />
                    AISHE-Linked Only
                </label>
            </div>

            {loading ? (
                <Spinner />
            ) : orgs.length === 0 ? (
                <div className="bg-card border rounded-xl p-10 text-center text-muted-foreground">
                    No partner organizations registered yet.
                </div>
            ) : (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    {orgs.map((org) => {
                        const badge = orgVerificationBadge(org.verified_status);
                        return (
                            <div key={org.id} className="bg-card border rounded-xl p-6 space-y-3 hover:border-primary/50 transition-colors">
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
                                            AISHE {org.aishe_university.aishe_code}
                                        </span>
                                    )}
                                    {org.aishe_college && (
                                        <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-indigo-50 text-indigo-700 border border-indigo-200">
                                            AISHE {org.aishe_college.aishe_code}
                                        </span>
                                    )}
                                    {org.is_sample_data && (
                                        <span className="text-[11px] px-2 py-0.5 rounded-full bg-amber-100 text-amber-800">
                                            Dev Sample
                                        </span>
                                    )}
                                    <span className={`text-xs px-2 py-0.5 rounded-full border font-medium ${badge.cls}`}>
                                        {badge.label}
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

                            <div className="pt-2 border-t flex items-center justify-between text-xs">
                                <span className="text-muted-foreground">
                                    Capacity: <strong>{org.capacity_status || 'available'}</strong> ({org.max_active_projects ?? 5} max)
                                </span>
                                <button
                                    onClick={() => openOrgDetail(org.id)}
                                    className="px-3 py-1 rounded border hover:bg-muted font-medium"
                                >
                                    Manage / Verify
                                </button>
                            </div>
                        </div>
                        );
                    })}
                </div>
            )}

            {/* Partner Organization Detail, Verification & Capability Management Modal */}
            {selectedOrg && (
                <div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4 overflow-y-auto">
                    <div className="bg-card border rounded-xl max-w-3xl w-full p-6 space-y-5 shadow-xl my-8 max-h-[90vh] overflow-y-auto">
                        <div className="flex items-start justify-between gap-3 border-b pb-3">
                            <div>
                                <div className="flex flex-wrap items-center gap-2">
                                    <h3 className="text-lg font-bold">{selectedOrg.name}</h3>
                                    <span className={`text-xs px-2 py-0.5 rounded-full border font-medium ${orgVerificationBadge(selectedOrg.verified_status).cls}`}>
                                        {orgVerificationBadge(selectedOrg.verified_status).label}
                                    </span>
                                    {selectedOrg.aishe_university && (
                                        <span className="text-xs font-mono px-2 py-0.5 rounded bg-blue-50 text-blue-700 border border-blue-200">
                                            AISHE {selectedOrg.aishe_university.aishe_code}
                                        </span>
                                    )}
                                    {selectedOrg.aishe_college && (
                                        <span className="text-xs font-mono px-2 py-0.5 rounded bg-indigo-50 text-indigo-700 border border-indigo-200">
                                            AISHE {selectedOrg.aishe_college.aishe_code}
                                        </span>
                                    )}
                                </div>
                                <p className="text-xs text-muted-foreground mt-1">
                                    {selectedOrg.org_type.replace('_', ' ')} · {selectedOrg.district}, {selectedOrg.state}
                                </p>
                            </div>
                            <button onClick={() => setSelectedOrg(null)} className="p-1 rounded hover:bg-muted">
                                <X className="h-5 w-5" />
                            </button>
                        </div>

                        {/* Modal Navigation Tabs */}
                        <div className="flex flex-wrap gap-1 border-b pb-2 text-xs">
                            {(
                                selectedOrg.org_type === 'university'
                                    ? [
                                          { id: 'overview', label: 'Overview & Verification' },
                                          { id: 'departments', label: `Departments (${selectedOrg.departments.length})` },
                                          { id: 'faculty', label: `Faculty (${selectedOrg.faculty_profiles.length})` },
                                          { id: 'labs', label: `Labs & Equipment (${selectedOrg.laboratories.length})` },
                                          { id: 'import', label: 'CSV Import' },
                                      ]
                                    : [
                                          { id: 'overview', label: 'Overview & Verification' },
                                          { id: 'industry', label: 'Industry Capabilities' },
                                      ]
                            ).map((t) => (
                                <button
                                    key={t.id}
                                    onClick={() => setModalTab(t.id as typeof modalTab)}
                                    className={`px-3 py-1.5 rounded-md font-medium ${
                                        modalTab === t.id
                                            ? 'bg-primary text-primary-foreground'
                                            : 'text-muted-foreground hover:bg-muted'
                                    }`}
                                >
                                    {t.label}
                                </button>
                            ))}
                        </div>

                        {modalTab !== 'overview' && modalTab !== 'industry' && modalTab !== 'import' && (
                            <div className="flex flex-wrap items-center gap-3 text-xs">
                                <input
                                    placeholder="Filter capabilities by name or keyword…"
                                    value={capSearch}
                                    onChange={(e) => setCapSearch(e.target.value)}
                                    className="flex-1 min-w-[200px] border rounded px-2.5 py-1.5 bg-background"
                                />
                                <label className="flex items-center gap-1.5 cursor-pointer">
                                    <input
                                        type="checkbox"
                                        checked={showArchivedCaps}
                                        onChange={(e) => setShowArchivedCaps(e.target.checked)}
                                    />
                                    Show Archived
                                </label>
                            </div>
                        )}

                        {/* Admin Verification Workflow */}
                        {modalTab === 'overview' && isOfficer && (
                            <div className="bg-muted/30 border rounded-lg p-4 space-y-3">
                                <div className="text-xs font-semibold flex items-center gap-1.5">
                                    <ShieldCheck className="h-4 w-4 text-primary" /> Admin Verification Lifecycle
                                </div>
                                <input
                                    placeholder="Verification / review notes (recorded in audit trail)…"
                                    value={verifyNotes}
                                    onChange={(e) => setVerifyNotes(e.target.value)}
                                    className="w-full border rounded-md px-3 py-1.5 text-xs bg-background"
                                />
                                <div className="flex flex-wrap gap-2">
                                    <button
                                        onClick={() => handleVerifyOrg(selectedOrg.id, 'VERIFIED')}
                                        className="inline-flex items-center gap-1 px-3 py-1.5 rounded bg-emerald-600 text-white text-xs font-medium"
                                    >
                                        <ShieldCheck className="h-3.5 w-3.5" /> Verify Partner
                                    </button>
                                    <button
                                        onClick={() => handleVerifyOrg(selectedOrg.id, 'PENDING_VERIFICATION')}
                                        className="inline-flex items-center gap-1 px-3 py-1.5 rounded border text-xs"
                                    >
                                        <ShieldAlert className="h-3.5 w-3.5" /> Mark Pending Review
                                    </button>
                                    <button
                                        onClick={() => handleVerifyOrg(selectedOrg.id, 'REJECTED')}
                                        className="inline-flex items-center gap-1 px-3 py-1.5 rounded border text-red-600 text-xs"
                                    >
                                        <XCircle className="h-3.5 w-3.5" /> Reject
                                    </button>
                                    <button
                                        onClick={() => handleVerifyOrg(selectedOrg.id, 'SUSPENDED')}
                                        className="inline-flex items-center gap-1 px-3 py-1.5 rounded border text-orange-600 text-xs"
                                    >
                                        <Ban className="h-3.5 w-3.5" /> Suspend
                                    </button>
                                </div>
                            </div>
                        )}

                        {/* Profile & Availability Edit */}
                        {modalTab === 'overview' && (
                        <div className="border rounded-lg p-4 space-y-3">
                            <div className="flex items-center justify-between">
                                <h4 className="text-sm font-semibold">Profile &amp; Availability</h4>
                                {isOfficer && (
                                    <button
                                        onClick={() => setEditMode(!editMode)}
                                        className="inline-flex items-center gap-1 text-xs text-primary hover:underline"
                                    >
                                        <Edit3 className="h-3.5 w-3.5" /> {editMode ? 'Cancel Edit' : 'Edit Profile'}
                                    </button>
                                )}
                            </div>
                            {editMode ? (
                                <form onSubmit={handleSaveEditOrg} className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
                                    <input
                                        placeholder="Website"
                                        value={editForm.website}
                                        onChange={(e) => setEditForm({ ...editForm, website: e.target.value })}
                                        className="border rounded px-2.5 py-1.5 bg-background"
                                    />
                                    <input
                                        placeholder="Contact Email"
                                        value={editForm.contact_email}
                                        onChange={(e) => setEditForm({ ...editForm, contact_email: e.target.value })}
                                        className="border rounded px-2.5 py-1.5 bg-background"
                                    />
                                    <input
                                        placeholder="Areas of Expertise (comma-separated)"
                                        value={editForm.areas_of_expertise}
                                        onChange={(e) => setEditForm({ ...editForm, areas_of_expertise: e.target.value })}
                                        className="border rounded px-2.5 py-1.5 bg-background md:col-span-2"
                                    />
                                    <input
                                        placeholder="Available Resources (comma-separated)"
                                        value={editForm.available_resources}
                                        onChange={(e) => setEditForm({ ...editForm, available_resources: e.target.value })}
                                        className="border rounded px-2.5 py-1.5 bg-background md:col-span-2"
                                    />
                                    <select
                                        value={editForm.capacity_status}
                                        onChange={(e) => setEditForm({ ...editForm, capacity_status: e.target.value })}
                                        className="border rounded px-2.5 py-1.5 bg-background"
                                    >
                                        <option value="available">Available</option>
                                        <option value="limited">Limited Capacity</option>
                                        <option value="at_capacity">At Capacity</option>
                                        <option value="unavailable">Unavailable</option>
                                    </select>
                                    <input
                                        type="number"
                                        min={1}
                                        max={100}
                                        value={editForm.max_active_projects}
                                        onChange={(e) => setEditForm({ ...editForm, max_active_projects: Number(e.target.value) })}
                                        className="border rounded px-2.5 py-1.5 bg-background"
                                    />
                                    <label className="flex items-center gap-2 md:col-span-2">
                                        <input
                                            type="checkbox"
                                            checked={editForm.available_for_matching}
                                            onChange={(e) => setEditForm({ ...editForm, available_for_matching: e.target.checked })}
                                        />
                                        Eligible for Smart Matching
                                    </label>
                                    <button type="submit" className="px-3 py-1.5 bg-primary text-primary-foreground rounded font-medium w-fit">
                                        Save Changes
                                    </button>
                                </form>
                            ) : (
                                <div className="text-xs text-muted-foreground space-y-1">
                                    <div><strong>Website:</strong> {selectedOrg.website || 'Not provided'} · <strong>Email:</strong> {selectedOrg.contact_email || 'Not provided'}</div>
                                    <div><strong>Expertise:</strong> {(selectedOrg.areas_of_expertise || []).join(', ') || 'None specified yet'}</div>
                                    <div><strong>Resources:</strong> {(selectedOrg.available_resources || []).join(', ') || 'None specified yet'}</div>
                                    <div><strong>Capacity:</strong> {selectedOrg.capacity_status || 'available'} · Max {selectedOrg.max_active_projects ?? 5} active projects</div>
                                </div>
                            )}
                        </div>
                        )}

                        {/* Capability Management (Departments, Faculty, Labs) */}
                        {selectedOrg.org_type === 'university' && (
                            <div className="space-y-4">
                                {/* Departments */}
                                {modalTab === 'departments' && (
                                <div className="border rounded-lg p-4 space-y-2">
                                    <h4 className="text-sm font-semibold">Departments ({selectedOrg.departments.length})</h4>
                                    {selectedOrg.departments.filter((d) => (showArchivedCaps || !d.is_archived) && (!capSearch.trim() || `${d.name} ${d.code}`.toLowerCase().includes(capSearch.toLowerCase()))).length === 0 ? (
                                        <p className="text-xs text-muted-foreground py-3">No departments match the current filter.</p>
                                    ) : (
                                        selectedOrg.departments
                                            .filter((d) => (showArchivedCaps || !d.is_archived) && (!capSearch.trim() || `${d.name} ${d.code}`.toLowerCase().includes(capSearch.toLowerCase())))
                                            .map((d) => (
                                            <div key={d.id} className="flex flex-wrap items-center justify-between gap-2 text-xs bg-muted/40 rounded px-2.5 py-2">
                                                <div className="space-y-0.5">
                                                    <div className="flex items-center gap-2">
                                                        <strong>{d.name}</strong> ({d.code})
                                                        <span className={`px-1.5 py-0.5 rounded text-[10px] border ${orgVerificationBadge(d.verification_status || 'PENDING').cls}`}>
                                                            {orgVerificationBadge(d.verification_status || 'PENDING').label}
                                                        </span>
                                                        {d.is_archived && <span className="px-1.5 py-0.5 rounded bg-gray-200 text-gray-700 text-[10px]">Archived</span>}
                                                    </div>
                                                    <div className="text-[11px] text-muted-foreground">
                                                        Source: {d.source || 'organization_profile'} {d.source_url ? `· ${d.source_url}` : ''}
                                                    </div>
                                                </div>
                                                {isOfficer && (
                                                    <div className="flex items-center gap-1.5">
                                                        <button onClick={() => handleVerifyCapability('department', d.id, 'VERIFIED')} className="px-2 py-0.5 rounded bg-emerald-600 text-white text-[10px]">Verify</button>
                                                        <button onClick={() => handleVerifyCapability('department', d.id, 'REJECTED')} className="px-2 py-0.5 rounded border text-red-600 text-[10px]">Reject</button>
                                                        <button onClick={() => handleArchiveCapability('departments', d.id, !d.is_archived)} className="px-2 py-0.5 rounded border text-[10px]">{d.is_archived ? 'Restore' : 'Archive'}</button>
                                                        <button onClick={() => handleDeleteDept(d.id)} className="text-red-500 hover:text-red-700"><Trash2 className="h-3.5 w-3.5" /></button>
                                                    </div>
                                                )}
                                            </div>
                                        ))
                                    )}
                                    {isOfficer && (
                                        <form onSubmit={handleAddDept} className="grid grid-cols-1 md:grid-cols-4 gap-2 pt-2">
                                            <input placeholder="Department Name" value={newDept.name} onChange={(e) => setNewDept({ ...newDept, name: e.target.value })} className="border rounded px-2 py-1 text-xs bg-background" />
                                            <input placeholder="Code (e.g. ENV)" value={newDept.code} onChange={(e) => setNewDept({ ...newDept, code: e.target.value })} className="border rounded px-2 py-1 text-xs bg-background" />
                                            <input placeholder="Source URL (optional)" value={newDept.source_url} onChange={(e) => setNewDept({ ...newDept, source_url: e.target.value })} className="border rounded px-2 py-1 text-xs bg-background" />
                                            <button type="submit" className="px-3 py-1 bg-secondary text-secondary-foreground rounded text-xs font-medium">Add Department</button>
                                        </form>
                                    )}
                                </div>
                                )}

                                {/* Faculty */}
                                {modalTab === 'faculty' && (
                                <div className="border rounded-lg p-4 space-y-2">
                                    <h4 className="text-sm font-semibold">Faculty &amp; Researchers ({selectedOrg.faculty_profiles.length})</h4>
                                    {selectedOrg.faculty_profiles.filter((f) => (showArchivedCaps || !f.is_archived) && (!capSearch.trim() || `${f.name} ${(f.expertise_areas || []).join(' ')}`.toLowerCase().includes(capSearch.toLowerCase()))).length === 0 ? (
                                        <p className="text-xs text-muted-foreground py-3">No faculty profiles match the current filter.</p>
                                    ) : (
                                        selectedOrg.faculty_profiles
                                            .filter((f) => (showArchivedCaps || !f.is_archived) && (!capSearch.trim() || `${f.name} ${(f.expertise_areas || []).join(' ')}`.toLowerCase().includes(capSearch.toLowerCase())))
                                            .map((f) => (
                                            <div key={f.id} className="flex flex-wrap items-center justify-between gap-2 text-xs bg-muted/40 rounded px-2.5 py-2">
                                                <div className="space-y-0.5">
                                                    <div className="flex items-center gap-2">
                                                        <strong>{f.name}</strong> ({f.designation})
                                                        <span className={`px-1.5 py-0.5 rounded text-[10px] border ${orgVerificationBadge(f.verification_status || 'PENDING').cls}`}>
                                                            {orgVerificationBadge(f.verification_status || 'PENDING').label}
                                                        </span>
                                                        {f.is_archived && <span className="px-1.5 py-0.5 rounded bg-gray-200 text-gray-700 text-[10px]">Archived</span>}
                                                    </div>
                                                    <div className="text-[11px] text-muted-foreground">
                                                        Expertise: {(f.expertise_areas || []).join(', ') || 'None'} · Source: {f.source || 'organization_profile'}
                                                    </div>
                                                </div>
                                                {isOfficer && (
                                                    <div className="flex items-center gap-1.5">
                                                        <button onClick={() => handleVerifyCapability('faculty', f.id, 'VERIFIED')} className="px-2 py-0.5 rounded bg-emerald-600 text-white text-[10px]">Verify</button>
                                                        <button onClick={() => handleVerifyCapability('faculty', f.id, 'REJECTED')} className="px-2 py-0.5 rounded border text-red-600 text-[10px]">Reject</button>
                                                        <button onClick={() => handleArchiveCapability('faculty', f.id, !f.is_archived)} className="px-2 py-0.5 rounded border text-[10px]">{f.is_archived ? 'Restore' : 'Archive'}</button>
                                                        <button onClick={() => handleDeleteFac(f.id)} className="text-red-500 hover:text-red-700"><Trash2 className="h-3.5 w-3.5" /></button>
                                                    </div>
                                                )}
                                            </div>
                                        ))
                                    )}
                                    {isOfficer && (
                                        <form onSubmit={handleAddFac} className="grid grid-cols-1 md:grid-cols-5 gap-2 pt-2">
                                            <input placeholder="Faculty Name" value={newFac.name} onChange={(e) => setNewFac({ ...newFac, name: e.target.value })} className="border rounded px-2 py-1 text-xs bg-background" />
                                            <input placeholder="Designation" value={newFac.designation} onChange={(e) => setNewFac({ ...newFac, designation: e.target.value })} className="border rounded px-2 py-1 text-xs bg-background" />
                                            <input placeholder="Expertise (comma-sep)" value={newFac.expertise_areas} onChange={(e) => setNewFac({ ...newFac, expertise_areas: e.target.value })} className="border rounded px-2 py-1 text-xs bg-background" />
                                            <input placeholder="Source URL (optional)" value={newFac.source_url} onChange={(e) => setNewFac({ ...newFac, source_url: e.target.value })} className="border rounded px-2 py-1 text-xs bg-background" />
                                            <button type="submit" className="px-3 py-1 bg-secondary text-secondary-foreground rounded text-xs font-medium">Add Faculty</button>
                                        </form>
                                    )}
                                </div>
                                )}

                                {/* Laboratories */}
                                {modalTab === 'labs' && (
                                <div className="border rounded-lg p-4 space-y-2">
                                    <h4 className="text-sm font-semibold">Laboratories &amp; Equipment ({selectedOrg.laboratories.length})</h4>
                                    {selectedOrg.laboratories.filter((l) => (showArchivedCaps || !l.is_archived) && (!capSearch.trim() || `${l.name} ${(l.capabilities || []).join(' ')}`.toLowerCase().includes(capSearch.toLowerCase()))).length === 0 ? (
                                        <p className="text-xs text-muted-foreground py-3">No laboratories match the current filter.</p>
                                    ) : (
                                        selectedOrg.laboratories
                                            .filter((l) => (showArchivedCaps || !l.is_archived) && (!capSearch.trim() || `${l.name} ${(l.capabilities || []).join(' ')}`.toLowerCase().includes(capSearch.toLowerCase())))
                                            .map((l) => (
                                            <div key={l.id} className="flex flex-wrap items-center justify-between gap-2 text-xs bg-muted/40 rounded px-2.5 py-2">
                                                <div className="space-y-0.5">
                                                    <div className="flex items-center gap-2">
                                                        <strong>{l.name}</strong> ({l.code})
                                                        <span className={`px-1.5 py-0.5 rounded text-[10px] border ${orgVerificationBadge(l.verification_status || 'PENDING').cls}`}>
                                                            {orgVerificationBadge(l.verification_status || 'PENDING').label}
                                                        </span>
                                                        {l.is_archived && <span className="px-1.5 py-0.5 rounded bg-gray-200 text-gray-700 text-[10px]">Archived</span>}
                                                    </div>
                                                    <div className="text-[11px] text-muted-foreground">
                                                        Capabilities: {(l.capabilities || []).join(', ') || 'None'} · Equipment: {(l.equipment_list || []).join(', ') || 'None'}
                                                    </div>
                                                </div>
                                                {isOfficer && (
                                                    <div className="flex items-center gap-1.5">
                                                        <button onClick={() => handleVerifyCapability('laboratory', l.id, 'VERIFIED')} className="px-2 py-0.5 rounded bg-emerald-600 text-white text-[10px]">Verify</button>
                                                        <button onClick={() => handleVerifyCapability('laboratory', l.id, 'REJECTED')} className="px-2 py-0.5 rounded border text-red-600 text-[10px]">Reject</button>
                                                        <button onClick={() => handleArchiveCapability('laboratories', l.id, !l.is_archived)} className="px-2 py-0.5 rounded border text-[10px]">{l.is_archived ? 'Restore' : 'Archive'}</button>
                                                        <button onClick={() => handleDeleteLab(l.id)} className="text-red-500 hover:text-red-700"><Trash2 className="h-3.5 w-3.5" /></button>
                                                    </div>
                                                )}
                                            </div>
                                        ))
                                    )}
                                    {isOfficer && (
                                        <form onSubmit={handleAddLab} className="grid grid-cols-1 md:grid-cols-5 gap-2 pt-2">
                                            <input placeholder="Lab Name" value={newLab.name} onChange={(e) => setNewLab({ ...newLab, name: e.target.value })} className="border rounded px-2 py-1 text-xs bg-background" />
                                            <input placeholder="Code (e.g. LAB1)" value={newLab.code} onChange={(e) => setNewLab({ ...newLab, code: e.target.value })} className="border rounded px-2 py-1 text-xs bg-background" />
                                            <input placeholder="Capabilities (comma-sep)" value={newLab.capabilities} onChange={(e) => setNewLab({ ...newLab, capabilities: e.target.value })} className="border rounded px-2 py-1 text-xs bg-background" />
                                            <input placeholder="Equipment (comma-sep)" value={newLab.equipment_list} onChange={(e) => setNewLab({ ...newLab, equipment_list: e.target.value })} className="border rounded px-2 py-1 text-xs bg-background" />
                                            <button type="submit" className="px-3 py-1 bg-secondary text-secondary-foreground rounded text-xs font-medium">Add Lab</button>
                                        </form>
                                    )}
                                </div>
                                )}

                                {/* CSV Capability Import */}
                                {modalTab === 'import' && isOfficer && (
                                    <div className="border rounded-lg p-4 space-y-3 text-xs">
                                        <div>
                                            <h4 className="text-sm font-semibold">CSV Capability Import (Preview &amp; Provenance)</h4>
                                            <p className="text-muted-foreground">
                                                Imported records always start as <strong>Pending Verification</strong> and are checked for duplicates before commit. Use semicolons (`;`) between multiple tags.
                                            </p>
                                        </div>
                                        <textarea
                                            rows={5}
                                            value={csvText}
                                            onChange={(e) => {
                                                setCsvText(e.target.value);
                                                setCsvPreview(null);
                                            }}
                                            className="w-full border rounded p-2 font-mono text-[11px] bg-background"
                                        />
                                        <div className="flex gap-2">
                                            <button
                                                type="button"
                                                disabled={csvLoading !== null}
                                                onClick={handlePreviewCsvImport}
                                                className="px-3 py-1.5 border rounded font-medium disabled:opacity-50"
                                            >
                                                {csvLoading === 'preview' ? 'Previewing…' : 'Preview Import'}
                                            </button>
                                            {csvPreview && csvPreview.valid_count > 0 && (
                                                <button
                                                    type="button"
                                                    disabled={csvLoading !== null}
                                                    onClick={handleCommitCsvImport}
                                                    className="px-3 py-1.5 bg-primary text-primary-foreground rounded font-medium disabled:opacity-50"
                                                >
                                                    {csvLoading === 'commit' ? 'Importing…' : `Commit ${csvPreview.valid_count} Valid Record(s)`}
                                                </button>
                                            )}
                                        </div>
                                        {csvPreview && (
                                            <div className="bg-muted/30 border rounded p-3 space-y-1.5">
                                                <div>
                                                    <strong>Preview:</strong> {csvPreview.valid_count} valid · {csvPreview.duplicate_count} duplicates · {csvPreview.error_count} errors
                                                </div>
                                                {csvPreview.error_rows.map((er) => (
                                                    <div key={er.row} className="text-red-600">Row {er.row}: {er.error}</div>
                                                ))}
                                                {csvPreview.duplicate_rows.map((dr) => (
                                                    <div key={dr.row} className="text-amber-700">Row {dr.row} ({dr.name}): {dr.reason}</div>
                                                ))}
                                            </div>
                                        )}
                                    </div>
                                )}
                            </div>
                        )}

                        {/* Industry, Startup & CSR Capability Management */}
                        {selectedOrg.org_type !== 'university' && modalTab === 'industry' && (
                            <div className="border rounded-lg p-4 space-y-3">
                                <div className="flex items-center justify-between">
                                    <h4 className="text-sm font-semibold">Industry &amp; Partner Capabilities</h4>
                                    {isOfficer && (
                                        <button
                                            onClick={() => setIndustryCapEditMode(!industryCapEditMode)}
                                            className="inline-flex items-center gap-1 text-xs text-primary hover:underline"
                                        >
                                            <Edit3 className="h-3.5 w-3.5" /> {industryCapEditMode ? 'Cancel' : 'Edit Capabilities'}
                                        </button>
                                    )}
                                </div>

                                {industryCapEditMode ? (
                                    <form onSubmit={handleSaveIndustryCapability} className="space-y-3 text-xs">
                                        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                                            <div>
                                                <label className="font-medium block mb-1">Technical Domains (comma-separated)</label>
                                                <input
                                                    placeholder="e.g., Waste & Environment, CleanTech, Water"
                                                    value={industryCapForm.domains}
                                                    onChange={(e) => setIndustryCapForm({ ...industryCapForm, domains: e.target.value })}
                                                    className="w-full border rounded px-2.5 py-1.5 bg-background"
                                                />
                                            </div>
                                            <div>
                                                <label className="font-medium block mb-1">Technology Stack (comma-separated)</label>
                                                <input
                                                    placeholder="e.g., IoT, Python, GIS, SCADA"
                                                    value={industryCapForm.tech_stack}
                                                    onChange={(e) => setIndustryCapForm({ ...industryCapForm, tech_stack: e.target.value })}
                                                    className="w-full border rounded px-2.5 py-1.5 bg-background"
                                                />
                                            </div>
                                        </div>
                                        <div>
                                            <label className="font-medium block mb-1">Services Offered</label>
                                            <textarea
                                                rows={2}
                                                placeholder="Describe engineering, testing, or deployment services offered…"
                                                value={industryCapForm.services_capabilities}
                                                onChange={(e) => setIndustryCapForm({ ...industryCapForm, services_capabilities: e.target.value })}
                                                className="w-full border rounded px-2.5 py-1.5 bg-background"
                                            />
                                        </div>
                                        <div>
                                            <label className="font-medium block mb-1">Collaboration Types / Interests (comma-separated)</label>
                                            <input
                                                placeholder="e.g., Pilot Deployments, Mentorship, CSR Grant, Co-R&D"
                                                value={industryCapForm.collaboration_interests}
                                                onChange={(e) => setIndustryCapForm({ ...industryCapForm, collaboration_interests: e.target.value })}
                                                className="w-full border rounded px-2.5 py-1.5 bg-background"
                                            />
                                        </div>
                                        <div className="flex flex-wrap gap-4 pt-1">
                                            {[
                                                { key: 'mentorship_available', label: 'Mentorship' },
                                                { key: 'funding_available', label: 'Funding / CSR' },
                                                { key: 'equipment_available', label: 'Equipment / Infra' },
                                                { key: 'api_access_available', label: 'APIs / Cloud' },
                                                { key: 'deployment_support', label: 'Field Deployment' },
                                            ].map((flag) => (
                                                <label key={flag.key} className="flex items-center gap-1.5 cursor-pointer">
                                                    <input
                                                        type="checkbox"
                                                        checked={Boolean(industryCapForm[flag.key as keyof typeof industryCapForm])}
                                                        onChange={(e) =>
                                                            setIndustryCapForm({
                                                                ...industryCapForm,
                                                                [flag.key]: e.target.checked,
                                                            })
                                                        }
                                                    />
                                                    {flag.label}
                                                </label>
                                            ))}
                                        </div>
                                        <button type="submit" className="px-3 py-1.5 bg-primary text-primary-foreground rounded font-medium">
                                            Save Industry Capabilities
                                        </button>
                                    </form>
                                ) : selectedOrg.industry_capability ? (
                                    <div className="text-xs space-y-1.5 text-muted-foreground">
                                        <div className="flex flex-wrap items-center justify-between gap-2 pb-1">
                                            <span className={`px-1.5 py-0.5 rounded text-[10px] border ${orgVerificationBadge(selectedOrg.industry_capability.verification_status || 'PENDING_VERIFICATION').cls}`}>
                                                {orgVerificationBadge(selectedOrg.industry_capability.verification_status || 'PENDING_VERIFICATION').label}
                                            </span>
                                            {isOfficer && selectedOrg.industry_capability.id && (
                                                <div className="flex items-center gap-1.5">
                                                    <button type="button" onClick={() => handleVerifyCapability('industry', selectedOrg.industry_capability!.id!, 'VERIFIED')} className="px-2 py-0.5 rounded bg-emerald-600 text-white text-[10px]">Verify</button>
                                                    <button type="button" onClick={() => handleVerifyCapability('industry', selectedOrg.industry_capability!.id!, 'REJECTED')} className="px-2 py-0.5 rounded border text-red-600 text-[10px]">Reject</button>
                                                </div>
                                            )}
                                        </div>
                                        <div><strong>Domains:</strong> {selectedOrg.industry_capability.domains.join(', ') || 'None'}</div>
                                        <div><strong>Tech Stack:</strong> {selectedOrg.industry_capability.tech_stack.join(', ') || 'None'}</div>
                                        {typeof selectedOrg.industry_capability.details?.services_capabilities === 'string' && (
                                            <div><strong>Services:</strong> {selectedOrg.industry_capability.details.services_capabilities}</div>
                                        )}
                                        {Array.isArray(selectedOrg.industry_capability.details?.collaboration_interests) &&
                                            selectedOrg.industry_capability.details.collaboration_interests.length > 0 && (
                                                <div>
                                                    <strong>Collaboration:</strong>{' '}
                                                    {(selectedOrg.industry_capability.details.collaboration_interests as string[]).join(', ')}
                                                </div>
                                            )}
                                        <div className="flex flex-wrap gap-1.5 pt-1">
                                            {selectedOrg.industry_capability.mentorship_available && <span className="px-2 py-0.5 rounded bg-emerald-100 text-emerald-800">Mentorship</span>}
                                            {selectedOrg.industry_capability.funding_available && <span className="px-2 py-0.5 rounded bg-emerald-100 text-emerald-800">Funding</span>}
                                            {selectedOrg.industry_capability.equipment_available && <span className="px-2 py-0.5 rounded bg-emerald-100 text-emerald-800">Equipment</span>}
                                            {selectedOrg.industry_capability.api_access_available && <span className="px-2 py-0.5 rounded bg-emerald-100 text-emerald-800">APIs / Cloud</span>}
                                            {selectedOrg.industry_capability.deployment_support && <span className="px-2 py-0.5 rounded bg-emerald-100 text-emerald-800">Deployment</span>}
                                        </div>
                                    </div>
                                ) : (
                                    <p className="text-xs text-muted-foreground">
                                        No industry capability profile added yet. Click <strong>Edit Capabilities</strong> to configure domains, tech stack, services, and collaboration support.
                                    </p>
                                )}
                            </div>
                        )}
                    </div>
                </div>
            )}
        </div>
    );
}

// ─── Tab 2: AISHE University Directory ───────────────────────────────────────

function AISHEUniversitiesTab({
    onRegisterFromAishe,
    onViewPartner,
}: {
    onRegisterFromAishe: (uni: AISHEUniversity) => void;
    onViewPartner: (orgId: number) => void;
}) {
    const [stats, setStats] = useState<AISHEStats | null>(null);
    const [detailUni, setDetailUni] = useState<AISHEUniversity | null>(null);
    const [detailLoading, setDetailLoading] = useState(false);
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
                            <button
                                type="button"
                                key={u.id}
                                onClick={() => {
                                    setDetailUni(u);
                                    setDetailLoading(true);
                                    api.get<AISHEUniversity>(`/api/v1/aishe/universities/${u.aishe_code}`)
                                        .then((r) => setDetailUni(r.data))
                                        .catch(() => {})
                                        .finally(() => setDetailLoading(false));
                                }}
                                className="w-full text-left bg-card border rounded-xl p-5 space-y-2 hover:border-primary hover:shadow-sm transition-all cursor-pointer"
                            >
                                <div className="flex items-start justify-between gap-2">
                                    <div className="flex items-center gap-1.5">
                                        <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-blue-50 text-blue-700 border border-blue-200 flex-shrink-0">
                                            {u.aishe_code}
                                        </span>
                                        {u.registered_organization_id && (
                                            <span className="text-[11px] px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-800 font-medium">
                                                Partner Registered
                                            </span>
                                        )}
                                    </div>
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
                            </button>
                        ))}
                    </div>
                    <Pagination page={page} total={data.total} pageSize={PAGE_SIZE} onChange={setPage} />

                    {/* AISHE University Detail Modal */}
                    {detailUni && (
                        <div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4">
                            <div className="bg-card border rounded-xl max-w-xl w-full p-6 space-y-4 shadow-xl">
                                <div className="flex items-start justify-between gap-3 border-b pb-3">
                                    <div>
                                        <span className="text-xs font-mono px-2 py-0.5 rounded bg-blue-50 text-blue-700 border border-blue-200">
                                            AISHE {detailUni.aishe_code}
                                        </span>
                                        <h3 className="text-lg font-bold mt-2">{detailUni.name}</h3>
                                    </div>
                                    <button onClick={() => setDetailUni(null)} className="p-1 rounded hover:bg-muted">
                                        <X className="h-5 w-5" />
                                    </button>
                                </div>

                                {detailLoading ? (
                                    <Spinner />
                                ) : (
                                    <div className="space-y-4 text-xs">
                                        <div className="bg-muted/30 border rounded-lg p-3.5 space-y-1.5">
                                            <div className="font-semibold text-foreground">Official AISHE Directory Information</div>
                                            <div className="grid grid-cols-2 gap-2 text-muted-foreground">
                                                <div><strong>State:</strong> {detailUni.state || '—'}</div>
                                                <div><strong>District:</strong> {detailUni.district || '—'}</div>
                                                <div><strong>Institution Type:</strong> {detailUni.university_type || '—'}</div>
                                                <div><strong>Established:</strong> {detailUni.establishment_year || '—'}</div>
                                                <div><strong>Location:</strong> {detailUni.location || '—'}</div>
                                                <div>
                                                    <strong>Website:</strong>{' '}
                                                    {detailUni.website ? (
                                                        <a href={detailUni.website.startsWith('http') ? detailUni.website : `https://${detailUni.website}`} target="_blank" rel="noreferrer" className="text-primary hover:underline inline-flex items-center gap-0.5">
                                                            {detailUni.website} <ExternalLink className="h-3 w-3" />
                                                        </a>
                                                    ) : 'Not listed in AISHE'}
                                                </div>
                                            </div>
                                        </div>

                                        <div className="border rounded-lg p-3.5 space-y-1.5">
                                            <div className="font-semibold text-foreground">Fixora Partner &amp; Capability Status</div>
                                            {detailUni.registered_organization_id ? (
                                                <p className="text-emerald-700">
                                                    Registered as Fixora Partner #{detailUni.registered_organization_id} (Status: <strong>{detailUni.registered_verification_status}</strong>).
                                                </p>
                                            ) : (
                                                <p className="text-muted-foreground">
                                                    Not yet registered as a Fixora Partner Organization. AISHE confirms directory identity only — departments, labs, and capabilities must be supplied during registration.
                                                </p>
                                            )}
                                        </div>

                                        <div className="flex flex-wrap justify-end gap-2 pt-2 border-t">
                                            <button onClick={() => setDetailUni(null)} className="px-3 py-1.5 border rounded-md">
                                                Close
                                            </button>
                                            {detailUni.registered_organization_id ? (
                                                <button
                                                    onClick={() => {
                                                        const orgId = detailUni.registered_organization_id!;
                                                        setDetailUni(null);
                                                        onViewPartner(orgId);
                                                    }}
                                                    className="px-4 py-1.5 bg-primary text-primary-foreground rounded-md font-medium"
                                                >
                                                    View Existing Partner Profile
                                                </button>
                                            ) : (
                                                <button
                                                    onClick={() => {
                                                        const selected = detailUni;
                                                        setDetailUni(null);
                                                        onRegisterFromAishe(selected);
                                                    }}
                                                    className="px-4 py-1.5 bg-primary text-primary-foreground rounded-md font-medium"
                                                >
                                                    Register as Partner
                                                </button>
                                            )}
                                        </div>
                                    </div>
                                )}
                            </div>
                        </div>
                    )}
                </>
            )}
        </div>
    );
}

// ─── Tab 3: AISHE College Directory ──────────────────────────────────────────

function AISHECollegesTab({
    onRegisterFromAisheCollege,
    onViewPartner,
}: {
    onRegisterFromAisheCollege: (col: AISHECollege) => void;
    onViewPartner: (orgId: number) => void;
}) {
    const [data, setData] = useState<PaginatedColleges | null>(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(false);
    const [detailCol, setDetailCol] = useState<AISHECollege | null>(null);
    const [detailLoading, setDetailLoading] = useState(false);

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
                            <button
                                type="button"
                                key={c.id}
                                onClick={() => {
                                    setDetailCol(c);
                                    setDetailLoading(true);
                                    api.get<AISHECollege>(`/api/v1/aishe/colleges/${c.aishe_code}`)
                                        .then((r) => setDetailCol(r.data))
                                        .catch(() => {})
                                        .finally(() => setDetailLoading(false));
                                }}
                                className="w-full text-left bg-card border rounded-xl p-5 space-y-2 hover:border-primary hover:shadow-sm transition-all cursor-pointer"
                            >
                                <div className="flex items-start justify-between gap-2">
                                    <div className="flex items-center gap-1.5">
                                        <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-indigo-50 text-indigo-700 border border-indigo-200 flex-shrink-0">
                                            {c.aishe_code}
                                        </span>
                                        {c.registered_organization_id && (
                                            <span className="text-[11px] px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-800 font-medium">
                                                Partner Registered
                                            </span>
                                        )}
                                    </div>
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
                            </button>
                        ))}
                    </div>
                    <Pagination page={page} total={data.total} pageSize={PAGE_SIZE} onChange={setPage} />

                    {/* AISHE College Detail Modal */}
                    {detailCol && (
                        <div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4">
                            <div className="bg-card border rounded-xl max-w-xl w-full p-6 space-y-4 shadow-xl">
                                <div className="flex items-start justify-between gap-3 border-b pb-3">
                                    <div>
                                        <span className="text-xs font-mono px-2 py-0.5 rounded bg-indigo-50 text-indigo-700 border border-indigo-200">
                                            AISHE College {detailCol.aishe_code}
                                        </span>
                                        <h3 className="text-lg font-bold mt-2">{detailCol.name}</h3>
                                    </div>
                                    <button onClick={() => setDetailCol(null)} className="p-1 rounded hover:bg-muted">
                                        <X className="h-5 w-5" />
                                    </button>
                                </div>

                                {detailLoading ? (
                                    <Spinner />
                                ) : (
                                    <div className="space-y-4 text-xs">
                                        <div className="bg-muted/30 border rounded-lg p-3.5 space-y-1.5">
                                            <div className="font-semibold text-foreground">Official AISHE College Information</div>
                                            <div className="grid grid-cols-2 gap-2 text-muted-foreground">
                                                <div><strong>State:</strong> {detailCol.state || '—'}</div>
                                                <div><strong>District:</strong> {detailCol.district || '—'}</div>
                                                <div><strong>College Type:</strong> {detailCol.college_type || '—'}</div>
                                                <div><strong>Management:</strong> {detailCol.management || '—'}</div>
                                                <div><strong>Parent University:</strong> {detailCol.reported_university_name || '—'}</div>
                                                <div><strong>Established:</strong> {detailCol.establishment_year || '—'}</div>
                                                <div><strong>Location:</strong> {detailCol.location || '—'}</div>
                                                <div>
                                                    <strong>Website:</strong>{' '}
                                                    {detailCol.website ? (
                                                        <a href={detailCol.website.startsWith('http') ? detailCol.website : `https://${detailCol.website}`} target="_blank" rel="noreferrer" className="text-primary hover:underline inline-flex items-center gap-0.5">
                                                            {detailCol.website} <ExternalLink className="h-3 w-3" />
                                                        </a>
                                                    ) : 'Not listed in AISHE'}
                                                </div>
                                            </div>
                                        </div>

                                        <div className="border rounded-lg p-3.5 space-y-1.5">
                                            <div className="font-semibold text-foreground">Fixora Partner &amp; Capability Status</div>
                                            {detailCol.registered_organization_id ? (
                                                <p className="text-emerald-700">
                                                    Registered as Fixora Partner #{detailCol.registered_organization_id} (Status: <strong>{detailCol.registered_verification_status}</strong>).
                                                </p>
                                            ) : (
                                                <p className="text-muted-foreground">
                                                    Not yet registered as a Fixora Partner Organization. AISHE confirms directory identity only — departments, labs, and capabilities must be supplied during registration.
                                                </p>
                                            )}
                                        </div>

                                        <div className="flex flex-wrap justify-end gap-2 pt-2 border-t">
                                            <button onClick={() => setDetailCol(null)} className="px-3 py-1.5 border rounded-md">
                                                Close
                                            </button>
                                            {detailCol.registered_organization_id ? (
                                                <button
                                                    onClick={() => {
                                                        const orgId = detailCol.registered_organization_id!;
                                                        setDetailCol(null);
                                                        onViewPartner(orgId);
                                                    }}
                                                    className="px-4 py-1.5 bg-primary text-primary-foreground rounded-md font-medium"
                                                >
                                                    View Existing Partner Profile
                                                </button>
                                            ) : (
                                                <button
                                                    onClick={() => {
                                                        const selected = detailCol;
                                                        setDetailCol(null);
                                                        onRegisterFromAisheCollege(selected);
                                                    }}
                                                    className="px-4 py-1.5 bg-primary text-primary-foreground rounded-md font-medium"
                                                >
                                                    Register as Partner
                                                </button>
                                            )}
                                        </div>
                                    </div>
                                )}
                            </div>
                        </div>
                    )}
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
    const [searchParams, setSearchParams] = useSearchParams();
    const [activeTab, setActiveTab] = useState<TabId>('partners');
    const [prefillAisheUni, setPrefillAisheUni] = useState<AISHEUniversity | null>(null);
    const [prefillAisheCollege, setPrefillAisheCollege] = useState<AISHECollege | null>(null);
    const [openPartnerId, setOpenPartnerId] = useState<number | null>(null);

    useEffect(() => {
        const aisheCode = searchParams.get('aishe_code');
        if (aisheCode) {
            api.get<AISHEUniversity>(`/api/v1/aishe/universities/${aisheCode}`)
                .then((r) => {
                    if (r.data.registered_organization_id) {
                        setOpenPartnerId(r.data.registered_organization_id);
                    } else {
                        setPrefillAisheUni(r.data);
                    }
                    setActiveTab('partners');
                })
                .catch(() => {})
                .finally(() => {
                    setSearchParams({}, { replace: true });
                });
        }
    }, [searchParams, setSearchParams]);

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
            {activeTab === 'partners' && (
                <PartnerOrgsTab
                    prefillAisheUni={prefillAisheUni}
                    onClearPrefill={() => setPrefillAisheUni(null)}
                    prefillAisheCollege={prefillAisheCollege}
                    onClearPrefillCollege={() => setPrefillAisheCollege(null)}
                    openPartnerId={openPartnerId}
                    onClearOpenPartnerId={() => setOpenPartnerId(null)}
                />
            )}
            {activeTab === 'universities' && (
                <AISHEUniversitiesTab
                    onRegisterFromAishe={(uni) => {
                        setPrefillAisheUni(uni);
                        setActiveTab('partners');
                    }}
                    onViewPartner={(orgId) => {
                        setOpenPartnerId(orgId);
                        setActiveTab('partners');
                    }}
                />
            )}
            {activeTab === 'colleges' && (
                <AISHECollegesTab
                    onRegisterFromAisheCollege={(col) => {
                        setPrefillAisheCollege(col);
                        setActiveTab('partners');
                    }}
                    onViewPartner={(orgId) => {
                        setOpenPartnerId(orgId);
                        setActiveTab('partners');
                    }}
                />
            )}
        </div>
    );
}
