import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { toast } from 'sonner';
import { HandHelping, MapPin, Package, Sparkles, Users } from 'lucide-react';
import api from '@/services/api';

interface HomeFeed {
    volunteer_opportunities: Array<{
        id: number;
        title: string;
        location: string | null;
        category: string | null;
        required_volunteers: number;
        required_skills: string[];
        status: string;
    }>;
    projects_needing_resources: Array<{
        requirement_id: number;
        project_id: number;
        project_title: string;
        resource_name: string;
        resource_type: string;
        remaining: number;
        unit: string | null;
    }>;
    ai_recommendations: Array<{
        kind: string;
        is_ai_suggestion: boolean;
        project_id: number;
        title: string;
        reason: string;
    }>;
}

const cardSurface =
    'rounded-3xl border border-white/80 bg-white/90 shadow-[0_12px_32px_-12px_rgba(30,64,175,0.16)] backdrop-blur-sm';

export default function VolunteerPage() {
    const [feed, setFeed] = useState<HomeFeed | null>(null);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        api.get<HomeFeed>('/api/v1/community/home')
            .then((r) => setFeed(r.data))
            .catch(() => toast.error('Could not load volunteer opportunities.'))
            .finally(() => setLoading(false));
    }, []);

    return (
        <div
            className="min-h-full px-4 py-6 sm:px-6 lg:px-8"
            style={{
                background: 'linear-gradient(180deg, #DBEAFE 0%, #E0F2FE 40%, #F0F9FF 75%, #EFF6FF 100%)',
            }}
        >
            <div className="mx-auto max-w-[1440px] space-y-6">
                <header className="border-b border-blue-200/60 pb-5">
                    <span className="mb-2 inline-flex items-center gap-1.5 rounded-full bg-white/85 px-3 py-1 text-xs font-medium text-blue-900 ring-1 ring-blue-100">
                        <HandHelping className="h-3.5 w-3.5 text-blue-700" />
                        Volunteer &amp; Contribute
                    </span>
                    <h1 className="font-serif text-3xl text-blue-950 sm:text-4xl">
                        Lend Your Skills, Time &amp; Resources
                    </h1>
                    <p className="mt-1 text-sm text-slate-600">
                        Discover active community projects looking for volunteers and materials near you.
                    </p>
                </header>

                {loading ? (
                    <div className={`${cardSurface} p-10 text-center text-sm text-slate-600`}>
                        Loading opportunities…
                    </div>
                ) : (
                    <div className="grid gap-6 lg:grid-cols-3">
                        <div className="space-y-4 lg:col-span-2">
                            <h2 className="font-serif text-2xl text-blue-950">Open Volunteer Opportunities</h2>
                            {(feed?.volunteer_opportunities ?? []).length === 0 ? (
                                <div className={`${cardSurface} p-8 text-center text-sm text-slate-600`}>
                                    No open volunteer projects right now. Check{' '}
                                    <Link to="/community-projects" className="font-semibold text-blue-700 hover:underline">
                                        Projects
                                    </Link>{' '}
                                    to start one!
                                </div>
                            ) : (
                                <div className="grid gap-4 sm:grid-cols-2">
                                    {feed?.volunteer_opportunities.map((p) => (
                                        <Link
                                            key={p.id}
                                            to={`/community-projects/${p.id}`}
                                            className={`${cardSurface} block p-5 transition-all hover:-translate-y-0.5`}
                                        >
                                            <span className="rounded-full bg-blue-50 px-2.5 py-0.5 text-xs font-medium text-blue-800">
                                                {p.category || 'Community'}
                                            </span>
                                            <h3 className="mt-2.5 font-serif text-xl text-blue-950">{p.title}</h3>
                                            <div className="mt-3 flex flex-wrap gap-2 text-xs text-slate-600">
                                                <span className="inline-flex items-center gap-1">
                                                    <Users className="h-3.5 w-3.5 text-blue-600" />
                                                    Needs {p.required_volunteers || 'open'} volunteers
                                                </span>
                                                {p.location && (
                                                    <span className="inline-flex items-center gap-1">
                                                        <MapPin className="h-3.5 w-3.5 text-blue-600" />
                                                        {p.location}
                                                    </span>
                                                )}
                                            </div>
                                            {p.required_skills.length > 0 && (
                                                <div className="mt-3 flex flex-wrap gap-1">
                                                    {p.required_skills.map((s) => (
                                                        <span
                                                            key={s}
                                                            className="rounded-full bg-slate-100 px-2 py-0.5 text-[11px] text-slate-700"
                                                        >
                                                            {s}
                                                        </span>
                                                    ))}
                                                </div>
                                            )}
                                        </Link>
                                    ))}
                                </div>
                            )}

                            <h2 className="pt-4 font-serif text-2xl text-blue-950">Projects Needing Resources</h2>
                            {(feed?.projects_needing_resources ?? []).length === 0 ? (
                                <div className={`${cardSurface} p-6 text-sm text-slate-600`}>
                                    No open resource requirements right now.
                                </div>
                            ) : (
                                <div className="space-y-3">
                                    {feed?.projects_needing_resources.map((r) => (
                                        <Link
                                            key={r.requirement_id}
                                            to={`/community-projects/${r.project_id}`}
                                            className={`${cardSurface} flex items-center justify-between gap-4 p-4 hover:border-blue-300`}
                                        >
                                            <div className="flex items-center gap-3">
                                                <div className="flex h-10 w-10 items-center justify-center rounded-2xl bg-yellow-300/90 text-slate-900">
                                                    <Package className="h-5 w-5" />
                                                </div>
                                                <div>
                                                    <p className="font-medium text-blue-950">{r.resource_name}</p>
                                                    <p className="text-xs text-slate-500">
                                                        For {r.project_title} · {r.resource_type.replace(/_/g, ' ')}
                                                    </p>
                                                </div>
                                            </div>
                                            <span className="rounded-full bg-blue-50 px-3 py-1 text-xs font-semibold text-blue-800">
                                                {r.remaining} {r.unit || 'needed'}
                                            </span>
                                        </Link>
                                    ))}
                                </div>
                            )}
                        </div>

                        {/* AI Suggestions */}
                        <div className="space-y-4">
                            <section className={`${cardSurface} p-5`}>
                                <h2 className="flex items-center gap-2 font-serif text-xl text-blue-950">
                                    <Sparkles className="h-4 w-4 text-blue-600" /> AI Skill Matches
                                </h2>
                                <p className="mt-1 text-xs text-slate-500">
                                    AI-generated suggestions based on your profile skills.
                                </p>
                                <div className="mt-4 space-y-2.5">
                                    {(feed?.ai_recommendations ?? []).length === 0 ? (
                                        <p className="text-xs text-slate-500">
                                            Add skills in{' '}
                                            <Link to="/settings/profile" className="text-blue-700 underline">
                                                My Profile
                                            </Link>{' '}
                                            for personalized matches.
                                        </p>
                                    ) : (
                                        feed?.ai_recommendations.map((rec) => (
                                            <Link
                                                key={rec.project_id}
                                                to={`/community-projects/${rec.project_id}`}
                                                className="block rounded-2xl bg-blue-50/70 p-3 text-xs hover:bg-blue-100/70"
                                            >
                                                <p className="font-semibold text-blue-950">{rec.title}</p>
                                                <p className="mt-0.5 text-slate-600">{rec.reason}</p>
                                            </Link>
                                        ))
                                    )}
                                </div>
                            </section>
                        </div>
                    </div>
                )}
            </div>
        </div>
    );
}

