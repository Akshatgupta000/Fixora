import { useCallback, useEffect, useRef, useState } from "react";
import { toast } from "sonner";
import api from "@/services/api";
import { useAuthStore } from "@/store/auth";
import CivicCopilot from "./dashboard/CivicCopilot";
import CivicMetrics from "./dashboard/CivicMetrics";
import CommunityHubSections from "./dashboard/CommunityHubSections";
import DashboardHeader from "./dashboard/DashboardHeader";
import DashboardSkeleton from "./dashboard/DashboardSkeleton";
import FeedbackScrollPanel from "./dashboard/FeedbackScrollPanel";
import type {
  AdminDashboardSummary,
  CommunityHomeResponse,
  DashboardSummary,
} from "./dashboard/types";

const REFRESH_INTERVAL_MS = 30_000;

export default function DashboardPage() {
  const { user } = useAuthStore();
  const isAdmin = user?.role === "admin";
  const [data, setData] = useState<DashboardSummary | null>(null);
  const [adminData, setAdminData] = useState<AdminDashboardSummary | null>(
    null,
  );
  const [communityData, setCommunityData] =
    useState<CommunityHomeResponse | null>(null);
  const [summaryFailed, setSummaryFailed] = useState(false);
  const [communityFailed, setCommunityFailed] = useState(false);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const isMounted = useRef(true);
  const inFlight = useRef(false);

  const fetchDashboard = useCallback(
    async (options?: { silent?: boolean }) => {
      if (inFlight.current) return;
      inFlight.current = true;
      const silent = options?.silent ?? false;

      if (silent) {
        setRefreshing(true);
      } else {
        setLoading(true);
      }

      try {
        const requests: Promise<unknown>[] = [
          api
            .get<DashboardSummary>("/api/v1/dashboard/summary")
            .then((r) => {
              if (!isMounted.current) return;
              setData(r.data);
              setSummaryFailed(false);
            })
            .catch(() => {
              if (!isMounted.current) return;
              setData(null);
              setSummaryFailed(true);
              if (!silent) {
                toast.error("Could not load community activity.");
              }
            }),
          api
            .get<CommunityHomeResponse>("/api/v1/community/home")
            .then((r) => {
              if (!isMounted.current) return;
              setCommunityData(r.data);
              setCommunityFailed(false);
            })
            .catch(() => {
              if (!isMounted.current) return;
              setCommunityFailed(true);
            }),
        ];

        if (isAdmin) {
          requests.push(
            api
              .get<AdminDashboardSummary>("/api/v1/dashboard/admin-summary")
              .then((r) => {
                if (isMounted.current) setAdminData(r.data);
              })
              .catch(() => {
                if (isMounted.current && !silent) {
                  toast.error("Could not load platform statistics.");
                }
              }),
          );
        }

        await Promise.all(requests);
      } finally {
        inFlight.current = false;
        if (isMounted.current) {
          setLoading(false);
          setRefreshing(false);
        }
      }
    },
    [isAdmin],
  );

  useEffect(() => {
    isMounted.current = true;
    void fetchDashboard({ silent: false });

    const intervalId = window.setInterval(() => {
      if (document.visibilityState === "visible") {
        void fetchDashboard({ silent: true });
      }
    }, REFRESH_INTERVAL_MS);

    const handleVisibilityOrFocus = () => {
      if (document.visibilityState === "visible") {
        void fetchDashboard({ silent: true });
      }
    };

    window.addEventListener("focus", handleVisibilityOrFocus);
    document.addEventListener("visibilitychange", handleVisibilityOrFocus);

    return () => {
      isMounted.current = false;
      window.clearInterval(intervalId);
      window.removeEventListener("focus", handleVisibilityOrFocus);
      document.removeEventListener("visibilitychange", handleVisibilityOrFocus);
    };
  }, [fetchDashboard]);

  return (
    <div
      className="relative min-h-full overflow-x-hidden px-4 py-4 sm:px-6 lg:h-full lg:overflow-hidden lg:px-7 lg:py-5"
      style={{
        background:
          "radial-gradient(60rem 30rem at 85% -5%, rgba(255,255,255,.92), transparent 60%), radial-gradient(45rem 25rem at 0% 20%, rgba(224,242,254,.92), transparent 65%), linear-gradient(180deg, #DBEAFE 0%, #E0F2FE 45%, #F0F9FF 78%, #EFF6FF 100%)",
      }}
    >
      {/* Subtle atmospheric cloud-like highlights */}
      <div
        aria-hidden="true"
        className="pointer-events-none absolute -top-20 left-1/4 h-72 w-[34rem] rounded-full opacity-55"
        style={{
          background:
            "radial-gradient(closest-side, rgba(255,255,255,0.85), rgba(255,255,255,0))",
        }}
      />
      <div
        aria-hidden="true"
        className="pointer-events-none absolute top-36 -right-24 h-80 w-96 rounded-full opacity-45"
        style={{
          background:
            "radial-gradient(closest-side, rgba(255,255,255,0.8), rgba(255,255,255,0))",
        }}
      />

      {/* Extremely subtle bottom horizon/meadow glow */}
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-x-0 bottom-0 h-28 opacity-40"
        style={{
          background:
            "radial-gradient(60% 100% at 20% 100%, rgba(167, 243, 208, 0.35), transparent 70%), radial-gradient(55% 100% at 85% 100%, rgba(187, 247, 208, 0.35), transparent 70%)",
        }}
      />

      <div className="relative mx-auto flex max-w-[1520px] flex-col lg:h-full">
        {loading ? (
          <DashboardSkeleton />
        ) : (
          <div className="flex flex-1 flex-col gap-5 motion-safe:animate-[landing-rise_0.45s_ease-out_both] lg:min-h-0">
            <DashboardHeader
              name={user?.name}
              isAdmin={isAdmin}
              refreshing={refreshing}
              onRefresh={() => void fetchDashboard({ silent: true })}
            />

            <div className="grid flex-1 gap-5 md:grid-cols-2 lg:min-h-0 lg:grid-cols-[26fr_42fr_32fr]">
              {/* Left column: Civic / Platform Metrics */}
              <div className="order-1 min-w-0 lg:overflow-y-auto lg:pr-1">
                <CivicMetrics
                  data={data}
                  adminData={adminData}
                  isAdmin={isAdmin}
                  failed={summaryFailed}
                  onRetry={() => void fetchDashboard({ silent: false })}
                />
              </div>

              {/* Center column: Independently scrollable recent feedback */}
              <div className="order-2 min-w-0 md:order-3 md:col-span-2 lg:order-2 lg:col-span-1 lg:min-h-0">
                <FeedbackScrollPanel
                  items={data?.recent_feedback ?? []}
                  failed={summaryFailed}
                  isAdmin={isAdmin}
                  onRetry={() => void fetchDashboard({ silent: false })}
                />
              </div>

              {/* Right column: Ask Fixora AI + Community Hub */}
              <div className="order-3 min-w-0 space-y-4 md:order-2 lg:order-3 lg:overflow-y-auto lg:pr-1">
                <CivicCopilot />
                <CommunityHubSections
                  community={communityData}
                  failed={communityFailed}
                  onRetry={() => void fetchDashboard({ silent: true })}
                />
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
