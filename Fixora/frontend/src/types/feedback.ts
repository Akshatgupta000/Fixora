export type FeedbackCategoryValue =
    | 'problem'
    | 'complaint'
    | 'suggestion'
    | 'question'
    | 'praise';

export interface GeocodingResult {
    display_name: string;
    latitude: number;
    longitude: number;
    city?: string | null;
    state?: string | null;
    district?: string | null;
    postcode?: string | null;
    type?: string | null;
}

export interface ReverseGeocodeResult {
    display_name: string;
    latitude: number;
    longitude: number;
    city?: string | null;
    state?: string | null;
    district?: string | null;
    country_code?: string;
    in_india?: boolean;
}

export interface SelectedLocation {
    latitude: number;
    longitude: number;
    address: string;
    label: string;
}

export interface FeedbackItem {
    id: number;
    user_id?: number;
    title: string;
    body: string;
    location: string | null;
    address: string | null;
    latitude: number | null;
    longitude: number | null;
    image_url: string | null;
    feedback_type: string;
    status: string;
    urgency_level: string | null;
    sentiment: string | null;
    department_assigned: string | null;
    is_public: boolean;
    tracking_code: string | null;
    created_at: string;
    upvotes_count: number;
    downvotes_count: number;
    comments_count: number;
    user: { name: string } | null;
}

export interface PaginatedFeedbackResponse {
    data: FeedbackItem[];
    meta: {
        current_page: number;
        last_page: number;
        per_page: number;
        total: number;
    };
}

export interface ReportFormErrors {
    title?: string;
    body?: string;
    feedback_type?: string;
    image?: string;
    location?: string;
}

