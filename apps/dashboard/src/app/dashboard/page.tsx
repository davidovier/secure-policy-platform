import { Suspense } from "react";
import { createClient } from "@/lib/supabase/server";
import { EvidenceFilters } from "@/components/EvidenceFilters";
import { EvidenceTable } from "@/components/EvidenceTable";

interface SearchParams {
  repo?: string;
  decision?: string;
  from?: string;
  to?: string;
}

export default async function DashboardPage({
  searchParams,
}: {
  searchParams: Promise<SearchParams>;
}) {
  const params = await searchParams;
  const supabase = await createClient();

  let query = supabase
    .from("evidence")
    .select("id, created_at, repo, branch, stage, decision")
    .order("created_at", { ascending: false })
    .limit(100);

  if (params.repo) {
    query = query.ilike("repo", `%${params.repo}%`);
  }
  if (params.decision) {
    query = query.eq("decision", params.decision);
  }
  if (params.from) {
    query = query.gte("created_at", params.from);
  }
  if (params.to) {
    query = query.lte("created_at", params.to);
  }

  const { data: evidence, error } = await query;

  if (error) {
    console.error("Error fetching evidence:", error);
  }

  return (
    <div>
      <h1 className="text-2xl font-bold text-gray-900 dark:text-white mb-6">
        Policy Evidence
      </h1>

      <Suspense fallback={<div>Loading filters...</div>}>
        <EvidenceFilters />
      </Suspense>

      <EvidenceTable evidence={evidence ?? []} />
    </div>
  );
}
