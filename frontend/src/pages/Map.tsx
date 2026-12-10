import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { MapContainer, TileLayer } from 'react-leaflet';
import 'leaflet/dist/leaflet.css';
import L from 'leaflet';
import {
    AlertTriangle,
    CheckCircle2,
    Filter,
    List,
    MapPin,
    RotateCcw,
    Search,
    ShieldAlert,
    SlidersHorizontal,
    X,
} from 'lucide-react';
import api from '@/services/api';
import { ErrorState } from '@/components/ui/FixoraUI';
import { capitalize } from '@/lib/utils';
import {
    ClusteredMarkersLayer,
    HeatmapLayer,
    MapControlsOverlay,
    MapViewController,
    UserLocationMarker,
} from '@/components/map/MapLayers';
import { IssueSidePanel } from '@/components/map/IssueSidePanel';
import {
    DEFAULT_MAP_FILTERS,
    parseIssueDate,
    type DateRangePreset,
    type MapFeedback,
    type MapFilters,
} from '@/components/map/types';

// Fix default marker icons for bundled environments
// @ts-expect-error Leaflet internal icon URL property
delete L.Icon.Default.prototype._getIconUrl;
L.Icon.Default.mergeOptions({
    iconRetinaUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-icon-2x.png',
    iconUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-icon.png',
    shadowUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-shadow.png',
});

const RESOLVED_STATUSES = new Set(['resolved', 'implemented', 'addressed']);

