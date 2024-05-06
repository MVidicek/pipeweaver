"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import Card from "@/components/ui/Card";
import Button from "@/components/ui/Button";
import Badge from "@/components/ui/Badge";
import Dialog from "@/components/ui/Dialog";
import Input from "@/components/ui/Input";
import { listPipelines, createPipeline, deletePipeline } from "@/lib/api";
import type { Pipeline } from "@/lib/types";
import { Plus, Trash2, Edit3, Play } from "lucide-react";

export default function PipelinesPage() {
  const router = useRouter();
  const [pipelines, setPipelines] = useState<Pipeline[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [showCreate, setShowCreate] = useState(false);
  const [newName, setNewName] = useState("");
  const [newDesc, setNewDesc] = useState("");

  const load = () => {
    listPipelines()
      .then(setPipelines)
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load pipelines"))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, []);

  const handleCreate = async () => {
    if (!newName.trim()) return;
    try {
      const p = await createPipeline({ name: newName, description: newDesc });
      setShowCreate(false);
      setNewName("");
      setNewDesc("");
      router.push(`/pipelines/${p.id}/editor`);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to create pipeline");
    }
  };

  const handleDelete = async (id: string) => {
    if (!confirm("Delete this pipeline?")) return;
    await deletePipeline(id);
    load();
  };

  if (loading) {
    return (
      <div className="p-8">
        <p className="text-gray-500">Loading pipelines...</p>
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
          <h1 className="text-2xl font-bold text-gray-900">Pipelines</h1>
          <p className="text-gray-500 mt-1">Manage your data pipelines</p>
        </div>
        <Button onClick={() => setShowCreate(true)}>
          <Plus className="w-4 h-4 mr-1" />
          New Pipeline
        </Button>
      </div>

      {pipelines.length === 0 ? (
        <Card>
          <div className="text-center py-8">
            <p className="text-gray-500 mb-4">No pipelines yet</p>
            <Button onClick={() => setShowCreate(true)}>
              Create your first pipeline
            </Button>
          </div>
        </Card>
      ) : (
        <div className="grid gap-4">
          {pipelines.map((p) => (
            <Card key={p.id} className="hover:shadow-md transition-shadow">
              <div className="flex items-center justify-between">
                <div className="flex-1">
                  <div className="flex items-center gap-3">
                    <Link
                      href={`/pipelines/${p.id}/editor`}
                      className="text-lg font-semibold text-gray-900 hover:text-brand-600"
                    >
                      {p.name}
                    </Link>
                    {p.schedule && (
                      <span className="text-xs bg-blue-100 text-blue-700 px-2 py-0.5 rounded-full">
                        {p.schedule}
                      </span>
                    )}
                    {!p.is_active && (
                      <Badge status="cancelled" className="!text-xs" />
                    )}
                  </div>
                  {p.description && (
                    <p className="text-sm text-gray-500 mt-1">{p.description}</p>
                  )}
                  <div className="flex items-center gap-4 mt-2 text-xs text-gray-400">
                    <span>v{p.version}</span>
                    <span>{(p.nodes as unknown[])?.length || 0} nodes</span>
                    <span>Updated {new Date(p.updated_at).toLocaleDateString()}</span>
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <Link href={`/pipelines/${p.id}/editor`}>
                    <Button variant="ghost" size="sm">
                      <Edit3 className="w-4 h-4" />
                    </Button>
                  </Link>
                  <Link href={`/pipelines/${p.id}/runs`}>
                    <Button variant="ghost" size="sm">
                      <Play className="w-4 h-4" />
                    </Button>
                  </Link>
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => handleDelete(p.id)}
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
        title="New Pipeline"
      >
        <div className="space-y-4">
          <Input
            label="Name"
            value={newName}
            onChange={(e) => setNewName(e.target.value)}
            placeholder="My Pipeline"
          />
          <Input
            label="Description"
            value={newDesc}
            onChange={(e) => setNewDesc(e.target.value)}
            placeholder="What does this pipeline do?"
          />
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
