import axios, { type AxiosRequestConfig, type AxiosResponse } from 'axios';
import { useAuthStore } from '@/store/auth';

const api = axios.create({
    baseURL: import.meta.env.VITE_API_URL ?? '',
    withCredentials: true,
    headers: {
        'Content-Type': 'application/json',
        Accept: 'application/json',
    },
});

const CACHE_TTL_MS = 15_000;
const MAX_CACHE_ENTRIES = 120;

interface CacheEntry {
    expiresAt: number;
    response: AxiosResponse;
}

const responseCache = new Map<string, CacheEntry>();
const inFlightGets = new Map<string, Promise<AxiosResponse>>();

function getCacheKey(url: string, config?: AxiosRequestConfig): string {
    const token = useAuthStore.getState().token;
    const scope = token ? token.slice(-16) : 'anon';
    const params = config?.params ? JSON.stringify(config.params) : '';
    return `${scope}:${url}:${params}`;
}

function isCacheableGet(url: string, config?: AxiosRequestConfig): boolean {
    if (config?.signal) return false;
    if (url.includes('/auth/') || url.includes('/job-progress/')) return false;
    return true;
}

export function invalidateApiCache(urlPrefix?: string): void {
    if (!urlPrefix) {
        responseCache.clear();
        return;
    }
    for (const key of responseCache.keys()) {
        if (key.includes(urlPrefix)) {
            responseCache.delete(key);
        }
    }
}

const rawGet = api.get.bind(api);

api.get = function cachedDeduplicatedGet<T = unknown, R = AxiosResponse<T>, D = unknown>(
    url: string,
    config?: AxiosRequestConfig<D>
): Promise<R> {
    if (!isCacheableGet(url, config)) {
        return rawGet(url, config) as Promise<R>;
    }

    const key = getCacheKey(url, config);
    const now = Date.now();
    const cached = responseCache.get(key);
    if (cached && cached.expiresAt > now) {
        return Promise.resolve(cached.response as R);
    }
    if (cached) {
        responseCache.delete(key);
    }

    const existing = inFlightGets.get(key);
    if (existing) {
        return existing as Promise<R>;
    }

    const req = rawGet<T, AxiosResponse<T>, D>(url, config)
        .then((res) => {
            if (responseCache.size >= MAX_CACHE_ENTRIES) {
                const oldest = responseCache.keys().next().value;
                if (oldest) responseCache.delete(oldest);
            }
            responseCache.set(key, {
                expiresAt: Date.now() + CACHE_TTL_MS,
                response: res,
            });
            return res;
        })
        .finally(() => {
            inFlightGets.delete(key);
        });

    inFlightGets.set(key, req);
    return req as Promise<R>;
} as typeof api.get;

api.interceptors.request.use((config) => {
    const token = useAuthStore.getState().token;
    if (token && config.headers) {
        config.headers.Authorization = `Bearer ${token}`;
    }
    if (config.data instanceof FormData && config.headers) {
        delete config.headers['Content-Type'];
    }
    return config;
});

api.interceptors.response.use(
    (response) => {
        const method = (response.config?.method ?? 'get').toLowerCase();
        if (method !== 'get') {
            invalidateApiCache();
        }
        return response;
    },
    (error) => {
        if (error.response?.status === 401) {
            const url: string = error.config?.url ?? '';
            if (
                !url.includes('/auth/me') &&
                !url.includes('/auth/login') &&
                !url.includes('/auth/register') &&
                !url.includes('/auth/logout')
            ) {
                invalidateApiCache();
                useAuthStore.getState().logout();
            }
        }
        return Promise.reject(error);
    }
);

export default api;
