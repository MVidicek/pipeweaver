"use client";

import { memo } from "react";
import { Handle, Position, type NodeProps } from "reactflow";
import { Settings } from "lucide-react";

interface TransformNodeData {
  label: string;
  subtype: string;
  config: Record<string, unknown>;
  status?: string;
}

function TransformNode({ data, selected }: NodeProps<TransformNodeData>) {
  const subtypeLabel = data.subtype?.replace("_", " ") || "Transform";

  let configSummary = subtypeLabel;
  if (data.subtype === "filter") {
    const conditions = data.config?.conditions as Array<Record<string, unknown>>;
    if (conditions?.length) {
      configSummary = `${conditions.length} condition${conditions.length > 1 ? "s" : ""}`;
    }
  } else if (data.subtype === "map") {
    const rename = data.config?.rename as Record<string, string>;
    const computed = data.config?.computed as unknown[];
    const parts: string[] = [];
    if (rename && Object.keys(rename).length) parts.push(`${Object.keys(rename).length} renames`);
    if (computed?.length) parts.push(`${computed.length} computed`);
    if (parts.length) configSummary = parts.join(", ");
  } else if (data.subtype === "aggregate") {
    const groupBy = data.config?.group_by as string[];
    if (groupBy?.length) configSummary = `by ${groupBy.join(", ")}`;
  }

  return (
    <div
      className={`px-4 py-3 rounded-lg border-2 bg-white shadow-sm min-w-[180px] ${
        selected ? "border-brand-500 ring-2 ring-brand-200" : "border-amber-400"
      }`}
    >
      <Handle
        type="target"
        position={Position.Top}
        className="!w-3 !h-3 !bg-amber-500 !border-2 !border-white"
      />
      <div className="flex items-center gap-2 mb-1">
        <Settings className="w-4 h-4 text-amber-600" />
        <span className="text-sm font-semibold text-gray-900 truncate">
          {data.label || "Transform"}
        </span>
      </div>
      <p className="text-xs text-gray-500 truncate">{configSummary}</p>
      {data.status && (
        <div className="mt-1">
          <span
            className={`text-xs px-1.5 py-0.5 rounded ${
              data.status === "completed"
                ? "bg-green-100 text-green-700"
                : data.status === "running"
                ? "bg-blue-100 text-blue-700"
                : data.status === "failed"
                ? "bg-red-100 text-red-700"
                : "bg-gray-100 text-gray-600"
            }`}
          >
            {data.status}
          </span>
        </div>
      )}
      <Handle
        type="source"
        position={Position.Bottom}
        className="!w-3 !h-3 !bg-amber-500 !border-2 !border-white"
      />
    </div>
  );
}

export default memo(TransformNode);
