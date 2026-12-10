import { cardSurface } from "./types";

function Block({ className }: { className: string }) {
  return (
    <div
      className={`rounded-2xl bg-blue-100/70 motion-safe:animate-pulse ${className}`}
    />
  );
}

export default function DashboardSkeleton() {
  return (
    <div className="space-y-6" aria-busy="true" aria-label="Loading dashboard">
      <div className="flex flex-wrap items-center justify-between gap-4 border-b border-blue-200/50 pb-4">
        <div className="flex items-center gap-3.5">
          <Block className="h-11 w-11 rounded-full" />
          <div className="space-y-2">
            <Block className="h-8 w-56 max-w-full" />
            <Block className="h-3.5 w-72 max-w-full" />
          </div>
        </div>
        <Block className="h-9 w-40 rounded-full" />
      </div>

      <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-[30fr_36fr_34fr]">
        <div className="space-y-4">
          <Block className="h-24 w-44" />
          <Block className="h-28 w-full rounded-3xl" />
          <div className={`${cardSurface} space-y-3 p-5`}>
            <Block className="h-5 w-36" />
            <Block className="h-16 w-full" />
          </div>
        </div>

        <div className="space-y-4 md:col-span-2 lg:col-span-1">
          {[0, 1, 2].map((i) => (
            <div key={i} className={`${cardSurface} space-y-3 p-5`}>
              <Block className="h-3 w-24" />
              <Block className="h-6 w-4/5" />
              <Block className="h-3 w-2/3" />
            </div>
          ))}
        </div>

        <div className="space-y-4">
          <div className={`${cardSurface} space-y-3 p-5`}>
            <Block className="h-5 w-1/2" />
            <Block className="h-44 w-full" />
          </div>
        </div>
      </div>
    </div>
  );
}
