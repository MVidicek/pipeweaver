"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import Card, { CardHeader, CardTitle } from "@/components/ui/Card";
import Button from "@/components/ui/Button";
import Input from "@/components/ui/Input";
import { getPipeline, updatePipeline, deletePipeline } from "@/lib/api";
import type { Pipeline } from "@/lib/types";
import { ArrowLeft, Save, Trash2 } from "lucide-react";

export default function SettingsPage() {
  const params = useParams();
  const router = useRouter();
  const pipelineId = params.id as string;

  const [pipeline, setPipeline] = useState<Pipeline | null>(null);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [schedule, setSchedule] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getPipeline(pipelineId)
      .then((p) => {
        setPipeline(p);
        setName(p.name);
        setDescription(p.description);
        setSchedule(p.schedule || "");
      })
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load settings"));
  }, [pipelineId]);

  const handleSave = async () => {
    setSaving(true);
    try {
      const updated = await updatePipeline(pipelineId, {
        name,
        description,
        schedule: schedule || null,
      } as any);
      setPipeline(updated);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to save settings");
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async () => {
    if (!confirm("Are you sure you want to delete this pipeline? This cannot be undone.")) return;
    await deletePipeline(pipelineId);
    router.push("/pipelines");
  };

  if (!pipeline) {
    return (
      <div className="p-8">
        <p className="text-gray-500">Loading settings...</p>
      </div>
    );
  }

  return (
    <div className="p-8 space-y-6 max-w-2xl">
      {error && (
        <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg text-sm">
          {error}
        </div>
      )}

      <div className="flex items-center gap-3">
        <Link href={`/pipelines/${pipelineId}/editor`}>
          <Button variant="ghost" size="sm">
            <ArrowLeft className="w-4 h-4" />
          </Button>
        </Link>
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Pipeline Settings</h1>
          <p className="text-gray-500 mt-1">{pipeline.name}</p>
        </div>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>General</CardTitle>
        </CardHeader>
        <div className="space-y-4">
          <Input
            label="Name"
            value={name}
            onChange={(e) => setName(e.target.value)}
          />
          <Input
            label="Description"
            value={description}
            onChange={(e) => setDescription(e.target.value)}
          />
          <Input
            label="Schedule (cron expression)"
            value={schedule}
            onChange={(e) => setSchedule(e.target.value)}
            placeholder="0 */6 * * *"
          />
          <p className="text-xs text-gray-400">
            Format: minute hour day_of_month month day_of_week (e.g. &quot;0 9 * * 1-5&quot; for weekdays at 9am)
          </p>
          <Button onClick={handleSave} disabled={saving}>
            <Save className="w-4 h-4 mr-1" />
            {saving ? "Saving..." : "Save Settings"}
          </Button>
        </div>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Danger Zone</CardTitle>
        </CardHeader>
        <div className="space-y-3">
          <p className="text-sm text-gray-500">
            Deleting a pipeline removes all associated runs and configuration.
          </p>
          <Button variant="danger" onClick={handleDelete}>
            <Trash2 className="w-4 h-4 mr-1" />
            Delete Pipeline
          </Button>
        </div>
      </Card>
    </div>
  );
}
