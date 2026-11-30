import { useCallback, useEffect, useState } from 'react';
import api from '@/services/api';
import { useAuthStore } from '@/store/auth';
import { useDebounce } from '@/hooks/useDebounce';
import { formatDateTime } from '@/lib/utils';
import { toast } from 'sonner';
import {
    AlertCircle,
    ChevronLeft,
    ChevronRight,
    RefreshCw,
    Search,
    Shield,
    UserCheck,
    UserCog,
    Users,
    UserX,
} from 'lucide-react';

interface ManagedUser {
    id: number;
    name: string;
    email: string;
    role: 'admin' | 'citizen' | string;
    is_active: boolean;
    email_verified_at: string | null;
    created_at: string | null;
    updated_at: string | null;
}

interface PaginatedUsers {
    items: ManagedUser[];
    total: number;
    page: number;
    page_size: number;
    total_pages: number;
}

interface PendingAction {
    type: 'role' | 'status';
    user: ManagedUser;
    nextRole?: 'admin' | 'citizen';
    nextActive?: boolean;
}

const PAGE_SIZE = 15;

export default function AdminUsersPage() {
    const { user: currentUser } = useAuthStore();
    const [data, setData] = useState<PaginatedUsers | null>(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);

    const [search, setSearch] = useState('');
    const [roleFilter, setRoleFilter] = useState('');
    const [page, setPage] = useState(1);
    const debouncedSearch = useDebounce(search, 350);

    const [selectedUser, setSelectedUser] = useState<ManagedUser | null>(null);
    const [pendingAction, setPendingAction] = useState<PendingAction | null>(null);
    const [submitting, setSubmitting] = useState(false);

    const loadUsers = useCallback(async () => {
        setLoading(true);
        setError(null);
        try {
            const params: Record<string, string | number> = {
                page,
                page_size: PAGE_SIZE,
            };
            if (debouncedSearch.trim()) params.search = debouncedSearch.trim();
            if (roleFilter) params.role = roleFilter;

            const res = await api.get<PaginatedUsers>('/api/v1/auth/users', { params });
            setData(res.data);
        } catch (err: unknown) {
            const detail = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
            const msg = typeof detail === 'string' ? detail : 'Failed to load users.';
            setError(msg);
            toast.error(msg);
        } finally {
            setLoading(false);
        }
    }, [page, debouncedSearch, roleFilter]);

    useEffect(() => {
        setPage(1);
    }, [debouncedSearch, roleFilter]);

    useEffect(() => {
        loadUsers();
    }, [loadUsers]);

    const handleConfirmAction = async () => {
        if (!pendingAction) return;
        setSubmitting(true);
        try {
            if (pendingAction.type === 'role' && pendingAction.nextRole) {
                const { data: updated } = await api.patch<ManagedUser>(
                    `/api/v1/auth/users/${pendingAction.user.id}/role`,
                    { role: pendingAction.nextRole }
                );
                toast.success(`Updated ${updated.name}'s role to ${updated.role}.`);
                if (selectedUser?.id === updated.id) setSelectedUser(updated);
            } else if (pendingAction.type === 'status' && pendingAction.nextActive !== undefined) {
                const { data: updated } = await api.patch<ManagedUser>(
                    `/api/v1/auth/users/${pendingAction.user.id}/status`,
                    { is_active: pendingAction.nextActive }
                );
                toast.success(
                    `${updated.name} has been ${updated.is_active ? 'activated' : 'deactivated'}.`
                );
                if (selectedUser?.id === updated.id) setSelectedUser(updated);
            }
            setPendingAction(null);
            await loadUsers();
        } catch (err: unknown) {
            const detail = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
            toast.error(typeof detail === 'string' ? detail : 'Action failed.');
        } finally {
            setSubmitting(false);
        }
    };

    const totalPages = data?.total_pages ?? 1;

    return (
        <div className="p-4 sm:p-8 space-y-6">
            <div className="flex flex-wrap items-center justify-between gap-4">
                <div>
                    <h1 className="text-2xl font-bold flex items-center gap-2">
                        <UserCog className="h-6 w-6" /> User Management
                    </h1>
                    <p className="text-sm text-muted-foreground mt-1">
                        Manage registered Citizen and Admin accounts, roles, and active status.
                    </p>
                </div>
                <div className="text-xs text-muted-foreground bg-muted px-3 py-1.5 rounded-md">
                    Active roles: <strong>Admin</strong> · <strong>Citizen</strong>
                </div>
            </div>

            {/* Search & Role Filter */}
            <div className="flex flex-wrap gap-3">
                <div className="relative flex-1 min-w-[220px]">
                    <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
                    <input
                        type="text"
                        placeholder="Search by name or email…"
                        value={search}
                        onChange={(e) => setSearch(e.target.value)}
                        className="w-full border rounded-md pl-9 pr-3 py-2 text-sm bg-background"
                    />
                </div>
                <select
                    value={roleFilter}
                    onChange={(e) => setRoleFilter(e.target.value)}
                    className="border rounded-md px-3 py-2 text-sm bg-background min-w-[160px]"
                >
                    <option value="">All Roles</option>
                    <option value="admin">Admin</option>
                    <option value="citizen">Citizen</option>
                </select>
            </div>

            {/* Content */}
            {loading ? (
                <div className="flex justify-center py-16">
                    <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary" />
                </div>
            ) : error ? (
                <div className="bg-card border border-red-200 rounded-xl p-10 text-center flex flex-col items-center gap-3 text-red-600">
                    <AlertCircle className="h-8 w-8" />
                    <p className="text-sm font-medium">{error}</p>
                    <button
                        onClick={loadUsers}
                        className="flex items-center gap-1.5 text-sm border border-red-300 px-3 py-1.5 rounded-md hover:bg-red-50"
                    >
                        <RefreshCw className="h-4 w-4" /> Retry
                    </button>
                </div>
            ) : !data || data.items.length === 0 ? (
                <div className="bg-card border rounded-xl p-12 text-center flex flex-col items-center gap-3 text-muted-foreground">
                    <Users className="h-10 w-10 opacity-30" />
                    <p className="text-sm">No users match your search criteria.</p>
                </div>
            ) : (
                <div className="bg-card border rounded-xl overflow-hidden">
                    <div className="overflow-x-auto">
                        <table className="w-full text-sm text-left">
                            <thead className="bg-muted/50 text-xs uppercase text-muted-foreground border-b">
                                <tr>
                                    <th className="px-4 py-3">User</th>
                                    <th className="px-4 py-3">Role</th>
                                    <th className="px-4 py-3">Status</th>
                                    <th className="px-4 py-3">Created</th>
                                    <th className="px-4 py-3 text-right">Actions</th>
                                </tr>
                            </thead>
                            <tbody className="divide-y">
                                {data.items.map((u) => {
                                    const isSelf = currentUser?.id === u.id;
                                    const nextRole: 'admin' | 'citizen' = u.role === 'admin' ? 'citizen' : 'admin';
                                    return (
                                        <tr key={u.id} className="hover:bg-muted/30">
                                            <td className="px-4 py-3">
                                                <button
                                                    type="button"
                                                    onClick={() => setSelectedUser(u)}
                                                    className="text-left hover:underline"
                                                >
                                                    <div className="font-medium flex items-center gap-1.5">
                                                        {u.name}
                                                        {isSelf && (
                                                            <span className="text-[10px] px-1.5 py-0.5 rounded bg-muted text-muted-foreground">
                                                                You
                                                            </span>
                                                        )}
                                                    </div>
                                                    <div className="text-xs text-muted-foreground">{u.email}</div>
                                                </button>
                                            </td>
                                            <td className="px-4 py-3">
                                                <span
                                                    className={`inline-flex items-center gap-1 text-xs px-2 py-0.5 rounded-full font-medium capitalize ${
                                                        u.role === 'admin'
                                                            ? 'bg-purple-100 text-purple-800'
                                                            : 'bg-blue-100 text-blue-800'
                                                    }`}
                                                >
                                                    {u.role === 'admin' && <Shield className="h-3 w-3" />}
                                                    {u.role}
                                                </span>
                                            </td>
                                            <td className="px-4 py-3">
                                                <span
                                                    className={`text-xs px-2 py-0.5 rounded-full font-medium ${
                                                        u.is_active
                                                            ? 'bg-green-100 text-green-800'
                                                            : 'bg-red-100 text-red-800'
                                                    }`}
                                                >
                                                    {u.is_active ? 'Active' : 'Inactive'}
                                                </span>
                                            </td>
                                            <td className="px-4 py-3 text-xs text-muted-foreground whitespace-nowrap">
                                                {u.created_at ? formatDateTime(u.created_at) : '—'}
                                            </td>
                                            <td className="px-4 py-3 text-right">
                                                <div className="inline-flex items-center gap-2">
                                                    <button
                                                        type="button"
                                                        disabled={isSelf}
                                                        title={isSelf ? 'Cannot change your own role' : undefined}
                                                        onClick={() =>
                                                            setPendingAction({ type: 'role', user: u, nextRole })
                                                        }
                                                        className="text-xs border px-2.5 py-1 rounded hover:bg-muted disabled:opacity-40 disabled:cursor-not-allowed"
                                                    >
                                                        Make {nextRole === 'admin' ? 'Admin' : 'Citizen'}
                                                    </button>
                                                    <button
                                                        type="button"
                                                        disabled={isSelf && u.is_active}
                                                        title={
                                                            isSelf && u.is_active
                                                                ? 'Cannot deactivate your own account'
                                                                : undefined
                                                        }
                                                        onClick={() =>
                                                            setPendingAction({
                                                                type: 'status',
                                                                user: u,
                                                                nextActive: !u.is_active,
                                                            })
                                                        }
                                                        className={`inline-flex items-center gap-1 text-xs border px-2.5 py-1 rounded disabled:opacity-40 disabled:cursor-not-allowed ${
                                                            u.is_active
                                                                ? 'border-red-200 text-red-600 hover:bg-red-50'
                                                                : 'border-green-200 text-green-700 hover:bg-green-50'
                                                        }`}
                                                    >
                                                        {u.is_active ? (
                                                            <>
                                                                <UserX className="h-3.5 w-3.5" /> Deactivate
                                                            </>
                                                        ) : (
                                                            <>
                                                                <UserCheck className="h-3.5 w-3.5" /> Activate
                                                            </>
                                                        )}
                                                    </button>
                                                </div>
                                            </td>
                                        </tr>
                                    );
                                })}
                            </tbody>
                        </table>
                    </div>

                    {/* Pagination */}
                    {totalPages > 1 && (
                        <div className="flex items-center justify-between px-4 py-3 border-t text-xs text-muted-foreground">
                            <span>
                                Page {page} of {totalPages} ({data.total} users)
                            </span>
                            <div className="flex items-center gap-1">
                                <button
                                    disabled={page === 1}
                                    onClick={() => setPage((p) => Math.max(1, p - 1))}
                                    className="p-1.5 rounded hover:bg-muted disabled:opacity-40"
                                >
                                    <ChevronLeft className="h-4 w-4" />
                                </button>
                                <button
                                    disabled={page >= totalPages}
                                    onClick={() => setPage((p) => p + 1)}
                                    className="p-1.5 rounded hover:bg-muted disabled:opacity-40"
                                >
                                    <ChevronRight className="h-4 w-4" />
                                </button>
                            </div>
                        </div>
                    )}
                </div>
            )}

            {/* User Detail Drawer/Card */}
            {selectedUser && (
                <div className="bg-card border rounded-xl p-5 space-y-2">
                    <div className="flex items-center justify-between">
                        <h2 className="font-semibold text-sm">User Details — {selectedUser.name}</h2>
                        <button
                            type="button"
                            onClick={() => setSelectedUser(null)}
                            className="text-xs text-muted-foreground hover:text-foreground"
                        >
                            Close
                        </button>
                    </div>
                    <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
                        <div>
                            <span className="text-muted-foreground">Email:</span>{' '}
                            <span className="font-medium">{selectedUser.email}</span>
                        </div>
                        <div>
                            <span className="text-muted-foreground">Role:</span>{' '}
                            <span className="font-medium capitalize">{selectedUser.role}</span>
                        </div>
                        <div>
                            <span className="text-muted-foreground">Status:</span>{' '}
                            <span className="font-medium">
                                {selectedUser.is_active ? 'Active' : 'Inactive'}
                            </span>
                        </div>
                    </div>
                </div>
            )}

            {/* Confirmation Modal */}
            {pendingAction && (
                <div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4">
                    <div className="bg-card border rounded-xl max-w-md w-full p-6 space-y-4 shadow-xl">
                        <h3 className="font-semibold text-base">
                            {pendingAction.type === 'role'
                                ? 'Confirm Role Change'
                                : pendingAction.nextActive
                                  ? 'Confirm Account Activation'
                                  : 'Confirm Account Deactivation'}
                        </h3>
                        <p className="text-sm text-muted-foreground">
                            {pendingAction.type === 'role'
                                ? `Are you sure you want to change ${pendingAction.user.name} (${pendingAction.user.email}) from ${pendingAction.user.role} to ${pendingAction.nextRole}?`
                                : `Are you sure you want to ${
                                      pendingAction.nextActive ? 'activate' : 'deactivate'
                                  } ${pendingAction.user.name} (${pendingAction.user.email})?`}
                        </p>
                        <div className="flex justify-end gap-2">
                            <button
                                type="button"
                                disabled={submitting}
                                onClick={() => setPendingAction(null)}
                                className="border px-4 py-2 rounded-md text-sm"
                            >
                                Cancel
                            </button>
                            <button
                                type="button"
                                disabled={submitting}
                                onClick={handleConfirmAction}
                                className="bg-primary text-primary-foreground px-4 py-2 rounded-md text-sm font-medium disabled:opacity-50"
                            >
                                {submitting ? 'Applying…' : 'Confirm'}
                            </button>
                        </div>
                    </div>
                </div>
            )}
        </div>
    );
}
