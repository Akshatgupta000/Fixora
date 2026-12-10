import { useEffect, useMemo, useState } from 'react';
import { Circle, CircleMarker, Marker, useMap, useMapEvents } from 'react-leaflet';
import L from 'leaflet';
import { Crosshair, Flame, Maximize2, Minimize2, Minus, Plus, RotateCcw } from 'lucide-react';
import { getUrgencyStyle, URGENCY_STYLES, type MapFeedback } from './types';

interface ClusterGroup {
    id: string;
    items: MapFeedback[];
    centerLat: number;
    centerLng: number;
    maxUrgencyColor: string;
}

function buildClusters(points: MapFeedback[], map: L.Map, radiusPx = 48): ClusterGroup[] {
    const zoom = map.getZoom();
    // At high zoom levels (>= 15), show individual markers unless coordinates are identical
    const effectiveRadius = zoom >= 15 ? 14 : radiusPx;
    const projected = points.map((pt) => ({
        pt,
        px: map.latLngToLayerPoint([pt.latitude, pt.longitude]),
    }));

    const visited = new Set<number>();
    const clusters: ClusterGroup[] = [];

    for (let i = 0; i < projected.length; i++) {
        if (visited.has(i)) continue;
        visited.add(i);

        const group: MapFeedback[] = [projected[i].pt];
        let sumLat = projected[i].pt.latitude;
        let sumLng = projected[i].pt.longitude;
        let maxStyle = getUrgencyStyle(projected[i].pt.urgency_level);

        for (let j = i + 1; j < projected.length; j++) {
            if (visited.has(j)) continue;
            const dx = projected[i].px.x - projected[j].px.x;
            const dy = projected[i].px.y - projected[j].px.y;
            if (dx * dx + dy * dy <= effectiveRadius * effectiveRadius) {
                visited.add(j);
                const other = projected[j].pt;
                group.push(other);
                sumLat += other.latitude;
                sumLng += other.longitude;
                const otherStyle = getUrgencyStyle(other.urgency_level);
                if (otherStyle.rank > maxStyle.rank) {
                    maxStyle = otherStyle;
                }
            }
        }

        clusters.push({
            id: group.length === 1 ? `pt-${group[0].id}` : `cl-${group[0].id}-${group.length}`,
            items: group,
            centerLat: sumLat / group.length,
            centerLng: sumLng / group.length,
            maxUrgencyColor: maxStyle.color,
        });
    }

    return clusters;
}

function createPinIcon(color: string, isSelected: boolean): L.DivIcon {
    const size = isSelected ? 22 : 16;
    const ring = isSelected
        ? `box-shadow: 0 0 0 5px rgba(37, 99, 235, 0.35), 0 4px 12px rgba(15, 23, 42, 0.4); transform: scale(1.1);`
        : `box-shadow: 0 2px 6px rgba(15, 23, 42, 0.35);`;

    return L.divIcon({
        className: 'fixora-marker-icon',
        html: `<div style="width:${size}px;height:${size}px;border-radius:9999px;background:${color};border:2.5px solid #ffffff;${ring}transition:transform 150ms ease;"></div>`,
        iconSize: [size, size],
        iconAnchor: [size / 2, size / 2],
    });
}

function createClusterIcon(count: number, color: string): L.DivIcon {
    const size = count >= 50 ? 44 : count >= 10 ? 38 : 34;
    return L.divIcon({
        className: 'fixora-cluster-icon',
        html: `<div style="width:${size}px;height:${size}px;border-radius:9999px;background:${color};color:#ffffff;font-weight:700;font-size:12px;display:flex;align-items:center;justify-content:center;border:3px solid rgba(255,255,255,0.92);box-shadow:0 4px 14px rgba(15,23,42,0.35);">${count}</div>`,
        iconSize: [size, size],
        iconAnchor: [size / 2, size / 2],
    });
}

