import { useEffect, useMemo, useRef, useState } from 'react';
import { MapContainer, Marker, TileLayer, useMap, useMapEvents } from 'react-leaflet';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { Crosshair, Loader2, MapPin, Search, X, AlertCircle, Navigation } from 'lucide-react';
import api from '@/services/api';
import type { GeocodingResult, ReverseGeocodeResult, SelectedLocation } from '@/types/feedback';

// Fix default marker icons for Vite/bundled environments
// @ts-expect-error Leaflet internal prototype property
delete L.Icon.Default.prototype._getIconUrl;
L.Icon.Default.mergeOptions({
    iconRetinaUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-icon-2x.png',
    iconUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-icon.png',
    shadowUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-shadow.png',
});

// Approximate geographic center of India (not treated as selected until user acts)
const INDIA_CENTER: [number, number] = [22.5937, 78.9629];
const INDIA_BOUNDS: [[number, number], [number, number]] = [
    [5.5, 67.5],
    [38.0, 98.0],
];

function isInIndiaBounds(lat: number, lon: number): boolean {
    return lat >= 6.0 && lat <= 37.6 && lon >= 68.0 && lon <= 97.5;
}

interface MapViewportControllerProps {
    target: { lat: number; lon: number; zoom: number } | null;
}

function MapViewportController({ target }: MapViewportControllerProps) {
    const map = useMap();
    useEffect(() => {
        if (target) {
            map.flyTo([target.lat, target.lon], target.zoom, { duration: 0.7 });
        }
    }, [map, target]);
    return null;
}

interface MapClickHandlerProps {
    disabled?: boolean;
    onPick: (lat: number, lon: number) => void;
}

function MapClickHandler({ disabled, onPick }: MapClickHandlerProps) {
    useMapEvents({
        click(e) {
            if (!disabled) {
                onPick(e.latlng.lat, e.latlng.lng);
            }
        },
    });
    return null;
}

interface IndiaLocationPickerProps {
    selectedLocation: SelectedLocation | null;
    manualLocationText: string;
    disabled?: boolean;
    error?: string;
    onSelectLocation: (loc: SelectedLocation | null) => void;
    onManualLocationChange: (text: string) => void;
}

