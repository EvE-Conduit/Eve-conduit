// A SIG's own page for everyone, signed in or not (/public/p/sigs/:slug): only what it says here, never who vets or
// who has asked.
import { api, Badge, Button, Card, CardBody, EmptyState, PageHeader, Skeleton, useCurrentUser } from "@conduit/sdk";
import { useQuery } from "@tanstack/react-query";
import { Link, useParams } from "react-router";

import { Shield } from "./icons";
import { Markdown } from "./markdown";
import { HOME, PUBLIC_BASE, type PublicProgram } from "./types";

export function PublicProgramPage() {
  const { slug } = useParams();
  const user = useCurrentUser();
  const { data, isLoading, error } = useQuery({
    queryKey: ["sigs", "public", slug],
    queryFn: () => api.get<PublicProgram>(`${PUBLIC_BASE}/program/${slug}`),
    retry: false,
  });
  if (isLoading) return <Skeleton className="h-96" />;
  if (error || !data) return <EmptyState icon={<Shield />} title="This SIG isn't taking requests" description="The link may be old, or switched off for now." />;
  const coalition = [...data.alliances, ...data.corporations];
  return (
    <div className="mx-auto max-w-3xl">
      <PageHeader icon={<Shield />} eyebrow="Special interest group" title={data.name} />
      <Card>
        <CardBody className="space-y-5">
          <p className="text-sm text-muted">This is {data.name}, run for the coalition. It is not recruitment into {data.site}.</p>
          {data.description && <Markdown text={data.description} linkBase={HOME} />}
          {coalition.length > 0 && (
            <div>
              <div className="mb-1.5 text-xs font-medium uppercase tracking-wider text-subtle">Open to pilots whose main is in</div>
              <div className="flex flex-wrap gap-1.5">{coalition.map((e) => <Badge key={e.id}>{e.name}{e.ticker ? ` [${e.ticker}]` : ""}</Badge>)}</div>
            </div>
          )}
          {data.requirements && (
            <div>
              <div className="mb-1.5 text-xs font-medium uppercase tracking-wider text-subtle">Requirements</div>
              <p className="text-sm">{data.requirements}</p>
            </div>
          )}
          {data.invite_only ? (
            <p className="text-sm text-muted">Invite only: the SIG's vetters open requests for the pilots they want.</p>
          ) : !data.taking_requests ? (
            <p className="text-sm text-muted">Not taking requests right now.</p>
          ) : user ? (
            <Link to={`${HOME}/join/${data.slug}`}><Button variant="primary">Request access</Button></Link>
          ) : (
            <a href={data.sign_in}><Button variant="primary">Sign in with EVE Online to request access</Button></a>
          )}
        </CardBody>
      </Card>
    </div>
  );
}