export function ClusteredMarkersLayer({
    points,
    selectedId,
    onSelectIssue,
}: {
    points: MapFeedback[];
    selectedId: number | null;
    onSelectIssue: (issue: MapFeedback) => void;
}) {
    const map = useMap();
    const [viewportVersion, setViewportVersion] = useState(0);

    useMapEvents({
        zoomend: () => setViewportVersion((v) => v + 1),
        moveend: () => setViewportVersion((v) => v + 1),
    });

    const clusters = useMemo(
        () => buildClusters(points, map),
        // viewportVersion intentionally triggers recomputation on pan/zoom
        // eslint-disable-next-line react-hooks/exhaustive-deps
        [points, map, viewportVersion]
    );

    return (
        <>
            {clusters.map((cluster) => {
                if (cluster.items.length === 1) {
                    const issue = cluster.items[0];
                    const isSelected = issue.id === selectedId;
                    const style = getUrgencyStyle(issue.urgency_level);
                    return (
                        <Marker
                            key={cluster.id}
                            position={[issue.latitude, issue.longitude]}
                            icon={createPinIcon(style.color, isSelected)}
                            zIndexOffset={isSelected ? 1000 : 0}
                            eventHandlers={{
                                click: () => onSelectIssue(issue),
                            }}
                        />
                    );
                }

                return (
                    <Marker
                        key={cluster.id}
                        position={[cluster.centerLat, cluster.centerLng]}
                        icon={createClusterIcon(cluster.items.length, cluster.maxUrgencyColor)}
                        eventHandlers={{
                            click: () => {
                                const bounds = L.latLngBounds(
                                    cluster.items.map((item) => [item.latitude, item.longitude] as [number, number])
                                );
                                map.flyToBounds(bounds, {
                                    padding: [48, 48],
                                    maxZoom: Math.min(map.getZoom() + 3, 16),
                                    duration: 0.45,
                                });
                            },
                        }}
                    />
                );
            })}
        </>
    );
}

class CanvasHeatmapOverlay extends L.Layer {
    private canvas: HTMLCanvasElement | null = null;
    private points: MapFeedback[];

    constructor(points: MapFeedback[]) {
        super();
        this.points = points;
    }

    setPoints(points: MapFeedback[]) {
        this.points = points;
        this.redraw();
    }

    onAdd(map: L.Map): this {
        const canvas = L.DomUtil.create('canvas', 'leaflet-heatmap-layer leaflet-zoom-animated');
        canvas.style.pointerEvents = 'none';
        canvas.style.position = 'absolute';
        canvas.style.top = '0';
        canvas.style.left = '0';
        this.canvas = canvas;

        map.getPanes().overlayPane.appendChild(canvas);
        map.on('moveend zoomend resize', this.redraw, this);
        this.redraw();
        return this;
    }

    onRemove(map: L.Map): this {
        map.off('moveend zoomend resize', this.redraw, this);
        if (this.canvas && this.canvas.parentNode) {
            this.canvas.parentNode.removeChild(this.canvas);
        }
        this.canvas = null;
        return this;
    }

    private redraw = () => {
        if (!this.canvas || !this._map) return;
        const size = this._map.getSize();
        const topLeft = this._map.containerPointToLayerPoint([0, 0]);
        L.DomUtil.setPosition(this.canvas, topLeft);

        this.canvas.width = size.x;
        this.canvas.height = size.y;

        const ctx = this.canvas.getContext('2d');
        if (!ctx) return;
        ctx.clearRect(0, 0, size.x, size.y);

        const radius = Math.max(22, Math.min(46, this._map.getZoom() * 3.5));

        for (const pt of this.points) {
            const p = this._map.latLngToContainerPoint([pt.latitude, pt.longitude]);
            if (p.x < -radius || p.y < -radius || p.x > size.x + radius || p.y > size.y + radius) {
                continue;
            }
            const weight = getUrgencyStyle(pt.urgency_level).weight;
            const grad = ctx.createRadialGradient(p.x, p.y, 0, p.x, p.y, radius);
            grad.addColorStop(0, `rgba(220, 38, 38, ${0.55 * weight})`);
            grad.addColorStop(0.45, `rgba(245, 158, 11, ${0.35 * weight})`);
            grad.addColorStop(0.8, `rgba(59, 130, 246, ${0.15 * weight})`);
            grad.addColorStop(1, 'rgba(59, 130, 246, 0)');

            ctx.fillStyle = grad;
            ctx.beginPath();
            ctx.arc(p.x, p.y, radius, 0, Math.PI * 2);
            ctx.fill();
        }
    };
}