export default function MapPage() {
    const [points, setPoints] = useState<MapFeedback[]>([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);
    const [permissionDenied, setPermissionDenied] = useState(false);

    const [filters, setFilters] = useState<MapFilters>(DEFAULT_MAP_FILTERS);
    const [showFilters, setShowFilters] = useState(false);
    const [showHeatmap, setShowHeatmap] = useState(false);
    const [selectedIssue, setSelectedIssue] = useState<MapFeedback | null>(null);
    const [mobilePanelOpen, setMobilePanelOpen] = useState(false);

    const [locating, setLocating] = useState(false);
    const [geoError, setGeoError] = useState<string | null>(null);
    const [userLocation, setUserLocation] = useState<{
        lat: number;
        lng: number;
        accuracy: number;
    } | null>(null);

    const [isFullscreen, setIsFullscreen] = useState(false);
    const stageRef = useRef<HTMLDivElement | null>(null);

    const fetchMapFeedback = useCallback(async () => {
        setLoading(true);
        setError(null);
        setPermissionDenied(false);
        try {
            const res = await api.get<MapFeedback[]>('/api/v1/map/feedback');
            setPoints(Array.isArray(res.data) ? res.data : []);
        } catch (err: unknown) {
            const status = (err as { response?: { status?: number } })?.response?.status;
            if (status === 401 || status === 403) {
                setPermissionDenied(true);
            } else {
                setError('Unable to load civic issue map data. Please check your connection and retry.');
            }
        } finally {
            setLoading(false);
        }
    }, []);

    useEffect(() => {
        fetchMapFeedback();
    }, [fetchMapFeedback]);

    useEffect(() => {
        const handleFullscreenChange = () => {
            setIsFullscreen(Boolean(document.fullscreenElement));
        };
        document.addEventListener('fullscreenchange', handleFullscreenChange);
        return () => document.removeEventListener('fullscreenchange', handleFullscreenChange);
    }, []);

    const departmentOptions = useMemo(() => {
        const set = new Set<string>();
        for (const pt of points) {
            if (pt.department_assigned) set.add(pt.department_assigned);
        }
        return Array.from(set).sort((a, b) => a.localeCompare(b));
    }, [points]);

    const statusOptions = useMemo(() => {
        const set = new Set<string>();
        for (const pt of points) {
            if (pt.status) set.add(pt.status);
        }
        return Array.from(set).sort((a, b) => a.localeCompare(b));
    }, [points]);

    const filteredPoints = useMemo(() => {
        const query = filters.search.trim().toLowerCase();
        const now = Date.now();
        const daysMs =
            filters.dateRange === '7d'
                ? 7 * 86400_000
                : filters.dateRange === '30d'
                  ? 30 * 86400_000
                  : filters.dateRange === '90d'
                    ? 90 * 86400_000
                    : null;

        const fromTime = filters.dateFrom ? new Date(`${filters.dateFrom}T00:00:00`).getTime() : null;
        const toTime = filters.dateTo ? new Date(`${filters.dateTo}T23:59:59`).getTime() : null;

        return points.filter((pt) => {
            if (query) {
                const hay = [
                    pt.title,
                    pt.location ?? '',
                    pt.department_assigned ?? '',
                    ...(pt.analysis?.keywords ?? []),
                ]
                    .join(' ')
                    .toLowerCase();
                if (!hay.includes(query)) return false;
            }
            if (filters.department !== 'all' && pt.department_assigned !== filters.department) {
                return false;
            }
            if (filters.status !== 'all' && pt.status !== filters.status) {
                return false;
            }
            if (
                filters.urgency !== 'all' &&
                (pt.urgency_level ?? '').toLowerCase() !== filters.urgency
            ) {
                return false;
            }
            if (
                filters.sentiment !== 'all' &&
                (pt.sentiment ?? '').toLowerCase() !== filters.sentiment
            ) {
                return false;
            }
            if (daysMs !== null || fromTime !== null || toTime !== null) {
                const d = parseIssueDate(pt.created_at);
                if (!d) return false;
                const ts = d.getTime();
                if (daysMs !== null && now - ts > daysMs) return false;
                if (filters.dateRange === 'custom') {
                    if (fromTime !== null && ts < fromTime) return false;
                    if (toTime !== null && ts > toTime) return false;
                }
            }
            return true;
        });
    }, [points, filters]);

    // Keep selectedIssue synced with filteredPoints
    useEffect(() => {
        if (selectedIssue && !filteredPoints.some((p) => p.id === selectedIssue.id)) {
            setSelectedIssue(null);
        }
    }, [filteredPoints, selectedIssue]);

    const activeFilterCount = useMemo(() => {
        let count = 0;
        if (filters.search.trim()) count++;
        if (filters.department !== 'all') count++;
        if (filters.status !== 'all') count++;
        if (filters.urgency !== 'all') count++;
        if (filters.sentiment !== 'all') count++;
        if (filters.dateRange !== 'all') count++;
        return count;
    }, [filters]);

    const analytics = useMemo(() => {
        let highUrgency = 0;
        let resolved = 0;
        const deptCounts = new Map<string, number>();

        for (const pt of filteredPoints) {
            const urg = (pt.urgency_level ?? '').toLowerCase();
            if (urg === 'critical' || urg === 'high') highUrgency++;
            if (RESOLVED_STATUSES.has((pt.status ?? '').toLowerCase())) resolved++;
            const dept = pt.department_assigned || 'Unassigned';
            deptCounts.set(dept, (deptCounts.get(dept) ?? 0) + 1);
        }

        const topDepartments = Array.from(deptCounts.entries())
            .sort((a, b) => b[1] - a[1])
            .slice(0, 4);

        return {
            total: filteredPoints.length,
            highUrgency,
            resolved,
            topDepartments,
        };
    }, [filteredPoints]);

    const handleSelectIssue = useCallback((issue: MapFeedback) => {
        setSelectedIssue(issue);
        setMobilePanelOpen(true);
    }, []);

    const handleLocateMe = useCallback(() => {
        setGeoError(null);
        if (!('geolocation' in navigator)) {
            setGeoError('Geolocation is not supported by your browser.');
            return;
        }
        setLocating(true);
        navigator.geolocation.getCurrentPosition(
            (pos) => {
                setUserLocation({
                    lat: pos.coords.latitude,
                    lng: pos.coords.longitude,
                    accuracy: pos.coords.accuracy,
                });
                setLocating(false);
            },
            (err) => {
                setLocating(false);
                if (err.code === err.PERMISSION_DENIED) {
                    setGeoError('Location permission denied. Enable location access in your browser to center on your position.');
                } else {
                    setGeoError('Could not determine your current location.');
                }
            },
            { enableHighAccuracy: true, timeout: 8000 }
        );
    }, []);

    const handleToggleFullscreen = useCallback(async () => {
        try {
            if (!document.fullscreenElement && stageRef.current) {
                await stageRef.current.requestFullscreen();
            } else if (document.fullscreenElement) {
                await document.exitFullscreen();
            }
        } catch {
            // Ignore fullscreen API errors in restricted embeds
        }
    }, []);

    const clearFilters = useCallback(() => {
        setFilters(DEFAULT_MAP_FILTERS);
    }, []);

    if (loading) {
        return (
            <div className="flex h-[calc(100vh-3.5rem)] flex-col items-center justify-center gap-3 p-8 lg:h-screen">
                <div className="h-9 w-9 animate-spin rounded-full border-2 border-blue-200 border-t-blue-700" />
                <p className="text-sm font-medium text-slate-600 dark:text-slate-300">
                    Loading Civic Issue Intelligence Map…
                </p>
            </div>
        );
    }

    if (permissionDenied) {
        return (
            <div className="flex h-[calc(100vh-3.5rem)] items-center justify-center p-6 lg:h-screen">
                <div className="max-w-md rounded-3xl border border-amber-200 bg-white p-8 text-center shadow-sm dark:border-amber-900/60 dark:bg-slate-900">
                    <div className="mx-auto mb-3 flex h-12 w-12 items-center justify-center rounded-2xl bg-amber-50 text-amber-600 dark:bg-amber-950/50 dark:text-amber-400">
                        <ShieldAlert className="h-6 w-6" />
                    </div>
                    <h2 className="font-serif text-2xl text-blue-950 dark:text-slate-100">
                        Access Restricted
                    </h2>
                    <p className="mt-1.5 text-sm text-slate-600 dark:text-slate-400">
                        You do not have permission to view the civic issue map. Please sign in with an authorized account.
                    </p>
                </div>
            </div>
        );
    }

    if (error) {
        return (
            <div className="flex h-[calc(100vh-3.5rem)] items-center justify-center p-6 lg:h-screen">
                <div className="w-full max-w-md">
                    <ErrorState message={error} onRetry={fetchMapFeedback} />
                </div>
            </div>
        );
    }

    return (
        <div className="h-[calc(100vh-3.5rem)] w-full max-w-full p-2 sm:p-3 lg:h-screen lg:p-3">
        <div
            ref={stageRef}
            className="flex h-full w-full flex-col overflow-hidden rounded-3xl border border-blue-200/60 bg-slate-50 shadow-sm dark:border-slate-800 dark:bg-slate-950"
        >
            {/* Compact Top Intelligence Header & Analytics Strip */}
            <header className="border-b border-blue-200/60 bg-white/90 px-4 py-3 backdrop-blur-md sm:px-6 dark:border-slate-800 dark:bg-slate-900/90">
                <div className="flex flex-wrap items-center justify-between gap-3">
                    <div>
                        <h1 className="font-serif text-2xl tracking-tight text-blue-950 sm:text-3xl dark:text-slate-100">
                            Civic Issue Intelligence Map
                        </h1>
                        <p className="text-xs text-slate-600 dark:text-slate-400">
                            Geospatial monitoring of citizen reports, urgency clusters, and department response
                        </p>
                    </div>

                    {/* Live Filtered Analytics */}
                    <div className="flex flex-wrap items-center gap-2">
                        <div className="flex items-center gap-1.5 rounded-full border border-blue-100 bg-blue-50/70 px-3 py-1 text-xs font-medium text-blue-950 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200">
                            <MapPin className="h-3.5 w-3.5 text-blue-600 dark:text-blue-400" />
                            <span>
                                <strong>{analytics.total}</strong>
                                {activeFilterCount > 0 ? ` / ${points.length}` : ''} Mapped
                            </span>
                        </div>
                        <div className="flex items-center gap-1.5 rounded-full border border-orange-200/80 bg-orange-50/80 px-3 py-1 text-xs font-medium text-orange-900 dark:border-orange-900/60 dark:bg-orange-950/40 dark:text-orange-300">
                            <AlertTriangle className="h-3.5 w-3.5 text-orange-600 dark:text-orange-400" />
                            <span>
                                <strong>{analytics.highUrgency}</strong> High Urgency
                            </span>
                        </div>
                        <div className="flex items-center gap-1.5 rounded-full border border-emerald-200/80 bg-emerald-50/80 px-3 py-1 text-xs font-medium text-emerald-900 dark:border-emerald-900/60 dark:bg-emerald-950/40 dark:text-emerald-300">
                            <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600 dark:text-emerald-400" />
                            <span>
                                <strong>{analytics.resolved}</strong> Resolved
                            </span>
                        </div>
                    </div>
                </div>

                {/* Search + Filter Toggle + Department Distribution */}
                <div className="mt-2.5 flex flex-wrap items-center gap-2">
                    <div className="relative min-w-[200px] flex-1 sm:max-w-xs">
                        <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-slate-400" />
                        <input
                            type="search"
                            value={filters.search}
                            onChange={(e) => setFilters((f) => ({ ...f, search: e.target.value }))}
                            placeholder="Search title, location, or tag…"
                            aria-label="Search issues by title or location"
                            className="w-full rounded-full border border-slate-200 bg-white py-1.5 pl-8 pr-3 text-xs text-slate-800 placeholder:text-slate-400 focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500/20 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-100"
                        />
                    </div>

                    <button
                        type="button"
                        onClick={() => setShowFilters((v) => !v)}
                        aria-expanded={showFilters}
                        className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1.5 text-xs font-medium transition ${
                            showFilters || activeFilterCount > 0
                                ? 'border-blue-300 bg-blue-50 text-blue-800 dark:border-blue-700 dark:bg-blue-950/50 dark:text-blue-300'
                                : 'border-slate-200 bg-white text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200'
                        }`}
                    >
                        <SlidersHorizontal className="h-3.5 w-3.5" />
                        Filters
                        {activeFilterCount > 0 && (
                            <span className="inline-flex h-4 min-w-4 items-center justify-center rounded-full bg-blue-600 px-1 text-[10px] font-bold text-white">
                                {activeFilterCount}
                            </span>
                        )}
                    </button>

                    {activeFilterCount > 0 && (
                        <button
                            type="button"
                            onClick={clearFilters}
                            className="inline-flex items-center gap-1 rounded-full px-2.5 py-1.5 text-xs font-medium text-rose-700 transition hover:bg-rose-50 dark:text-rose-400 dark:hover:bg-rose-950/40"
                        >
                            <RotateCcw className="h-3 w-3" />
                            Clear all
                        </button>
                    )}

                    {/* Department Distribution Pills */}
                    {analytics.topDepartments.length > 0 && (
                        <div className="hidden items-center gap-1.5 overflow-x-auto xl:ml-auto xl:flex">
                            <span className="text-[11px] font-medium text-slate-400">Depts:</span>
                            {analytics.topDepartments.map(([dept, count]) => {
                                const isActive = filters.department === dept;
                                return (
                                    <button
                                        key={dept}
                                        type="button"
                                        onClick={() =>
                                            setFilters((f) => ({
                                                ...f,
                                                department: isActive ? 'all' : dept,
                                            }))
                                        }
                                        className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-[11px] font-medium transition ${
                                            isActive
                                                ? 'bg-blue-700 text-white'
                                                : 'bg-slate-100 text-slate-700 hover:bg-blue-50 hover:text-blue-800 dark:bg-slate-800 dark:text-slate-300'
                                        }`}
                                    >
                                        <span className="max-w-[110px] truncate">{dept}</span>
                                        <span className="opacity-75">({count})</span>
                                    </button>
                                );
                            })}
                        </div>
                    )}

                    {/* Mobile Issues Drawer Toggle */}
                    <button
                        type="button"
                        onClick={() => setMobilePanelOpen((v) => !v)}
                        className="ml-auto inline-flex items-center gap-1.5 rounded-full border border-blue-200 bg-blue-50 px-3 py-1.5 text-xs font-semibold text-blue-800 lg:hidden dark:border-blue-800 dark:bg-blue-950/50 dark:text-blue-300"
                    >
                        <List className="h-3.5 w-3.5" />
                        Issues ({filteredPoints.length})
                    </button>
                </div>

                {/* Expandable Multi-Facet Filter Bar */}
                {showFilters && (
                    <div className="mt-2.5 grid grid-cols-2 gap-2 rounded-2xl border border-blue-100 bg-blue-50/40 p-2.5 sm:grid-cols-3 lg:grid-cols-6 dark:border-slate-800 dark:bg-slate-800/60">
                        <select
                            aria-label="Filter by department"
                            value={filters.department}
                            onChange={(e) => setFilters((f) => ({ ...f, department: e.target.value }))}
                            className="rounded-xl border border-slate-200 bg-white px-2.5 py-1.5 text-xs text-slate-800 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
                        >
                            <option value="all">All Departments</option>
                            {departmentOptions.map((dept) => (
                                <option key={dept} value={dept}>
                                    {dept}
                                </option>
                            ))}
                        </select>

                        <select
                            aria-label="Filter by status"
                            value={filters.status}
                            onChange={(e) => setFilters((f) => ({ ...f, status: e.target.value }))}
                            className="rounded-xl border border-slate-200 bg-white px-2.5 py-1.5 text-xs text-slate-800 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
                        >
                            <option value="all">All Statuses</option>
                            {statusOptions.map((st) => (
                                <option key={st} value={st}>
                                    {capitalize(st.replace(/_/g, ' '))}
                                </option>
                            ))}
                        </select>

                        <select
                            aria-label="Filter by urgency"
                            value={filters.urgency}
                            onChange={(e) => setFilters((f) => ({ ...f, urgency: e.target.value }))}
                            className="rounded-xl border border-slate-200 bg-white px-2.5 py-1.5 text-xs text-slate-800 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
                        >
                            <option value="all">All Urgencies</option>
                            <option value="critical">Critical</option>
                            <option value="high">High</option>
                            <option value="medium">Medium</option>
                            <option value="low">Low</option>
                        </select>

                        <select
                            aria-label="Filter by sentiment"
                            value={filters.sentiment}
                            onChange={(e) => setFilters((f) => ({ ...f, sentiment: e.target.value }))}
                            className="rounded-xl border border-slate-200 bg-white px-2.5 py-1.5 text-xs text-slate-800 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
                        >
                            <option value="all">All Sentiments</option>
                            <option value="negative">Negative</option>
                            <option value="neutral">Neutral</option>
                            <option value="positive">Positive</option>
                        </select>

                        <select
                            aria-label="Filter by date range"
                            value={filters.dateRange}
                            onChange={(e) =>
                                setFilters((f) => ({
                                    ...f,
                                    dateRange: e.target.value as DateRangePreset,
                                }))
                            }
                            className="rounded-xl border border-slate-200 bg-white px-2.5 py-1.5 text-xs text-slate-800 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
                        >
                            <option value="all">All Dates</option>
                            <option value="7d">Last 7 days</option>
                            <option value="30d">Last 30 days</option>
                            <option value="90d">Last 90 days</option>
                            <option value="custom">Custom range</option>
                        </select>

                        {filters.dateRange === 'custom' && (
                            <div className="col-span-2 flex items-center gap-1.5 sm:col-span-1 lg:col-span-1">
                                <input
                                    type="date"
                                    aria-label="From date"
                                    value={filters.dateFrom}
                                    onChange={(e) =>
                                        setFilters((f) => ({ ...f, dateFrom: e.target.value }))
                                    }
                                    className="w-full rounded-xl border border-slate-200 bg-white px-2 py-1 text-[11px] dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
                                />
                                <input
                                    type="date"
                                    aria-label="To date"
                                    value={filters.dateTo}
                                    onChange={(e) =>
                                        setFilters((f) => ({ ...f, dateTo: e.target.value }))
                                    }
                                    className="w-full rounded-xl border border-slate-200 bg-white px-2 py-1 text-[11px] dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
                                />
                            </div>
                        )}
                    </div>
                )}
            </header>

            {/* Geolocation permission warning */}
            {geoError && (
                <div className="flex items-center justify-between gap-2 border-b border-amber-200 bg-amber-50 px-4 py-2 text-xs text-amber-800 dark:border-amber-900/60 dark:bg-amber-950/60 dark:text-amber-300">
                    <span>{geoError}</span>
                    <button
                        type="button"
                        onClick={() => setGeoError(null)}
                        aria-label="Dismiss location warning"
                        className="rounded-full p-0.5 hover:bg-amber-200/60"
                    >
                        <X className="h-3.5 w-3.5" />
                    </button>
                </div>
            )}

            {/* Main Map + Issue Detail Side Panel */}
            <div className="relative flex min-h-0 min-w-0 flex-1 overflow-hidden">
                <div className="relative min-h-0 min-w-0 flex-1 overflow-hidden">
                    <MapContainer
                        center={[22.5937, 78.9629]}
                        zoom={5}
                        minZoom={4}
                        maxBounds={[
                            [5.5, 67.5],
                            [38.0, 98.0],
                        ]}
                        maxBoundsViscosity={1.0}
                        zoomControl={false}
                        style={{ height: '100%', width: '100%' }}
                    >
                        <TileLayer
                            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
                            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
                        />

                        <HeatmapLayer points={filteredPoints} visible={showHeatmap} />
                        <ClusteredMarkersLayer
                            points={filteredPoints}
                            selectedId={selectedIssue?.id ?? null}
                            onSelectIssue={handleSelectIssue}
                        />
                        <UserLocationMarker position={userLocation} />
                        <MapViewController
                            selectedIssue={selectedIssue}
                            userLocation={userLocation}
                        />
                        <MapControlsOverlay
                            showHeatmap={showHeatmap}
                            onToggleHeatmap={() => setShowHeatmap((v) => !v)}
                            onLocateMe={handleLocateMe}
                            locating={locating}
                            isFullscreen={isFullscreen}
                            onToggleFullscreen={handleToggleFullscreen}
                        />
                    </MapContainer>

                    {/* Empty overlay when no issues match */}
                    {filteredPoints.length === 0 && (
                        <div className="pointer-events-none absolute inset-0 z-[390] flex items-center justify-center p-4">
                            <div className="pointer-events-auto max-w-sm rounded-3xl border border-white/90 bg-white/95 p-6 text-center shadow-lg backdrop-blur-md dark:border-slate-700 dark:bg-slate-900/95">
                                <div className="mx-auto mb-2.5 flex h-10 w-10 items-center justify-center rounded-2xl bg-blue-50 text-blue-700 dark:bg-blue-950/60 dark:text-blue-300">
                                    <Filter className="h-5 w-5" />
                                </div>
                                <h3 className="font-serif text-xl text-blue-950 dark:text-slate-100">
                                    {points.length === 0
                                        ? 'No geolocated issues yet'
                                        : 'No issues match your filters'}
                                </h3>
                                <p className="mt-1 text-xs text-slate-600 dark:text-slate-400">
                                    {points.length === 0
                                        ? 'Public civic submissions with coordinates will appear here.'
                                        : 'Try broadening your search, date range, or department filters.'}
                                </p>
                                {activeFilterCount > 0 && (
                                    <button
                                        type="button"
                                        onClick={clearFilters}
                                        className="mt-4 inline-flex items-center gap-1.5 rounded-full bg-blue-700 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-800"
                                    >
                                        <RotateCcw className="h-3.5 w-3.5" />
                                        Clear all filters
                                    </button>
                                )}
                            </div>
                        </div>
                    )}
                </div>

                {/* Desktop Side Panel */}
                <div className="hidden w-80 shrink-0 border-l border-blue-200/60 lg:block xl:w-96 dark:border-slate-800">
                    <IssueSidePanel
                        issues={filteredPoints}
                        selectedIssue={selectedIssue}
                        onSelectIssue={handleSelectIssue}
                        onClearSelection={() => setSelectedIssue(null)}
                    />
                </div>

                {/* Mobile Slide-Over / Sheet Panel */}
                {mobilePanelOpen && (
                    <div className="fixed inset-0 z-[500] flex justify-end bg-slate-950/40 backdrop-blur-xs lg:hidden">
                        <div className="h-full w-full max-w-sm shadow-2xl">
                            <IssueSidePanel
                                issues={filteredPoints}
                                selectedIssue={selectedIssue}
                                onSelectIssue={handleSelectIssue}
                                onClearSelection={() => setSelectedIssue(null)}
                                onCloseMobile={() => setMobilePanelOpen(false)}
                            />
                        </div>
                    </div>
                )}
            </div>
        </div>
        </div>
    );
}
