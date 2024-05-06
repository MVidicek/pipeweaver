"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import Card, { CardHeader, CardTitle } from "@/components/ui/Card";
import Badge from "@/components/ui/Badge";
import { listPipelines, listRuns } from "@/lib/api";
import type { Pipeline, PipelineRun } from "@/lib/types";
import { GitBranch, Play, AlertTriangle, Clock } from "lucide-react";

export default function Dashboard() {
  const [pipelines, setPipelines] = useState<Pipeline[]>([]);
  const [runs, setRuns] = useState<PipelineRun[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([listPipelines(), listRuns()])
      .then(([p, r]) => {
        setPipelines(p);
        setRuns(r);
      })
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load dashboard"))
      .finally(() => setLoading(false));
  }, []);

  const activeRuns = runs.filter((r) => r.status === "running");
  const failedRecent = runs.filter((r) => {
    if (r.status !== "failed" || !r.started_at) return false;
    const age = Date.now() - new Date(r.started_at).getTime();
    return age < 24 * 60 * 60 * 1000;
  });
  const scheduled = pipelines.filter((p) => p.schedule);

  const stats = [
    {
      label: "Total Pipelines",
      value: pipelines.length,
      icon: GitBranch,
      color: "text-brand-600",
    },
    {
      label: "Active Runs",
      value: activeRuns.length,
      icon: Play,
      color: "text-green-600",
    },
    {
      label: "Failed (24h)",
      value: failedRecent.length,
      icon: AlertTriangle,
      color: "text-red-600",
    },
    {
      label: "Scheduled",
      value: scheduled.length,
      icon: Clock,
      color: "text-amber-600",
    },
  ];

  if (loading) {
    return (
      <div className="p-8">
        <p className="text-gray-500">Loading dashboard...</p>
      </div>
    );
  }

  return (
    <div className="p-8 space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Dashboard</h1>
        <p className="text-gray-500 mt-1">Pipeline overview and recent activity</p>
      </div>

      {error && (
        <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg text-sm">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {stats.map((stat) => (
          <Card key={stat.label}>
            <div className="flex items-center gap-3">
              <div className={`p-2 rounded-lg bg-gray-50 ${stat.color}`}>
                <stat.icon className="w-5 h-5" />
              </div>
              <div>
                <p className="text-2xl font-bold text-gray-900">{stat.value}</p>
                <p className="text-sm text-gray-500">{stat.label}</p>
              </div>
            </div>
          </Card>
        ))}
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Recent Runs</CardTitle>
        </CardHeader>
        {runs.length === 0 ? (
          <p className="text-gray-400 text-sm">
            No runs yet.{" "}
            <Link href="/pipelines" className="text-brand-600 hover:underline">
              Create a pipeline
            </Link>{" "}
            to get started.
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left text-gray-500 border-b">
                  <th className="pb-2 font-medium">Pipeline</th>
                  <th className="pb-2 font-medium">Status</th>
                  <th className="pb-2 font-medium">Started</th>
                  <th className="pb-2 font-medium">Duration</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {runs.slice(0, 10).map((run) => {
                  const pipeline = pipelines.find(
                    (p) => p.id === run.pipeline_id
                  );
                  const duration =
                    run.started_at && run.completed_at
                      ? `${((new Date(run.completed_at).getTime() - new Date(run.started_at).getTime()) / 1000).toFixed(1)}s`
                      : "-";
                  return (
                    <tr key={run.id} className="hover:bg-gray-50">
                      <td className="py-2">
                        <Link
                          href={`/pipelines/${run.pipeline_id}/runs`}
                          className="text-brand-600 hover:underline"
                        >
                          {pipeline?.name || run.pipeline_id.slice(0, 8)}
                        </Link>
                      </td>
                      <td className="py-2">
                        <Badge status={run.status} />
                      </td>
                      <td className="py-2 text-gray-500">
                        {run.started_at
                          ? new Date(run.started_at).toLocaleString()
                          : "-"}
                      </td>
                      <td className="py-2 text-gray-500">{duration}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  );
}
