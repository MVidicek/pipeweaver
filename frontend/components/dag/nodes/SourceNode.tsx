"use client";

import { memo } from "react";
import { Handle, Position, type NodeProps } from "reactflow";
import { Database } from "lucide-react";

interface SourceNodeData {
  label: string;
  subtype: string;
  config: Record<string, unknown>;
  status?: string;
}

function SourceNode({ data, selected }: NodeProps<SourceNodeData>) {
  const detail =
    (data.config?.table as string) ||
    (data.config?.query as string)?.slice(0, 30) ||
    (data.config?.url as string) ||
    (data.config?.path as string) ||
    data.subtype;

  return (
    <div
      className={`px-4 py-3 rounded-lg border-2 bg-white shadow-sm min-w-[180px] ${
        selected ? "border-brand-500 ring-2 ring-brand-200" : "border-emerald-400"
      }`}
    >
      <div className="flex items-center gap-2 mb-1">
        <Database className="w-4 h-4 text-emerald-600" />
        <span className="text-sm font-semibold text-gray-900 truncate">
          {data.label || "Source"}
        </span>
      </div>
      <p className="text-xs text-gray-500 truncate">{detail}</p>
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
        className="!w-3 !h-3 !bg-emerald-500 !border-2 !border-white"
      />
    </div>
  );
}

export default memo(SourceNode);
