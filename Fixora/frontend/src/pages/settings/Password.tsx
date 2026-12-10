import { useState } from 'react';
import api from '@/services/api';
import { toast } from 'sonner';

export default function PasswordPage() {
    const [form, setForm] = useState({ current_password: '', password: '', password_confirmation: '' });
    const [saving, setSaving] = useState(false);

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        if (form.password !== form.password_confirmation) {
            toast.error('Passwords do not match.');
            return;
        }
        if (form.password.length < 8) {
            toast.error('Password must be at least 8 characters.');
            return;
        }
        setSaving(true);
        try {
            await api.put('/api/v1/auth/password', {
                current_password: form.current_password,
                password: form.password,
            });
            toast.success('Password changed successfully!');
            setForm({ current_password: '', password: '', password_confirmation: '' });
        } catch (err: unknown) {
            const detail = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
            toast.error(typeof detail === 'string' ? detail : 'Failed to change password.');
        } finally {
            setSaving(false);
        }
    };

    return (
        <div className="mx-auto max-w-xl space-y-6 px-4 py-6 sm:px-6 lg:px-8">
            <div className="border-b border-blue-200/50 pb-4">
                <h1 className="font-serif text-3xl tracking-tight text-blue-950 sm:text-4xl">
                    Account Security
                </h1>
                <p className="mt-1 text-sm text-slate-600">
                    Update your Fixora account password.
                </p>
            </div>
            <div className="rounded-3xl border border-white/85 bg-white/90 p-6 shadow-[0_12px_36px_-14px_rgba(30,64,175,0.15)] backdrop-blur-sm">
                <form onSubmit={handleSubmit} className="space-y-4">
                    {[
                        { id: 'current_password', label: 'Current Password', key: 'current_password' },
                        { id: 'password', label: 'New Password', key: 'password' },
                        { id: 'password_confirmation', label: 'Confirm New Password', key: 'password_confirmation' },
                    ].map(({ id, label, key }) => (
                        <div key={id}>
                            <label htmlFor={id} className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-600">{label}</label>
                            <input
                                id={id}
                                type="password"
                                required
                                value={form[key as keyof typeof form]}
                                onChange={(e) => setForm({ ...form, [key]: e.target.value })}
                                className="w-full rounded-xl border border-slate-200 bg-white px-3.5 py-2.5 text-sm focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500/20"
                            />
                        </div>
                    ))}
                    <button
                        type="submit"
                        disabled={saving}
                        className="rounded-full bg-blue-600 px-5 py-2.5 text-sm font-semibold text-white shadow-xs transition hover:bg-blue-700 disabled:opacity-50"
                    >
                        {saving ? 'Changing…' : 'Change password'}
                    </button>
                </form>
            </div>
        </div>
    );
}