export function HeatmapLayer({ points, visible }: { points: MapFeedback[]; visible: boolean }) {
    const map = useMap();

    useEffect(() => {
        if (!visible) return;
        const layer = new CanvasHeatmapOverlay(points);
        layer.addTo(map);
        return () => {
            map.removeLayer(layer);
        };
    }, [map, points, visible]);

    return null;
}

export function UserLocationMarker({
    position,
}: {
    position: { lat: number; lng: number; accuracy: number } | null;
}) {
    if (!position) return null;
    return (
        <>
            <Circle
                center={[position.lat, position.lng]}
                radius={Math.min(position.accuracy, 1500)}
                pathOptions={{
                    color: '#2563eb',
                    fillColor: '#3b82f6',
                    fillOpacity: 0.14,
                    weight: 1,
                }}
            />
            <CircleMarker
                center={[position.lat, position.lng]}
                radius={7}
                pathOptions={{
                    color: '#ffffff',
                    fillColor: '#2563eb',
                    fillOpacity: 1,
                    weight: 2.5,
                }}
            />
        </>
    );
}

export function MapViewController({
    selectedIssue,
    userLocation,
}: {
    selectedIssue: MapFeedback | null;
    userLocation: { lat: number; lng: number } | null;
}) {
    const map = useMap();

    useEffect(() => {
        if (!selectedIssue) return;
        map.flyTo([selectedIssue.latitude, selectedIssue.longitude], Math.max(map.getZoom(), 13), {
            duration: 0.5,
        });
    }, [map, selectedIssue]);

    useEffect(() => {
        if (!userLocation) return;
        map.flyTo([userLocation.lat, userLocation.lng], 13, { duration: 0.6 });
    }, [map, userLocation]);

    useEffect(() => {
        const container = map.getContainer();
        if (!container || typeof ResizeObserver === 'undefined') return;
        const observer = new ResizeObserver(() => {
            map.invalidateSize({ animate: false });
        });
        observer.observe(container);
        return () => observer.disconnect();
    }, [map]);

    return null;
}

