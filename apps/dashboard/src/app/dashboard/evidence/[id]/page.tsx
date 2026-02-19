import Link from "next/link";
import { notFound } from "next/navigation";
import { createClient } from "@/lib/supabase/server";
import { CopySnippetButton } from "@/components/CopySnippetButton";

interface EvidenceDetailPageProps {
  params: Promise<{ id: string }>;
}

export default async function EvidenceDetailPage({
  params,
}: EvidenceDetailPageProps) {
  const { id } = await params;
  const supabase = await createClient();

  const { data: evidence, error } = await supabase
    .from("evidence")
    .select("*")
    .eq("id", id)
    .single();

  if (error || !evidence) {
    notFound();
  }

  const githubSnippet = `# Add to your GitHub Actions workflow
- name: Evaluate Policy
  run: |
    curl -X POST \\
      -H "Authorization: Bearer \${{ secrets.POLICY_API_TOKEN }}" \\
      -H "Content-Type: application/json" \\
      -d '{
        "team_id": "\${{ github.repository_owner }}",
        "repo": "\${{ github.repository }}",
        "branch": "\${{ github.ref_name }}",
        "stage": "deploy",
        "findings": {
          "critical_vulns": 0,
          "high_vulns": 0,
          "sast_high": 0
        }
      }' \\
      https://your-api.vercel.app/v1/policy/evaluate`;

  return (
    <div>
      <div className="mb-6">
        <Link
          href="/dashboard"
          className="text-primary-600 hover:text-primary-700 dark:text-primary-400 text-sm"
        >
          ← Back to dashboard
        </Link>
      </div>

      <div className="bg-white dark:bg-gray-800 rounded-lg shadow p-6 mb-6">
        <div className="flex items-center justify-between mb-6">
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">
            Evidence Detail
          </h1>
          <span
            className={`inline-flex px-3 py-1 text-sm font-semibold rounded-full ${
              evidence.decision === "allow"
                ? "bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-400"
                : "bg-red-100 text-red-800 dark:bg-red-900/30 dark:text-red-400"
            }`}
          >
            {evidence.decision.toUpperCase()}
          </span>
        </div>

        <dl className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <dt className="text-sm font-medium text-gray-500 dark:text-gray-400">
              ID
            </dt>
            <dd className="mt-1 text-sm text-gray-900 dark:text-white font-mono">
              {evidence.id}
            </dd>
          </div>
          <div>
            <dt className="text-sm font-medium text-gray-500 dark:text-gray-400">
              Timestamp
            </dt>
            <dd className="mt-1 text-sm text-gray-900 dark:text-white">
              {new Date(evidence.created_at).toLocaleString()}
            </dd>
          </div>
          <div>
            <dt className="text-sm font-medium text-gray-500 dark:text-gray-400">
              Repository
            </dt>
            <dd className="mt-1 text-sm text-gray-900 dark:text-white">
              {evidence.repo}
            </dd>
          </div>
          <div>
            <dt className="text-sm font-medium text-gray-500 dark:text-gray-400">
              Branch
            </dt>
            <dd className="mt-1 text-sm text-gray-900 dark:text-white">
              {evidence.branch ?? "-"}
            </dd>
          </div>
          <div>
            <dt className="text-sm font-medium text-gray-500 dark:text-gray-400">
              Stage
            </dt>
            <dd className="mt-1 text-sm text-gray-900 dark:text-white">
              {evidence.stage ?? "-"}
            </dd>
          </div>
          <div>
            <dt className="text-sm font-medium text-gray-500 dark:text-gray-400">
              Payload Hash
            </dt>
            <dd className="mt-1 text-sm text-gray-900 dark:text-white font-mono text-xs break-all">
              {evidence.payload_hash}
            </dd>
          </div>
        </dl>
      </div>

      {evidence.reasons && evidence.reasons.length > 0 && (
        <div className="bg-white dark:bg-gray-800 rounded-lg shadow p-6 mb-6">
          <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
            Reasons
          </h2>
          <ul className="space-y-2">
            {evidence.reasons.map((reason: string, i: number) => (
              <li
                key={i}
                className="flex items-start gap-2 text-sm text-gray-700 dark:text-gray-300"
              >
                <span className="text-red-500 mt-0.5">•</span>
                {reason}
              </li>
            ))}
          </ul>
        </div>
      )}

      {evidence.recommendations && evidence.recommendations.length > 0 && (
        <div className="bg-white dark:bg-gray-800 rounded-lg shadow p-6 mb-6">
          <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
            Recommendations
          </h2>
          <ul className="space-y-2">
            {evidence.recommendations.map((rec: string, i: number) => (
              <li
                key={i}
                className="flex items-start gap-2 text-sm text-gray-700 dark:text-gray-300"
              >
                <span className="text-primary-500 mt-0.5">→</span>
                {rec}
              </li>
            ))}
          </ul>
        </div>
      )}

      <div className="bg-white dark:bg-gray-800 rounded-lg shadow p-6 mb-6">
        <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
          Raw Payload
        </h2>
        <details>
          <summary className="cursor-pointer text-sm text-primary-600 dark:text-primary-400 mb-2">
            Click to expand
          </summary>
          <pre className="bg-gray-100 dark:bg-gray-900 p-4 rounded-lg overflow-x-auto text-xs text-gray-800 dark:text-gray-200">
            {JSON.stringify(evidence.raw_payload, null, 2)}
          </pre>
        </details>
      </div>

      <div className="bg-white dark:bg-gray-800 rounded-lg shadow p-6">
        <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
          GitHub Actions Integration
        </h2>
        <CopySnippetButton snippet={githubSnippet} />
        <pre className="mt-4 bg-gray-100 dark:bg-gray-900 p-4 rounded-lg overflow-x-auto text-xs text-gray-800 dark:text-gray-200">
          {githubSnippet}
        </pre>
      </div>
    </div>
  );
}
