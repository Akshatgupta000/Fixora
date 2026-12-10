import { Link } from "react-router-dom";
import { Inbox, Plus, RefreshCw } from "lucide-react";
import FeedbackCard from "./FeedbackCard";
import { cardSurface, type FeedbackItem } from "./types";

interface Props {
  items: FeedbackItem[];
  failed: boolean;
  isAdmin: boolean;
  onRetry: () => void;
}

export default function FeedbackScrollPanel({
  items,
  failed,
  isAdmin,
  onRetry,
}: Props) {
  return (
    <section
      aria-labelledby="community-pulse-heading"
      className="flex min-h-0 flex-col"
    >
      <div className="mb-3 flex items-baseline justify-between gap-2 px-1">
        <div>
          <h2
            id="community-pulse-heading"
            className="font-serif text-2xl text-blue-950 sm:text-3xl"
          >
            Community Pulse
          </h2>
          <p className="text-xs text-slate-600 sm:text-sm">
            Recent issues and updates from your community.
          </p>
        </div>
        {items.length > 0 && (
          <Link
            to="/feedback"
            className="shrink-0 text-xs font-medium text-blue-700 hover:text-blue-900"
          >
            View all
          </Link>
        )}
      </div>

      {/* Independently scrollable center feed on desktop; natural flow on mobile/tablet */}
      <div className="dashboard-feed-scroll space-y-4 lg:max-h-[calc(100vh-13.5rem)] lg:overflow-y-auto lg:overscroll-contain lg:snap-y lg:snap-proximity lg:pr-2 lg:pb-4">
        {failed ? (
          <div className={`${cardSurface} p-8 text-center`}>
            <p className="font-serif text-2xl text-blue-950">
              We couldn't load recent activity.
            </p>
            <p className="mt-1 text-sm text-slate-600">
              Check your connection and try again.
            </p>
            <button
              type="button"
              onClick={onRetry}
              className="mt-4 inline-flex items-center gap-2 rounded-full bg-blue-700 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-blue-600 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-700"
            >
              <RefreshCw className="h-4 w-4" /> Try again
            </button>
          </div>
        ) : items.length === 0 ? (
          <div className={`${cardSurface} p-8 text-center`}>
            <Inbox className="mx-auto h-8 w-8 text-blue-400" />
            <p className="mt-3 font-serif text-2xl text-blue-950">
              Your community story starts here.
            </p>
            <p className="mx-auto mt-1 max-w-sm text-sm text-slate-600">
              Share an issue or idea and help improve your neighbourhood.
            </p>
            {!isAdmin && (
              <Link
                to="/feedback"
                className="mt-5 inline-flex items-center gap-2 rounded-full bg-yellow-400 px-5 py-2.5 text-sm font-semibold text-slate-900 shadow-sm transition-colors hover:bg-yellow-300"
              >
                <Plus className="h-4 w-4" /> Submit Feedback
              </Link>
            )}
          </div>
        ) : (
          items.map((fb) => <FeedbackCard key={fb.id} fb={fb} />)
        )}
      </div>
    </section>
  );
}

