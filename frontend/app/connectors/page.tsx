"use client";

import { useEffect, useState } from "react";
import Card, { CardHeader, CardTitle } from "@/components/ui/Card";
import Button from "@/components/ui/Button";
import Dialog from "@/components/ui/Dialog";
import Input from "@/components/ui/Input";
import Select from "@/components/ui/Select";
import { listConnectors, createConnector, deleteConnector } from "@/lib/api";
import type { ConnectorConfig } from "@/lib/types";
import { Plus, Trash2, Database, Globe, HardDrive, Cloud } from "lucide-react";

const CONNECTOR_TYPES = [
  { value: "postgres", label: "PostgreSQL" },
  { value: "mysql", label: "MySQL" },
  { value: "rest_api", label: "REST API" },
  { value: "s3", label: "AWS S3" },
  { value: "csv", label: "CSV File" },
];

const TYPE_ICONS: Record<string, React.ReactNode> = {
  postgres: <Database className="w-5 h-5 text-blue-600" />,
  mysql: <Database className="w-5 h-5 text-orange-600" />,
  rest_api: <Globe className="w-5 h-5 text-green-600" />,
  s3: <Cloud className="w-5 h-5 text-amber-600" />,
  csv: <HardDrive className="w-5 h-5 text-gray-600" />,
};

export default function ConnectorsPage() {
  const [connectors, setConnectors] = useState<ConnectorConfig[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [showCreate, setShowCreate] = useState(false);
  const [newName, setNewName] = useState("");
  const [newType, setNewType] = useState("postgres");
  const [configFields, setConfigFields] = useState<Record<string, string>>({});

  const load = () => {
    listConnectors()
      .then(setConnectors)
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load connectors"))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, []);

  const handleCreate = async () => {
    if (!newName.trim()) return;
    try {
      const config: Record<string, unknown> = {};
      for (const [k, v] of Object.entries(configFields)) {
        if (v) config[k] = v;
      }
      await createConnector({ name: newName, type: newType, config });
      setShowCreate(false);
      setNewName("");
      setConfigFields({});
      load();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to create connector");
    }
  };

  const handleDelete = async (id: string) => {
    if (!confirm("Delete this connector?")) return;
    await deleteConnector(id);
    load();
  };

  const renderConfigForm = () => {
    const fields: { key: string; label: string; type?: string }[] = [];
    switch (newType) {
      case "postgres":
      case "mysql":
        fields.push(
          { key: "host", label: "Host" },
          { key: "port", label: "Port" },
          { key: "database", label: "Database" },
          { key: "user", label: "User" },
          { key: "password", label: "Password", type: "password" }
        );
        break;
      case "rest_api":
        fields.push(
          { key: "url", label: "Base URL" },
          { key: "auth_type", label: "Auth Type" },
          { key: "auth_token", label: "Auth Token", type: "password" }
        );
        break;
      case "s3":
        fields.push(
          { key: "bucket", label: "Bucket" },
          { key: "region", label: "Region" },
          { key: "aws_access_key_id", label: "Access Key ID" },
          { key: "aws_secret_access_key", label: "Secret Access Key", type: "password" }
        );
        break;
      case "csv":
        fields.push(
          { key: "path", label: "File Path" },
          { key: "delimiter", label: "Delimiter" }
        );
        break;
    }

    return fields.map((f) => (
      <Input
        key={f.key}
        label={f.label}
        type={f.type || "text"}
        value={configFields[f.key] || ""}
        onChange={(e) =>
          setConfigFields((prev) => ({ ...prev, [f.key]: e.target.value }))
        }
      />
    ));
  };

  if (loading) {
    return (
      <div className="p-8">
        <p className="text-gray-500">Loading connectors...</p>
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
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Connectors</h1>
          <p className="text-gray-500 mt-1">
            Manage data source and sink configurations
          </p>
        </div>
        <Button onClick={() => setShowCreate(true)}>
          <Plus className="w-4 h-4 mr-1" />
          New Connector
        </Button>
      </div>

      {connectors.length === 0 ? (
        <Card>
          <div className="text-center py-8">
            <p className="text-gray-500 mb-4">No connectors configured</p>
            <Button onClick={() => setShowCreate(true)}>
              Add your first connector
            </Button>
          </div>
        </Card>
      ) : (
        <div className="grid gap-4">
          {connectors.map((c) => (
            <Card key={c.id}>
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  {TYPE_ICONS[c.type] || TYPE_ICONS.csv}
                  <div>
                    <p className="font-medium text-gray-900">{c.name}</p>
                    <p className="text-sm text-gray-500">
                      {CONNECTOR_TYPES.find((ct) => ct.value === c.type)?.label || c.type}
                    </p>
                  </div>
                </div>
                <div className="flex items-center gap-3">
                  <span className="text-xs text-gray-400">
                    {new Date(c.created_at).toLocaleDateString()}
                  </span>
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => handleDelete(c.id)}
                  >
                    <Trash2 className="w-4 h-4 text-red-500" />
                  </Button>
                </div>
              </div>
            </Card>
          ))}
        </div>
      )}

      <Dialog
        open={showCreate}
        onClose={() => setShowCreate(false)}
        title="New Connector"
      >
        <div className="space-y-4">
          <Input
            label="Name"
            value={newName}
            onChange={(e) => setNewName(e.target.value)}
            placeholder="Production Database"
          />
          <Select
            label="Type"
            value={newType}
            onChange={(e) => {
              setNewType(e.target.value);
              setConfigFields({});
            }}
            options={CONNECTOR_TYPES}
          />
          {renderConfigForm()}
          <div className="flex justify-end gap-2">
            <Button variant="secondary" onClick={() => setShowCreate(false)}>
              Cancel
            </Button>
            <Button onClick={handleCreate}>Create</Button>
          </div>
        </div>
      </Dialog>
    </div>
  );
}
