import { Link } from "react-router-dom";
import {
  ArrowUpRight,
  Building2,
  Clock,
  MessageCircle,
  ThumbsUp,
} from "lucide-react";
import { formatDateTime } from "@/lib/utils";
import {
  cardHover,
  cardSurface,
  statusStyles,
  type FeedbackItem,
} from "./types";

interface Props {
  fb: FeedbackItem;
}

export default function FeedbackCard({ fb }: Props) {
  return (
    <Link
      to={`/feedback/${fb.id}`}
      className={`group block snap-start ${cardSurface} p-5 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-700 ${cardHover}`}
    >
      <div className="flex items-start justify-between gap-3">
        <div className="flex min-w-0 items-center gap-1.5 text-xs text-slate-500">
          <Building2 className="h-3.5 w-3.5 shrink-0 text-blue-600" />
          <span className="truncate font-medium">
            {fb.department || "General Services"}
          </span>
        </div>
        <span
          className={`shrink-0 rounded-full px-2.5 py-0.5 text-xs font-medium ring-1 ${
            statusStyles[fb.status] ??
            "bg-slate-50 text-slate-700 ring-slate-200"
          }`}
        >
          {fb.status}
        </span>
      </div>

      <h3 className="mt-2.5 line-clamp-2 font-serif text-xl leading-snug text-blue-950 transition-colors group-hover:text-blue-700">
        {fb.title}
      </h3>

      <div className="mt-3 grid grid-cols-3 gap-2 border-t border-slate-100 pt-3 text-xs">
        <div className="min-w-0">
          <p className="text-[11px] text-slate-400">Type</p>
          <p className="truncate font-medium capitalize text-slate-700">
            {fb.type}
          </p>
        </div>
        <div className="min-w-0">
          <p className="text-[11px] text-slate-400">Citizen</p>
          <p className="truncate font-medium text-slate-700">{fb.user.name}</p>
        </div>
        <div className="min-w-0">
          <p className="text-[11px] text-slate-400">Submitted</p>
          <p className="inline-flex max-w-full items-center gap-1 truncate font-medium text-slate-700">
            <Clock className="h-3 w-3 shrink-0 text-slate-400" />
            <span className="truncate">
              {fb.created_at ? formatDateTime(fb.created_at) : "—"}
            </span>
          </p>
        </div>
      </div>

      <div className="mt-3 flex items-center justify-between border-t border-blue-50 pt-3 text-xs text-slate-600">
        <div className="flex items-center gap-4">
          <span className="inline-flex items-center gap-1.5">
            <ThumbsUp className="h-3.5 w-3.5 text-blue-600" /> {fb.votes}
          </span>
          <span className="inline-flex items-center gap-1.5">
            <MessageCircle className="h-3.5 w-3.5 text-blue-600" />{" "}
            {fb.comments}
          </span>
        </div>
        <span className="inline-flex items-center gap-1 rounded-full border border-blue-100 bg-blue-50/60 px-2.5 py-1 text-[11px] font-medium text-blue-800 transition-colors group-hover:bg-blue-700 group-hover:text-white">
          View details <ArrowUpRight className="h-3 w-3" />
        </span>
      </div>
    </Link>
  );
}

