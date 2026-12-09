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
        <div className="p-8 max-w-lg">
            <h1 className="text-2xl font-bold mb-6">Change Password</h1>
            <div className="bg-card border rounded-xl p-6">
                <form onSubmit={handleSubmit} className="space-y-4">
                    {[
                        { id: 'current_password', label: 'Current Password', key: 'current_password' },
                        { id: 'password', label: 'New Password', key: 'password' },
                        { id: 'password_confirmation', label: 'Confirm New Password', key: 'password_confirmation' },
                    ].map(({ id, label, key }) => (
                        <div key={id}>
                            <label htmlFor={id} className="block text-sm font-medium mb-1">{label}</label>
                            <input
                                id={id}
                                type="password"
                                required
                                value={form[key as keyof typeof form]}
                                onChange={(e) => setForm({ ...form, [key]: e.target.value })}
                                className="w-full border rounded-md px-3 py-2 text-sm bg-background focus:outline-none focus:ring-2 focus:ring-ring"
                            />
                        </div>
                    ))}
                    <button
                        type="submit"
                        disabled={saving}
                        className="bg-primary text-primary-foreground px-4 py-2 rounded-md text-sm font-medium hover:bg-primary/90 disabled:opacity-50 transition-colors"
                    >
                        {saving ? 'Changing…' : 'Change password'}
                    </button>
                </form>
            </div>
        </div>
    );
}

