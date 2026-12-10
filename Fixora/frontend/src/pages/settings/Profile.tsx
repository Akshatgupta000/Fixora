import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import api from '@/services/api';
import { useAuthStore } from '@/store/auth';
import { toast } from 'sonner';

interface CommunityProfileData {
    profile: {
        bio: string | null;
        location: string | null;
        skills: string[];
        interests: string[];
        availability: string | null;
    };
    groups_joined: Array<{ id: number; name: string; category: string; my_role: string }>;
    projects_created: Array<{ id: number; title: string; status: string; progress_pct: number }>;
    projects_participated: Array<{ id: number; title: string; status: string; my_role: string }>;
    resource_contributions: Array<{ id: number; resource_name: string; project_id: number; project_title: string; quantity: number; status: string }>;
}

const cardSurface =
    'rounded-3xl border border-white/80 bg-white/90 shadow-[0_12px_32px_-12px_rgba(30,64,175,0.16)] backdrop-blur-sm';

export default function ProfilePage() {
    const { user, setUser } = useAuthStore();
    const [name, setName] = useState(user?.name ?? '');
    const [email, setEmail] = useState(user?.email ?? '');
    const [saving, setSaving] = useState(false);

    const [bio, setBio] = useState('');
    const [location, setLocation] = useState('');
    const [skillsText, setSkillsText] = useState('');
    const [interestsText, setInterestsText] = useState('');
    const [availability, setAvailability] = useState('');
    const [savingCommunity, setSavingCommunity] = useState(false);
    const [community, setCommunity] = useState<CommunityProfileData | null>(null);

    useEffect(() => {
        setName(user?.name ?? '');
        setEmail(user?.email ?? '');
    }, [user]);

    useEffect(() => {
        api.get<CommunityProfileData>('/api/v1/profile/community')
            .then((r) => {
                setCommunity(r.data);
                setBio(r.data.profile.bio ?? '');
                setLocation(r.data.profile.location ?? '');
                setSkillsText((r.data.profile.skills ?? []).join(', '));
                setInterestsText((r.data.profile.interests ?? []).join(', '));
                setAvailability(r.data.profile.availability ?? '');
            })
            .catch(() => {});
    }, []);

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        setSaving(true);
        try {
            const { data } = await api.patch('/api/v1/auth/profile', { name, email });
            setUser(data);
            toast.success('Profile updated!');
        } catch (err: unknown) {
            const detail = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
            toast.error(typeof detail === 'string' ? detail : 'Failed to update profile.');
        } finally {
            setSaving(false);
        }
    };

    const handleSaveCommunity = async (e: React.FormEvent) => {
        e.preventDefault();
        setSavingCommunity(true);
        try {
            await api.patch('/api/v1/profile/community', {
                bio: bio.trim() || null,
                location: location.trim() || null,
                skills: skillsText.split(',').map((s) => s.trim()).filter(Boolean),
                interests: interestsText.split(',').map((s) => s.trim()).filter(Boolean),
                availability: availability.trim() || null,
            });
            toast.success('Community & volunteer profile saved!');
        } catch {
            toast.error('Failed to save community profile.');
        } finally {
            setSavingCommunity(false);
        }
    };

    return (
        <div
            className="min-h-full px-4 py-6 sm:px-6 lg:px-8"
            style={{
                background: 'linear-gradient(180deg, #DBEAFE 0%, #E0F2FE 40%, #F0F9FF 75%, #EFF6FF 100%)',
            }}
        >
            <div className="mx-auto max-w-[1200px] space-y-6">
                <h1 className="font-serif text-3xl text-blue-950 sm:text-4xl">My Profile &amp; Contributions</h1>

                <div className="grid gap-6 lg:grid-cols-2">
                    {/* Account Settings */}
                    <div className={`${cardSurface} p-6`}>
                        <h2 className="mb-4 font-serif text-2xl text-blue-950">Account Information</h2>
                        <form onSubmit={handleSubmit} className="space-y-4">
                            <div>
                                <label className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-600">
                                    Full Name
                                </label>
                                <input
                                    type="text"
                                    value={name}
                                    onChange={(e) => setName(e.target.value)}
                                    required
                                    className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm"
                                />
                            </div>
                            <div>
                                <label className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-600">
                                    Email
                                </label>
                                <input
                                    type="email"
                                    value={email}
                                    onChange={(e) => setEmail(e.target.value)}
                                    required
                                    className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm"
                                />
                            </div>
                            <div>
                                <label className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-600">
                                    Platform Role
                                </label>
                                <input
                                    type="text"
                                    value={user?.role ?? ''}
                                    disabled
                                    className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm capitalize text-slate-500"
                                />
                            </div>
                            <button
                                type="submit"
                                disabled={saving}
                                className="rounded-full bg-blue-700 px-5 py-2 text-sm font-semibold text-white hover:bg-blue-800 disabled:opacity-50"
                            >
                                {saving ? 'Saving…' : 'Save Account'}
                            </button>
                        </form>
                    </div>

                    {/* Community & Volunteer Profile */}
                    <div className={`${cardSurface} p-6`}>
                        <h2 className="mb-4 font-serif text-2xl text-blue-950">Volunteer &amp; Skills Profile</h2>
                        <form onSubmit={handleSaveCommunity} className="space-y-3">
                            <div className="grid gap-3 sm:grid-cols-2">
                                <div>
                                    <label className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-600">
                                        Location
                                    </label>
                                    <input
                                        value={location}
                                        onChange={(e) => setLocation(e.target.value)}
                                        placeholder="City / Neighbourhood"
                                        className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm"
                                    />
                                </div>
                                <div>
                                    <label className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-600">
                                        Availability
                                    </label>
                                    <input
                                        value={availability}
                                        onChange={(e) => setAvailability(e.target.value)}
                                        placeholder="e.g. Weekends, 4 hrs/week"
                                        className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm"
                                    />
                                </div>
                            </div>
                            <div>
                                <label className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-600">
                                    Skills (comma-separated)
                                </label>
                                <input
                                    value={skillsText}
                                    onChange={(e) => setSkillsText(e.target.value)}
                                    placeholder="gardening, teaching, first-aid, web dev"
                                    className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm"
                                />
                            </div>
                            <div>
                                <label className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-600">
                                    Interests (comma-separated)
                                </label>
                                <input
                                    value={interestsText}
                                    onChange={(e) => setInterestsText(e.target.value)}
                                    placeholder="environment, education, road safety"
                                    className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm"
                                />
                            </div>
                            <div>
                                <label className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-600">
                                    Bio
                                </label>
                                <textarea
                                    rows={2}
                                    value={bio}
                                    onChange={(e) => setBio(e.target.value)}
                                    placeholder="Tell neighbours what causes you care about..."
                                    className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm"
                                />
                            </div>
                            <button
                                type="submit"
                                disabled={savingCommunity}
                                className="rounded-full bg-yellow-400 px-5 py-2 text-sm font-semibold text-slate-900 hover:bg-yellow-300 disabled:opacity-50"
                            >
                                {savingCommunity ? 'Saving…' : 'Save Volunteer Profile'}
                            </button>
                        </form>
                    </div>
                </div>

                {/* Activity & Contribution History */}
                {community && (
                    <div className="grid gap-6 md:grid-cols-3">
                        <section className={`${cardSurface} p-5`}>
                            <h3 className="font-serif text-xl text-blue-950">
                                Groups Joined ({community.groups_joined.length})
                            </h3>
                            <div className="mt-3 space-y-2 text-xs">
                                {community.groups_joined.map((g) => (
                                    <Link
                                        key={g.id}
                                        to={`/groups/${g.id}`}
                                        className="flex justify-between rounded-xl bg-blue-50/70 px-3 py-2 hover:bg-blue-100/70"
                                    >
                                        <span className="font-medium text-blue-950">{g.name}</span>
                                        <span className="capitalize text-blue-700">{g.my_role}</span>
                                    </Link>
                                ))}
                            </div>
                        </section>

                        <section className={`${cardSurface} p-5`}>
                            <h3 className="font-serif text-xl text-blue-950">
                                Projects ({community.projects_participated.length})
                            </h3>
                            <div className="mt-3 space-y-2 text-xs">
                                {community.projects_participated.map((p) => (
                                    <Link
                                        key={p.id}
                                        to={`/community-projects/${p.id}`}
                                        className="flex justify-between rounded-xl bg-blue-50/70 px-3 py-2 hover:bg-blue-100/70"
                                    >
                                        <span className="font-medium text-blue-950">{p.title}</span>
                                        <span className="capitalize text-blue-700">{p.my_role}</span>
                                    </Link>
                                ))}
                            </div>
                        </section>

                        <section className={`${cardSurface} p-5`}>
                            <h3 className="font-serif text-xl text-blue-950">
                                Resource Contributions ({community.resource_contributions.length})
                            </h3>
                            <div className="mt-3 space-y-2 text-xs">
                                {community.resource_contributions.map((c) => (
                                    <Link
                                        key={c.id}
                                        to={`/community-projects/${c.project_id}`}
                                        className="flex justify-between rounded-xl bg-blue-50/70 px-3 py-2 hover:bg-blue-100/70"
                                    >
                                        <span className="font-medium text-blue-950">
                                            {c.quantity} × {c.resource_name}
                                        </span>
                                        <span className="capitalize text-blue-700">{c.status}</span>
                                    </Link>
                                ))}
                            </div>
                        </section>
                    </div>
                )}
            </div>
        </div>
    );
}
