import { useEffect, useState } from 'react';
import { MapContainer, TileLayer, Marker, Popup } from 'react-leaflet';
import api from '@/services/api';
import { formatDateTime } from '@/lib/utils';
import 'leaflet/dist/leaflet.css';
import L from 'leaflet';

// Fix default marker icons for bundled environments
// @ts-expect-error Leaflet internal icon URL property
delete L.Icon.Default.prototype._getIconUrl;
L.Icon.Default.mergeOptions({
    iconRetinaUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-icon-2x.png',
    iconUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-icon.png',
    shadowUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-shadow.png',
});

interface MapFeedback {
    id: number;
    title: string;
    body: string;
    latitude: number;
    longitude: number;
    feedback_type: string;
    status: string;
    urgency_level: string;
    location: string | null;
    image_url?: string | null;
    created_at: string;
    user: { name: string };
}

export default function MapPage() {
    const [points, setPoints] = useState<MapFeedback[]>([]);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        api.get('/api/v1/map/feedback')
            .then((r) => setPoints(Array.isArray(r.data) ? r.data : []))
            .catch(console.error)
            .finally(() => setLoading(false));
    }, []);

    if (loading) {
        return (
            <div className="p-8 flex justify-center items-center h-full">
                <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary" />
            </div>
        );
    }

    return (
        <div className="flex h-[calc(100vh-3.5rem)] flex-col lg:h-screen">
            <div className="border-b border-blue-200/50 bg-white/80 px-6 py-4 backdrop-blur-md">
                <h1 className="font-serif text-3xl tracking-tight text-blue-950">Community Map</h1>
                <p className="text-sm text-slate-600">{points.length} geolocated public submissions</p>
            </div>
            <div className="flex-1">
                <MapContainer
                    center={[22.5937, 78.9629]}
                    zoom={5}
                    minZoom={4}
                    maxBounds={[[5.5, 67.5], [38.0, 98.0]]}
                    style={{ height: '100%', width: '100%' }}
                >
                    <TileLayer
                        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
                        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
                    />
                    {points.map((pt) => (
                        <Marker key={pt.id} position={[pt.latitude, pt.longitude]}>
                            <Popup>
                                <div className="max-w-xs space-y-1.5">
                                    {pt.image_url && (
                                        <img
                                            src={pt.image_url}
                                            alt={pt.title}
                                            className="w-full h-28 object-cover rounded border"
                                        />
                                    )}
                                    <p className="font-semibold text-sm">{pt.title}</p>
                                    <p className="text-xs text-gray-600 mb-2 line-clamp-2">{pt.body}</p>
                                    <div className="flex gap-2 flex-wrap text-xs">
                                        <span className="bg-blue-100 text-blue-700 px-1.5 py-0.5 rounded">{pt.feedback_type}</span>
                                        <span className="bg-gray-100 text-gray-700 px-1.5 py-0.5 rounded">{pt.status}</span>
                                        <span className="bg-orange-100 text-orange-700 px-1.5 py-0.5 rounded">{pt.urgency_level}</span>
                                    </div>
                                    <p className="text-xs text-gray-500 mt-1">
                                        by {pt.user?.name ?? 'Anonymous'} · {formatDateTime(pt.created_at)}
                                    </p>
                                </div>
                            </Popup>
                        </Marker>
                    ))}
                </MapContainer>
            </div>
        </div>
    );
}

