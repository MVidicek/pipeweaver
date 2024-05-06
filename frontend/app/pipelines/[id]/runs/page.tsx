"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import Card, { CardHeader, CardTitle } from "@/components/ui/Card";
import Badge from "@/components/ui/Badge";
import Button from "@/components/ui/Button";
import RunTimeline from "@/components/runs/RunTimeline";
import { getPipeline, listRuns, triggerRun, getRun } from "@/lib/api";
import type { Pipeline, PipelineRun } from "@/lib/types";
import { Play, ArrowLeft, RefreshCw } from "lucide-react";

export default function RunsPage() {
  const params = useParams();
  const pipelineId = params.id as string;

  const [pipeline, setPipeline] = useState<Pipeline | null>(null);
  const [runs, setRuns] = useState<PipelineRun[]>([]);
  const [selectedRun, setSelectedRun] = useState<PipelineRun | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    try {
      const [p, r] = await Promise.all([
        getPipeline(pipelineId),
        listRuns(pipelineId),
      ]);
      setPipeline(p);
      setRuns(r);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load runs");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [pipelineId]);

  const handleRun = async () => {
    await triggerRun(pipelineId);
    setTimeout(load, 1000);
  };

  const handleSelectRun = async (run: PipelineRun) => {
    try {
      const detailed = await getRun(run.id);
      setSelectedRun(detailed);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load run details");
    }
  };

  if (loading) {
    return (
      <div className="p-8">
        <p className="text-gray-500">Loading runs...</p>
      </div>
    );
  }

  return (
    <div className="p-8 space-y-6">
      {error && (
        <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg text-sm">
          {error}
        </div>
      )}

      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <Link href="/pipelines">
            <Button variant="ghost" size="sm">
              <ArrowLeft className="w-4 h-4" />
            </Button>
          </Link>
          <div>
            <h1 className="text-2xl font-bold text-gray-900">
              {pipeline?.name} - Runs
            </h1>
            <p className="text-gray-500 mt-1">Execution history</p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="secondary" size="sm" onClick={load}>
            <RefreshCw className="w-4 h-4 mr-1" />
            Refresh
          </Button>
          <Button size="sm" onClick={handleRun}>
            <Play className="w-4 h-4 mr-1" />
            Run Now
          </Button>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card>
          <CardHeader>
            <CardTitle>Run History</CardTitle>
          </CardHeader>
          {runs.length === 0 ? (
            <p className="text-sm text-gray-400">No runs yet</p>
          ) : (
            <div className="space-y-2">
              {runs.map((run) => {
                const duration =
                  run.started_at && run.completed_at
                    ? `${((new Date(run.completed_at).getTime() - new Date(run.started_at).getTime()) / 1000).toFixed(1)}s`
                    : "-";
                return (
                  <button
                    key={run.id}
                    onClick={() => handleSelectRun(run)}
                    className={`w-full text-left px-3 py-2 rounded-lg border transition-colors ${
                      selectedRun?.id === run.id
                        ? "border-brand-500 bg-brand-50"
                        : "border-gray-200 hover:bg-gray-50"
                    }`}
                  >
                    <div className="flex items-center justify-between">
                      <Badge status={run.status} />
                      <span className="text-xs text-gray-400">{duration}</span>
                    </div>
                    <p className="text-xs text-gray-500 mt-1">
                      {run.started_at
                        ? new Date(run.started_at).toLocaleString()
                        : "Pending"}
                    </p>
                  </button>
                );
              })}
            </div>
          )}
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Run Details</CardTitle>
          </CardHeader>
          {selectedRun ? (
            <RunTimeline run={selectedRun} />
          ) : (
            <p className="text-sm text-gray-400">
              Select a run to view details
            </p>
          )}
        </Card>
      </div>
    </div>
  );
}
