"use client";

import { Database, Settings, HardDriveDownload } from "lucide-react";
import type { NodeType } from "@/lib/types";

interface NodePaletteProps {
  nodeTypes: {
    sources: NodeType[];
    transforms: NodeType[];
    sinks: NodeType[];
  } | null;
}

interface PaletteItemProps {
  nodeType: NodeType;
  icon: React.ReactNode;
  color: string;
}

function PaletteItem({ nodeType, icon, color }: PaletteItemProps) {
  const onDragStart = (e: React.DragEvent) => {
    e.dataTransfer.setData(
      "application/pipeweaver-node",
      JSON.stringify(nodeType)
    );
    e.dataTransfer.effectAllowed = "move";
  };

  return (
    <div
      draggable
      onDragStart={onDragStart}
      className={`flex items-center gap-2 px-3 py-2 rounded-lg border cursor-grab active:cursor-grabbing hover:shadow-sm transition-shadow ${color}`}
    >
      {icon}
      <span className="text-sm font-medium text-gray-700">
        {nodeType.label}
      </span>
    </div>
  );
}

export default function NodePalette({ nodeTypes }: NodePaletteProps) {
  if (!nodeTypes) {
    return (
      <div className="w-56 bg-white border-r border-gray-200 p-4">
        <p className="text-sm text-gray-400">Loading node types...</p>
      </div>
    );
  }

  return (
    <div className="w-56 bg-white border-r border-gray-200 p-4 overflow-y-auto">
      <h3 className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-3">
        Node Palette
      </h3>

      <div className="space-y-4">
        <div>
          <h4 className="text-xs font-medium text-emerald-700 mb-2">Sources</h4>
          <div className="space-y-1.5">
            {nodeTypes.sources.map((nt) => (
              <PaletteItem
                key={nt.subtype}
                nodeType={nt}
                icon={<Database className="w-4 h-4 text-emerald-600" />}
                color="border-emerald-200 bg-emerald-50"
              />
            ))}
          </div>
        </div>

        <div>
          <h4 className="text-xs font-medium text-amber-700 mb-2">Transforms</h4>
          <div className="space-y-1.5">
            {nodeTypes.transforms.map((nt) => (
              <PaletteItem
                key={nt.subtype}
                nodeType={nt}
                icon={<Settings className="w-4 h-4 text-amber-600" />}
                color="border-amber-200 bg-amber-50"
              />
            ))}
          </div>
        </div>

        <div>
          <h4 className="text-xs font-medium text-violet-700 mb-2">Sinks</h4>
          <div className="space-y-1.5">
            {nodeTypes.sinks.map((nt) => (
              <PaletteItem
                key={nt.subtype}
                nodeType={nt}
                icon={<HardDriveDownload className="w-4 h-4 text-violet-600" />}
                color="border-violet-200 bg-violet-50"
              />
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
