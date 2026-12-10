import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Eye, EyeOff, Users } from 'lucide-react';
import { useAuthStore, type AuthUser } from '@/store/auth';
import api from '@/services/api';
import { toast } from 'sonner';

interface RegisterResponse {
    access_token: string;
    token_type: string;
    user: AuthUser;
}

const cardSurface =
    'rounded-3xl border border-white/80 bg-white/90 shadow-[0_12px_36px_-12px_rgba(30,64,175,0.20)] backdrop-blur-sm';

export default function RegisterPage() {
    const setUser = useAuthStore((s) => s.setUser);
    const setToken = useAuthStore((s) => s.setToken);
    const navigate = useNavigate();
    const [name, setName] = useState('');
    const [email, setEmail] = useState('');
    const [password, setPassword] = useState('');
    const [confirmPassword, setConfirmPassword] = useState('');
    const [showPassword, setShowPassword] = useState(false);
    const [error, setError] = useState<string | null>(null);
    const [loading, setLoading] = useState(false);

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        if (loading) return;
        setError(null);

        if (!name.trim()) {
            setError('Please enter your full name.');
            return;
        }
        if (password.length < 8) {
            setError('Password must be at least 8 characters.');
            return;
        }
        if (!/[a-zA-Z]/.test(password) || !/\d/.test(password)) {
            setError('Password must contain at least one letter and one number.');
            return;
        }
        if (password !== confirmPassword) {
            setError('Passwords do not match.');
            return;
        }

        setLoading(true);
        try {
            const { data } = await api.post<RegisterResponse>('/api/v1/auth/register', {
                name: name.trim(),
                email: email.trim().toLowerCase(),
                password,
            });
            setToken(data.access_token);
            setUser(data.user);
            toast.success('Account created! Welcome to Fixora.');
            navigate('/dashboard', { replace: true });
        } catch (err: unknown) {
            const detail = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
            let text = 'Registration failed. Please try again.';
            if (typeof detail === 'string') {
                text = detail;
            } else if (Array.isArray(detail) && detail[0]?.msg) {
                text = detail[0].msg;
            }
            setError(text);
            toast.error(text);
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className={`mx-auto max-w-md p-8 motion-safe:animate-[landing-rise_0.3s_ease-out_both] ${cardSurface}`}>
            <div className="mb-6 flex items-start gap-3">
                <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl bg-blue-50 text-blue-700 ring-1 ring-blue-100">
                    <Users className="h-5 w-5" />
                </div>
                <div>
                    <h2 className="font-serif text-2xl font-normal text-blue-950">Create a Citizen account</h2>
                    <p className="mt-0.5 text-xs text-slate-600 sm:text-sm">
                        Join Fixora to report and track civic issues
                    </p>
                </div>
            </div>

            {error && (
                <div
                    role="alert"
                    className="mb-4 rounded-2xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-sm text-rose-700"
                >
                    {error}
                </div>
            )}

            <form onSubmit={handleSubmit} className="space-y-4">
                <div>
                    <label
                        className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-slate-600"
                        htmlFor="register-name"
                    >
                        Full name
                    </label>
                    <input
                        id="register-name"
                        type="text"
                        autoComplete="name"
                        required
                        value={name}
                        onChange={(e) => setName(e.target.value)}
                        className="w-full rounded-xl border border-slate-200 bg-white px-3.5 py-2.5 text-sm text-slate-900 transition-colors focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500/20"
                        placeholder="Your full name"
                    />
                </div>
                <div>
                    <label
                        className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-slate-600"
                        htmlFor="register-email"
                    >
                        Email address
                    </label>
                    <input
                        id="register-email"
                        type="email"
                        autoComplete="email"
                        required
                        value={email}
                        onChange={(e) => setEmail(e.target.value)}
                        className="w-full rounded-xl border border-slate-200 bg-white px-3.5 py-2.5 text-sm text-slate-900 transition-colors focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500/20"
                        placeholder="you@example.com"
                    />
                </div>
                <div>
                    <label
                        className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-slate-600"
                        htmlFor="register-password"
                    >
                        Password
                    </label>
                    <div className="relative">
                        <input
                            id="register-password"
                            type={showPassword ? 'text' : 'password'}
                            autoComplete="new-password"
                            required
                            value={password}
                            onChange={(e) => setPassword(e.target.value)}
                            className="w-full rounded-xl border border-slate-200 bg-white px-3.5 py-2.5 pr-10 text-sm text-slate-900 transition-colors focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500/20"
                            placeholder="At least 8 characters (letters + numbers)"
                        />
                        <button
                            type="button"
                            onClick={() => setShowPassword((prev) => !prev)}
                            aria-label={showPassword ? 'Hide password' : 'Show password'}
                            className="absolute inset-y-0 right-0 flex items-center px-3 text-slate-400 hover:text-slate-700"
                        >
                            {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                        </button>
                    </div>
                </div>
                <div>
                    <label
                        className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-slate-600"
                        htmlFor="register-confirm"
                    >
                        Confirm password
                    </label>
                    <input
                        id="register-confirm"
                        type={showPassword ? 'text' : 'password'}
                        autoComplete="new-password"
                        required
                        value={confirmPassword}
                        onChange={(e) => setConfirmPassword(e.target.value)}
                        className="w-full rounded-xl border border-slate-200 bg-white px-3.5 py-2.5 text-sm text-slate-900 transition-colors focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500/20"
                        placeholder="Re-enter your password"
                    />
                </div>
                <button
                    type="submit"
                    disabled={loading}
                    className="w-full rounded-full bg-yellow-400 py-2.5 text-sm font-semibold text-slate-900 shadow-sm transition-all hover:bg-yellow-300 disabled:cursor-not-allowed disabled:opacity-50"
                >
                    {loading ? 'Creating account…' : 'Create Citizen Account'}
                </button>
            </form>

            <p className="mt-6 text-center text-sm text-slate-600">
                Already have an account?{' '}
                <Link to="/login" className="font-semibold text-blue-700 hover:underline">
                    Sign in
                </Link>
            </p>
        </div>
    );
}
