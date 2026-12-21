import { api, Badge, definePlugin, Skeleton } from "@conduit/sdk";
import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router";

import { HomePage, JoinPage } from "./candidate";
import { ProgramsPage } from "./programs";
import { PublicProgramPage } from "./public";
import { BASE, HOME } from "./types";
import { QueuePage, RequestPage } from "./vetter";

function VetterWidget() {
  const { data, isLoading } = useQuery({
    queryKey: ["sigs", "queue", "todo", "", ""],
    queryFn: () => api.get<{ counts: Record<string, number>; flags: unknown[] }>(`${BASE}/queue?status=todo`),
    refetchInterval: 120_000,
    retry: false,
  });
  if (isLoading) return <Skeleton className="h-16" />;
  if (!data) return <p className="text-sm text-muted">You don't vet any SIG.</p>;
  return (
    <Link to={`${HOME}/queue`} className="block">
      <div className="flex items-end justify-between gap-6">
        <div>
          <div className="text-xs text-muted">Need your vote</div>
          <div className="mt-1 font-mono text-3xl font-semibold tabular-nums">{data.counts.todo ?? 0}</div>
          <div className="text-xs text-subtle">{data.counts.open ?? 0} open</div>
        </div>
        {data.flags.length > 0 && <Badge tone="warning">{data.flags.length} flagged</Badge>}
      </div>
    </Link>
  );
}

export default definePlugin({
  routes: [
    { path: "", Component: HomePage },
    { path: "join/:slug", Component: JoinPage },
    { path: "requests/:id", Component: RequestPage },
    { path: "queue", Component: QueuePage },
    { path: "programs", Component: ProgramsPage },
  ],
  publicRoutes: [{ path: ":slug", Component: PublicProgramPage }],
  widgets: [{ id: "queue", title: "SIG vetting", Component: VetterWidget, size: "sm", order: 32, permission: "sigs.vet" }],
});
