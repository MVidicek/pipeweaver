"use client";

import Badge from "@/components/ui/Badge";
import NodeStatus from "./NodeStatus";
import type { PipelineRun } from "@/lib/types";

interface RunTimelineProps {
  run: PipelineRun;
}

export default function RunTimeline({ run }: RunTimelineProps) {
  const duration =
    run.started_at && run.completed_at
      ? (
          (new Date(run.completed_at).getTime() -
            new Date(run.started_at).getTime()) /
          1000
        ).toFixed(1)
      : null;

  return (
    <div className="space-y-4">
      <div className="flex items-center gap-3">
        <Badge status={run.status} />
        {duration && (
          <span className="text-sm text-gray-500">{duration}s total</span>
        )}
        {run.started_at && (
          <span className="text-sm text-gray-400">
            {new Date(run.started_at).toLocaleString()}
          </span>
        )}
      </div>

      {run.error && (
        <div className="bg-red-50 border border-red-200 rounded-lg p-3">
          <p className="text-sm text-red-700">{run.error}</p>
        </div>
      )}

      <div className="space-y-2">
        <h4 className="text-sm font-medium text-gray-700">Node Execution</h4>
        {run.node_runs.length === 0 ? (
          <p className="text-sm text-gray-400">No node data available</p>
        ) : (
          <div className="space-y-1.5">
            {run.node_runs.map((nr) => (
              <NodeStatus key={nr.id} nodeRun={nr} />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
