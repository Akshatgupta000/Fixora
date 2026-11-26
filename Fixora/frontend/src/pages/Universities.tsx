import { useEffect, useState } from 'react';
import api from '@/services/api';
import { useAuthStore } from '@/store/auth';
import { Organization } from '@/types/civic';
import { toast } from 'sonner';
import { GraduationCap, Building2, FlaskConical, Plus, Sparkles } from 'lucide-react';

export default function UniversitiesPage() {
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

    const loadOrgs = () => {
        setLoading(true);
        api.get('/api/v1/organizations')
            .then((r) => setOrgs(r.data))
            .catch(() => toast.error('Failed to load organizations'))
            .finally(() => setLoading(false));
    };

    useEffect(() => {
        loadOrgs();
    }, []);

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
        <div className="p-8 space-y-6">
            <div className="flex flex-wrap items-center justify-between gap-4">
                <div>
                    <h1 className="text-2xl font-bold flex items-center gap-2">
                        <GraduationCap className="h-6 w-6 text-primary" /> Universities & Industry Partners
                    </h1>
                    <p className="text-sm text-muted-foreground">
                        Academic departments, faculty expertise, research labs, and industry capabilities connected to civic challenges.
                    </p>
                </div>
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
                <div className="flex justify-center py-12">
                    <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary" />
                </div>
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
                                    <strong>Faculty:</strong> {org.faculty_profiles.map((f) => `${f.name} (${f.designation})`).join(', ')}
                                </div>
                            )}
                            {org.laboratories.length > 0 && (
                                <div className="text-xs text-muted-foreground flex items-center gap-1">
                                    <FlaskConical className="h-3.5 w-3.5" />
                                    <span><strong>Labs:</strong> {org.laboratories.map((l) => l.name).join(', ')}</span>
                                </div>
                            )}
                        </div>
                    ))}
                </div>
            )}
        </div>
    );
}

