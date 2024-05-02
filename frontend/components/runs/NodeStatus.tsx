"use client";

import { CheckCircle, XCircle, Clock, Loader2 } from "lucide-react";
import type { NodeRun } from "@/lib/types";

interface NodeStatusProps {
  nodeRun: NodeRun;
}

const STATUS_ICON = {
  completed: <CheckCircle className="w-4 h-4 text-green-500" />,
  failed: <XCircle className="w-4 h-4 text-red-500" />,
  running: <Loader2 className="w-4 h-4 text-blue-500 animate-spin" />,
  pending: <Clock className="w-4 h-4 text-gray-400" />,
  cancelled: <XCircle className="w-4 h-4 text-gray-400" />,
};

export default function NodeStatus({ nodeRun }: NodeStatusProps) {
  const duration =
    nodeRun.started_at && nodeRun.completed_at
      ? (
          (new Date(nodeRun.completed_at).getTime() -
            new Date(nodeRun.started_at).getTime()) /
          1000
        ).toFixed(1)
      : null;

  return (
    <div className="flex items-center gap-3 px-3 py-2 bg-gray-50 rounded-lg">
      {STATUS_ICON[nodeRun.status] || STATUS_ICON.pending}
      <div className="flex-1 min-w-0">
        <p className="text-sm font-medium text-gray-900 truncate">
          {nodeRun.node_id}
        </p>
        <div className="flex items-center gap-2 text-xs text-gray-500">
          {duration && <span>{duration}s</span>}
          {nodeRun.records_processed > 0 && (
            <span>{nodeRun.records_processed} records</span>
          )}
        </div>
      </div>
      {nodeRun.error && (
        <p className="text-xs text-red-600 truncate max-w-[200px]">
          {nodeRun.error}
        </p>
      )}
    </div>
  );
}
