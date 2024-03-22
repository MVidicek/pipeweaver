"use client";

import { useState, useEffect } from "react";
import Input from "@/components/ui/Input";
import Select from "@/components/ui/Select";
import Button from "@/components/ui/Button";
import type { PipelineNode } from "@/lib/types";

interface NodeConfigPanelProps {
  node: PipelineNode | null;
  onUpdate: (nodeId: string, config: Record<string, unknown>) => void;
  onClose: () => void;
}

export default function NodeConfigPanel({
  node,
  onUpdate,
  onClose,
}: NodeConfigPanelProps) {
  const [config, setConfig] = useState<Record<string, unknown>>({});

  useEffect(() => {
    if (node) {
      setConfig({ ...node.config });
    }
  }, [node]);

  if (!node) return null;

  const updateField = (key: string, value: unknown) => {
    setConfig((prev) => ({ ...prev, [key]: value }));
  };

  const handleSave = () => {
    onUpdate(node.id, config);
  };

  const renderSourceConfig = () => {
    switch (node.subtype) {
      case "postgres":
      case "mysql":
        return (
          <>
            <Input label="Host" value={(config.host as string) || ""} onChange={(e) => updateField("host", e.target.value)} />
            <Input label="Port" type="number" value={(config.port as number) || ""} onChange={(e) => updateField("port", parseInt(e.target.value))} />
            <Input label="Database" value={(config.database as string) || ""} onChange={(e) => updateField("database", e.target.value)} />
            <Input label="User" value={(config.user as string) || ""} onChange={(e) => updateField("user", e.target.value)} />
            <Input label="Password" type="password" value={(config.password as string) || ""} onChange={(e) => updateField("password", e.target.value)} />
            <Input label="Query" value={(config.query as string) || ""} onChange={(e) => updateField("query", e.target.value)} />
          </>
        );
      case "csv":
        return (
          <>
            <Input label="File Path" value={(config.path as string) || ""} onChange={(e) => updateField("path", e.target.value)} />
            <Input label="Delimiter" value={(config.delimiter as string) || ","} onChange={(e) => updateField("delimiter", e.target.value)} />
          </>
        );
      case "rest_api":
        return (
          <>
            <Input label="URL" value={(config.url as string) || ""} onChange={(e) => updateField("url", e.target.value)} />
            <Select
              label="Method"
              value={(config.method as string) || "GET"}
              onChange={(e) => updateField("method", e.target.value)}
              options={[
                { value: "GET", label: "GET" },
                { value: "POST", label: "POST" },
              ]}
            />
            <Input label="Data Path" value={(config.data_path as string) || ""} onChange={(e) => updateField("data_path", e.target.value)} placeholder="e.g. results.items" />
          </>
        );
      case "s3":
        return (
          <>
            <Input label="Bucket" value={(config.bucket as string) || ""} onChange={(e) => updateField("bucket", e.target.value)} />
            <Input label="Key" value={(config.key as string) || ""} onChange={(e) => updateField("key", e.target.value)} />
            <Input label="Region" value={(config.region as string) || "us-east-1"} onChange={(e) => updateField("region", e.target.value)} />
          </>
        );
      default:
        return <p className="text-sm text-gray-500">No configuration available</p>;
    }
  };

  const renderTransformConfig = () => {
    switch (node.subtype) {
      case "filter":
        return (
          <div className="space-y-2">
            <p className="text-xs text-gray-500">
              Filter conditions (JSON array of {`{field, operator, value}`})
            </p>
            <textarea
              className="w-full h-32 rounded-lg border border-gray-300 p-2 text-sm font-mono"
              value={JSON.stringify(config.conditions || [], null, 2)}
              onChange={(e) => {
                try {
                  updateField("conditions", JSON.parse(e.target.value));
                } catch {}
              }}
            />
            <Select
              label="Logic"
              value={(config.logic as string) || "and"}
              onChange={(e) => updateField("logic", e.target.value)}
              options={[
                { value: "and", label: "AND" },
                { value: "or", label: "OR" },
              ]}
            />
          </div>
        );
      case "map":
        return (
          <div className="space-y-2">
            <p className="text-xs text-gray-500">Rename mappings (JSON)</p>
            <textarea
              className="w-full h-20 rounded-lg border border-gray-300 p-2 text-sm font-mono"
              value={JSON.stringify(config.rename || {}, null, 2)}
              onChange={(e) => {
                try {
                  updateField("rename", JSON.parse(e.target.value));
                } catch {}
              }}
            />
            <p className="text-xs text-gray-500">Drop columns (comma-separated)</p>
            <Input
              value={((config.drop as string[]) || []).join(", ")}
              onChange={(e) =>
                updateField(
                  "drop",
                  e.target.value.split(",").map((s) => s.trim()).filter(Boolean)
                )
              }
            />
          </div>
        );
      case "aggregate":
        return (
          <div className="space-y-2">
            <Input
              label="Group By (comma-separated)"
              value={((config.group_by as string[]) || []).join(", ")}
              onChange={(e) =>
                updateField(
                  "group_by",
                  e.target.value.split(",").map((s) => s.trim()).filter(Boolean)
                )
              }
            />
            <p className="text-xs text-gray-500">
              Aggregations (JSON array of {`{field, function, alias}`})
            </p>
            <textarea
              className="w-full h-32 rounded-lg border border-gray-300 p-2 text-sm font-mono"
              value={JSON.stringify(config.aggregations || [], null, 2)}
              onChange={(e) => {
                try {
                  updateField("aggregations", JSON.parse(e.target.value));
                } catch {}
              }}
            />
          </div>
        );
      case "custom_python":
        return (
          <div className="space-y-2">
            <p className="text-xs text-gray-500">
              Python code (use `data` as input, assign to `result`)
            </p>
            <textarea
              className="w-full h-40 rounded-lg border border-gray-300 p-2 text-sm font-mono"
              value={(config.code as string) || ""}
              onChange={(e) => updateField("code", e.target.value)}
              placeholder={'result = [r for r in data if r["amount"] > 100]'}
            />
          </div>
        );
      default:
        return <p className="text-sm text-gray-500">No configuration available</p>;
    }
  };

  const renderSinkConfig = () => {
    const baseFields = (
      <Select
        label="Write Mode"
        value={(config.mode as string) || "insert"}
        onChange={(e) => updateField("mode", e.target.value)}
        options={[
          { value: "insert", label: "Insert" },
          { value: "upsert", label: "Upsert" },
          { value: "replace", label: "Replace" },
          { value: "overwrite", label: "Overwrite" },
          { value: "append", label: "Append" },
        ]}
      />
    );
    return (
      <>
        {renderSourceConfig()}
        {node.subtype !== "rest_api" && baseFields}
        {node.subtype === "postgres" && config.mode === "upsert" && (
          <Input
            label="Conflict Column"
            value={(config.conflict_column as string) || ""}
            onChange={(e) => updateField("conflict_column", e.target.value)}
          />
        )}
      </>
    );
  };

  return (
    <div className="w-80 bg-white border-l border-gray-200 p-4 overflow-y-auto">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-sm font-semibold text-gray-900">
          {node.label || node.subtype}
        </h3>
        <button
          onClick={onClose}
          className="text-gray-400 hover:text-gray-600 text-sm"
        >
          Close
        </button>
      </div>

      <div className="space-y-3">
        <Input
          label="Label"
          value={node.label}
          onChange={(e) => {
            /* label updates handled via parent */
          }}
          disabled
        />

        <div className="text-xs text-gray-400 uppercase tracking-wider mt-2">
          Configuration
        </div>

        {node.type === "source" && renderSourceConfig()}
        {node.type === "transform" && renderTransformConfig()}
        {node.type === "sink" && renderSinkConfig()}
      </div>

      <div className="mt-6">
        <Button onClick={handleSave} size="sm" className="w-full">
          Apply Changes
        </Button>
      </div>
    </div>
  );
}