export default function IndiaLocationPicker({
    selectedLocation,
    manualLocationText,
    disabled = false,
    error,
    onSelectLocation,
    onManualLocationChange,
}: IndiaLocationPickerProps) {
    const searchInputRef = useRef<HTMLInputElement>(null);
    const mapSectionRef = useRef<HTMLDivElement>(null);

    const [searchQuery, setSearchQuery] = useState('');
    const [suggestions, setSuggestions] = useState<GeocodingResult[]>([]);
    const [searching, setSearching] = useState(false);
    const [searchError, setSearchError] = useState<string | null>(null);
    const [showSuggestions, setShowSuggestions] = useState(false);

    const [locating, setLocating] = useState(false);
    const [resolvingAddress, setResolvingAddress] = useState(false);
    const [locationMessage, setLocationMessage] = useState<string | null>(null);
    const [viewportTarget, setViewportTarget] = useState<{ lat: number; lon: number; zoom: number } | null>(null);
    const [showManualEntry, setShowManualEntry] = useState(false);

    // Debounced search against backend /api/v1/map/geocode
    useEffect(() => {
        const trimmed = searchQuery.trim();
        if (trimmed.length < 2) {
            setSuggestions([]);
            setSearchError(null);
            setSearching(false);
            return;
        }

        const timer = window.setTimeout(async () => {
            setSearching(true);
            setSearchError(null);
            try {
                const { data } = await api.get<{ results: GeocodingResult[] }>('/api/v1/map/geocode', {
                    params: { q: trimmed, limit: 6 },
                });
                setSuggestions(Array.isArray(data.results) ? data.results : []);
                setShowSuggestions(true);
            } catch {
                setSuggestions([]);
                setSearchError('Could not reach location search. You can click on the map or enter a place name below.');
            } finally {
                setSearching(false);
            }
        }, 420);

        return () => window.clearTimeout(timer);
    }, [searchQuery]);

    const resolveCoordinates = async (lat: number, lon: number, fallbackLabel?: string) => {
        const roundedLat = Number(lat.toFixed(6));
        const roundedLon = Number(lon.toFixed(6));

        onSelectLocation({
            latitude: roundedLat,
            longitude: roundedLon,
            address: fallbackLabel ?? `${roundedLat.toFixed(4)}, ${roundedLon.toFixed(4)}`,
            label: fallbackLabel ?? `${roundedLat.toFixed(4)}, ${roundedLon.toFixed(4)}`,
        });

        setResolvingAddress(true);
        try {
            const { data } = await api.get<ReverseGeocodeResult>('/api/v1/map/reverse-geocode', {
                params: { lat: roundedLat, lon: roundedLon },
            });
            const readable = data.display_name || `${roundedLat.toFixed(4)}, ${roundedLon.toFixed(4)}`;
            const shortLabel = [data.city, data.district, data.state].filter(Boolean).join(', ') || readable;
            onSelectLocation({
                latitude: roundedLat,
                longitude: roundedLon,
                address: readable,
                label: shortLabel,
            });
            onManualLocationChange(shortLabel);
        } catch {
            // Keep coordinates even if reverse geocoding is unavailable
        } finally {
            setResolvingAddress(false);
        }
    };

    const handleSelectSuggestion = (item: GeocodingResult) => {
        const shortLabel = [item.city, item.district, item.state].filter(Boolean).join(', ') || item.display_name;
        onSelectLocation({
            latitude: Number(item.latitude.toFixed(6)),
            longitude: Number(item.longitude.toFixed(6)),
            address: item.display_name,
            label: shortLabel,
        });
        onManualLocationChange(shortLabel);
        setSearchQuery(item.display_name);
        setShowSuggestions(false);
        setLocationMessage(null);
        setViewportTarget({ lat: item.latitude, lon: item.longitude, zoom: 14 });
    };

    const handleUseCurrentLocation = () => {
        setLocationMessage(null);
        if (!('geolocation' in navigator)) {
            setLocationMessage('Geolocation is not supported by your browser. Please search or click on the map.');
            return;
        }

        setLocating(true);
        navigator.geolocation.getCurrentPosition(
            async (pos) => {
                const { latitude, longitude } = pos.coords;
                if (!isInIndiaBounds(latitude, longitude)) {
                    setLocating(false);
                    setLocationMessage(
                        'Your detected location appears to be outside India. Please search or click a location on the India map.'
                    );
                    return;
                }
                setViewportTarget({ lat: latitude, lon: longitude, zoom: 15 });
                await resolveCoordinates(latitude, longitude);
                setLocating(false);
            },
            (geoErr) => {
                setLocating(false);
                if (geoErr.code === geoErr.PERMISSION_DENIED) {
                    setLocationMessage(
                        'Location permission was denied. You can search for your area or click directly on the map.'
                    );
                } else if (geoErr.code === geoErr.POSITION_UNAVAILABLE) {
                    setLocationMessage('Your location is currently unavailable. Please search or select a spot on the map.');
                } else if (geoErr.code === geoErr.TIMEOUT) {
                    setLocationMessage('Location request timed out. Please try again or pick a location on the map.');
                } else {
                    setLocationMessage('Unable to detect your location. Please select it manually on the map.');
                }
            },
            { enableHighAccuracy: true, timeout: 10000, maximumAge: 0 }
        );
    };

    const markerHandlers = useMemo(
        () => ({
            dragend(e: L.DragEndEvent) {
                if (disabled) return;
                const pos = e.target.getLatLng();
                setLocationMessage(null);
                void resolveCoordinates(pos.lat, pos.lng);
            },
        }),
        // eslint-disable-next-line react-hooks/exhaustive-deps
        [disabled]
    );

    return (
        <div ref={mapSectionRef} className="space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                    <h3 className="text-sm font-medium flex items-center gap-1.5">
                        <MapPin className="h-4 w-4 text-primary" />
                        Problem Location <span className="text-muted-foreground font-normal">(Optional)</span>
                    </h3>
                    <p className="text-xs text-muted-foreground">
                        Search for a place in India, use your current location, or click/drag the pin on the map.
                    </p>
                </div>
                <button
                    type="button"
                    disabled={disabled || locating}
                    onClick={handleUseCurrentLocation}
                    aria-label="Use my current location"
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md border bg-background hover:bg-muted text-xs font-medium transition-colors disabled:opacity-50 focus:outline-none focus:ring-2 focus:ring-ring"
                >
                    {locating ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Crosshair className="h-3.5 w-3.5 text-primary" />}
                    {locating ? 'Locating…' : 'Use my current location'}
                </button>
            </div>

            {/* Search bar */}
            <div className="relative">
                <label htmlFor="india-location-search" className="sr-only">
                    Search city, town, village, road, or landmark in India
                </label>
                <div className="relative flex items-center">
                    <Search className="h-4 w-4 text-muted-foreground absolute left-3 pointer-events-none" />
                    <input
                        ref={searchInputRef}
                        id="india-location-search"
                        type="text"
                        disabled={disabled}
                        value={searchQuery}
                        onChange={(e) => {
                            setSearchQuery(e.target.value);
                            setShowSuggestions(true);
                        }}
                        onFocus={() => {
                            if (suggestions.length > 0) setShowSuggestions(true);
                        }}
                        placeholder="Search e.g. Hazratganj, Lucknow or India Gate, New Delhi"
                        className="w-full border rounded-md pl-9 pr-9 py-2 text-sm bg-background focus:outline-none focus:ring-2 focus:ring-ring"
                    />
                    {searching ? (
                        <Loader2 className="h-4 w-4 animate-spin text-muted-foreground absolute right-3" />
                    ) : (
                        searchQuery && (
                            <button
                                type="button"
                                aria-label="Clear location search"
                                onClick={() => {
                                    setSearchQuery('');
                                    setSuggestions([]);
                                    setSearchError(null);
                                }}
                                className="absolute right-2.5 p-0.5 text-muted-foreground hover:text-foreground"
                            >
                                <X className="h-4 w-4" />
                            </button>
                        )
                    )}
                </div>

                {/* Search dropdown */}
                {showSuggestions && (suggestions.length > 0 || (searchQuery.trim().length >= 2 && !searching && !searchError)) && (
                    <div
                        role="listbox"
                        aria-label="Location search suggestions"
                        className="absolute z-[1000] mt-1 w-full bg-card border rounded-lg shadow-lg max-h-60 overflow-y-auto"
                    >
                        {suggestions.length === 0 ? (
                            <div className="px-3 py-2.5 text-xs text-muted-foreground">
                                No matching places found in India. Try another landmark or click on the map.
                            </div>
                        ) : (
                            suggestions.map((item, idx) => (
                                <button
                                    key={`${item.latitude}-${item.longitude}-${idx}`}
                                    type="button"
                                    role="option"
                                    onClick={() => handleSelectSuggestion(item)}
                                    className="w-full text-left px-3 py-2 text-xs hover:bg-muted flex items-start gap-2 border-b last:border-b-0 transition-colors"
                                >
                                    <MapPin className="h-3.5 w-3.5 text-primary shrink-0 mt-0.5" />
                                    <span className="line-clamp-2">{item.display_name}</span>
                                </button>
                            ))
                        )}
                    </div>
                )}
            </div>

            {searchError && (
                <p role="alert" className="text-xs text-amber-600 dark:text-amber-400 flex items-center gap-1.5">
                    <AlertCircle className="h-3.5 w-3.5 shrink-0" />
                    <span>{searchError}</span>
                </p>
            )}

            {locationMessage && (
                <p role="alert" className="text-xs text-amber-600 dark:text-amber-400 flex items-center gap-1.5">
                    <AlertCircle className="h-3.5 w-3.5 shrink-0" />
                    <span>{locationMessage}</span>
                </p>
            )}

            {/* Real Interactive India Map */}
            <div
                aria-label="Interactive map of India for selecting problem location"
                className="rounded-xl overflow-hidden border h-72 sm:h-80 w-full relative z-0"
            >
                <MapContainer
                    center={INDIA_CENTER}
                    zoom={5}
                    minZoom={4}
                    maxZoom={18}
                    maxBounds={INDIA_BOUNDS}
                    maxBoundsViscosity={0.85}
                    style={{ height: '100%', width: '100%' }}
                >
                    <TileLayer
                        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
                        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
                    />
                    <MapViewportController target={viewportTarget} />
                    <MapClickHandler
                        disabled={disabled}
                        onPick={(lat, lon) => {
                            setLocationMessage(null);
                            if (!isInIndiaBounds(lat, lon)) {
                                setLocationMessage('Please select a location within India.');
                                return;
                            }
                            void resolveCoordinates(lat, lon);
                        }}
                    />
                    {selectedLocation && (
                        <Marker
                            position={[selectedLocation.latitude, selectedLocation.longitude]}
                            draggable={!disabled}
                            eventHandlers={markerHandlers}
                        />
                    )}
                </MapContainer>
            </div>

            {/* Selected location summary */}
            {selectedLocation ? (
                <div className="rounded-lg border bg-muted/30 p-3 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                    <div className="space-y-1 min-w-0">
                        <div className="text-xs font-semibold flex items-center gap-1.5">
                            <Navigation className="h-3.5 w-3.5 text-primary shrink-0" />
                            <span>Selected location</span>
                            {resolvingAddress && <Loader2 className="h-3 w-3 animate-spin text-muted-foreground" />}
                        </div>
                        <p className="text-xs text-foreground break-words">{selectedLocation.address}</p>
                        <div className="flex flex-wrap gap-3 text-xs text-muted-foreground font-mono">
                            <span>Latitude: {selectedLocation.latitude.toFixed(4)}</span>
                            <span>Longitude: {selectedLocation.longitude.toFixed(4)}</span>
                        </div>
                    </div>
                    <div className="flex items-center gap-2 shrink-0">
                        <button
                            type="button"
                            disabled={disabled}
                            onClick={() => searchInputRef.current?.focus()}
                            className="px-2.5 py-1.5 rounded-md border bg-background hover:bg-muted text-xs font-medium transition-colors"
                        >
                            Change location
                        </button>
                        <button
                            type="button"
                            disabled={disabled}
                            onClick={() => {
                                onSelectLocation(null);
                                setLocationMessage(null);
                            }}
                            className="px-2.5 py-1.5 rounded-md border text-xs text-muted-foreground hover:text-foreground hover:bg-muted transition-colors"
                        >
                            Clear
                        </button>
                    </div>
                </div>
            ) : (
                <div className="rounded-lg border border-dashed p-3 text-xs text-muted-foreground">
                    No map pin selected yet. Click anywhere on the map or search above to pinpoint the issue.
                </div>
            )}

            {/* Accessible manual fallback */}
            <div>
                <button
                    type="button"
                    onClick={() => setShowManualEntry((v) => !v)}
                    className="text-xs text-primary hover:underline focus:outline-none"
                >
                    {showManualEntry ? 'Hide manual location label' : 'Prefer typing a location name manually?'}
                </button>
                {showManualEntry && (
                    <div className="mt-2">
                        <label htmlFor="manual-location-input" className="block text-xs font-medium mb-1">
                            Area / Landmark Name
                        </label>
                        <input
                            id="manual-location-input"
                            type="text"
                            disabled={disabled}
                            value={manualLocationText}
                            onChange={(e) => onManualLocationChange(e.target.value)}
                            placeholder="e.g. Ward 12, Gomti Nagar, Lucknow"
                            className="w-full border rounded-md px-3 py-1.5 text-sm bg-background focus:outline-none focus:ring-2 focus:ring-ring"
                        />
                    </div>
                )}
            </div>

            {error && (
                <p role="alert" className="text-xs text-destructive flex items-center gap-1.5">
                    <AlertCircle className="h-3.5 w-3.5 shrink-0" />
                    <span>{error}</span>
                </p>
            )}
        </div>
    );
}