export function MapControlsOverlay({
    showHeatmap,
    onToggleHeatmap,
    onLocateMe,
    locating,
    isFullscreen,
    onToggleFullscreen,
}: {
    showHeatmap: boolean;
    onToggleHeatmap: () => void;
    onLocateMe: () => void;
    locating: boolean;
    isFullscreen: boolean;
    onToggleFullscreen: () => void;
}) {
    const map = useMap();

    const btnClass =
        'flex h-9 w-9 items-center justify-center rounded-xl border border-slate-200/90 bg-white/95 text-slate-700 shadow-sm backdrop-blur-sm transition hover:bg-blue-50 hover:text-blue-700 focus-visible:outline-2 focus-visible:outline-blue-600 dark:border-slate-700 dark:bg-slate-900/95 dark:text-slate-200 dark:hover:bg-slate-800';

    return (
        <>
            {/* Top-right Map Controls */}
            <div className="pointer-events-auto absolute right-3 top-3 z-[400] flex flex-col gap-2">
                <div className="flex flex-col gap-1 rounded-2xl border border-white/80 bg-white/80 p-1 shadow-md backdrop-blur-md dark:border-slate-700 dark:bg-slate-900/85">
                    <button
                        type="button"
                        onClick={() => map.zoomIn()}
                        title="Zoom in"
                        aria-label="Zoom in"
                        className={btnClass}
                    >
                        <Plus className="h-4 w-4" />
                    </button>
                    <button
                        type="button"
                        onClick={() => map.zoomOut()}
                        title="Zoom out"
                        aria-label="Zoom out"
                        className={btnClass}
                    >
                        <Minus className="h-4 w-4" />
                    </button>
                    <button
                        type="button"
                        onClick={() => map.flyTo([22.5937, 78.9629], 5, { duration: 0.5 })}
                        title="Reset map view"
                        aria-label="Reset map view"
                        className={btnClass}
                    >
                        <RotateCcw className="h-4 w-4" />
                    </button>
                </div>

                <div className="flex flex-col gap-1 rounded-2xl border border-white/80 bg-white/80 p-1 shadow-md backdrop-blur-md dark:border-slate-700 dark:bg-slate-900/85">
                    <button
                        type="button"
                        onClick={onLocateMe}
                        disabled={locating}
                        title="Locate me"
                        aria-label="Locate me"
                        className={`${btnClass} ${locating ? 'animate-pulse text-blue-600' : ''}`}
                    >
                        <Crosshair className="h-4 w-4" />
                    </button>
                    <button
                        type="button"
                        onClick={onToggleHeatmap}
                        title={showHeatmap ? 'Hide heatmap overlay' : 'Show heatmap overlay'}
                        aria-label={showHeatmap ? 'Hide heatmap overlay' : 'Show heatmap overlay'}
                        aria-pressed={showHeatmap}
                        className={`${btnClass} ${
                            showHeatmap
                                ? 'border-orange-300 bg-orange-500 text-white hover:bg-orange-600 hover:text-white dark:bg-orange-600'
                                : ''
                        }`}
                    >
                        <Flame className="h-4 w-4" />
                    </button>
                    <button
                        type="button"
                        onClick={onToggleFullscreen}
                        title={isFullscreen ? 'Exit fullscreen' : 'Enter fullscreen'}
                        aria-label={isFullscreen ? 'Exit fullscreen' : 'Enter fullscreen'}
                        className={btnClass}
                    >
                        {isFullscreen ? <Minimize2 className="h-4 w-4" /> : <Maximize2 className="h-4 w-4" />}
                    </button>
                </div>
            </div>

            {/* Bottom-left Legend */}
            <div className="pointer-events-auto absolute bottom-3 left-3 z-[400] max-w-[260px] rounded-2xl border border-white/85 bg-white/92 px-3.5 py-2.5 shadow-md backdrop-blur-md dark:border-slate-700 dark:bg-slate-900/92">
                <p className="mb-1.5 text-[10px] font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
                    Urgency Legend
                </p>
                <div className="grid grid-cols-2 gap-x-3 gap-y-1 text-xs text-slate-700 dark:text-slate-200">
                    {(['critical', 'high', 'medium', 'low'] as const).map((key) => {
                        const s = URGENCY_STYLES[key];
                        return (
                            <div key={key} className="flex items-center gap-1.5">
                                <span
                                    className="h-2.5 w-2.5 shrink-0 rounded-full border border-white shadow-2xs"
                                    style={{ backgroundColor: s.color }}
                                />
                                <span>{s.label}</span>
                            </div>
                        );
                    })}
                </div>
                {showHeatmap && (
                    <div className="mt-2 border-t border-slate-200/80 pt-1.5 dark:border-slate-700">
                        <div className="flex items-center justify-between text-[10px] text-slate-500 dark:text-slate-400">
                            <span>Low density</span>
                            <span>High intensity</span>
                        </div>
                        <div className="mt-1 h-1.5 w-full rounded-full bg-gradient-to-r from-blue-500 via-amber-500 to-red-600" />
                    </div>
                )}
            </div>
        </>
    );
}

