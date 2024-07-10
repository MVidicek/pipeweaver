"use client";

import { useCallback, useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import {
  addEdge,
  applyNodeChanges,
  applyEdgeChanges,
  type Node,
  type Edge,
  type OnNodesChange,
  type OnEdgesChange,
  type OnConnect,
} from "reactflow";
import PipelineCanvas from "@/components/dag/PipelineCanvas";
import NodePalette from "@/components/dag/NodePalette";
import NodeConfigPanel from "@/components/dag/NodeConfigPanel";
import Button from "@/components/ui/Button";
import {
  getPipeline,
  updatePipeline,
  triggerRun,
  getNodeTypes,
} from "@/lib/api";
import type { Pipeline, PipelineNode, NodeTypesResponse } from "@/lib/types";
import { Save, Play, ArrowLeft } from "lucide-react";
import Link from "next/link";

export default function EditorPage() {
  const params = useParams();
  const router = useRouter();
  const pipelineId = params.id as string;

  const [pipeline, setPipeline] = useState<Pipeline | null>(null);
  const [nodeTypes, setNodeTypes] = useState<NodeTypesResponse | null>(null);
  const [nodes, setNodes] = useState<Node[]>([]);
  const [edges, setEdges] = useState<Edge[]>([]);
  const [selectedNode, setSelectedNode] = useState<PipelineNode | null>(null);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([getPipeline(pipelineId), getNodeTypes()])
      .then(([p, nt]) => {
        setPipeline(p);
        setNodeTypes(nt);

        // Convert pipeline nodes to ReactFlow nodes
        const rfNodes: Node[] = (p.nodes || []).map((n: PipelineNode) => ({
          id: n.id,
          type: n.type,
          position: n.position || { x: 0, y: 0 },
          data: {
            label: n.label,
            subtype: n.subtype,
            config: n.config,
          },
        }));
        setNodes(rfNodes);

        const rfEdges: Edge[] = (p.edges || []).map((e: any) => ({
          id: e.id,
          source: e.source,
          target: e.target,
          animated: true,
          style: { strokeWidth: 2, stroke: "#94a3b8" },
        }));
        setEdges(rfEdges);
      })
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load pipeline"));
  }, [pipelineId]);

  const onNodesChange: OnNodesChange = useCallback(
    (changes) => setNodes((nds) => applyNodeChanges(changes, nds)),
    []
  );

  const onEdgesChange: OnEdgesChange = useCallback(
    (changes) => setEdges((eds) => applyEdgeChanges(changes, eds)),
    []
  );

  const onConnect: OnConnect = useCallback(
    (connection) =>
      setEdges((eds) =>
        addEdge(
          {
            ...connection,
            animated: true,
            style: { strokeWidth: 2, stroke: "#94a3b8" },
          },
          eds
        )
      ),
    []
  );

  const handleSave = async () => {
    if (!pipeline) return;
    setSaving(true);
    try {
      const pipelineNodes: PipelineNode[] = nodes.map((n) => ({
        id: n.id,
        type: n.type as PipelineNode["type"],
        subtype: n.data.subtype,
        label: n.data.label,
        config: n.data.config || {},
        position: n.position,
      }));

      const pipelineEdges = edges.map((e) => ({
        id: e.id,
        source: e.source,
        target: e.target,
      }));

      await updatePipeline(pipelineId, {
        nodes: pipelineNodes as any,
        edges: pipelineEdges as any,
      });
    } catch (e) {
      setError(e instanceof Error ? e.message : "Save failed");
    } finally {
      setSaving(false);
    }
  };

  const handleRun = async () => {
    try {
      await handleSave();
      await triggerRun(pipelineId);
      router.push(`/pipelines/${pipelineId}/runs`);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Run failed");
    }
  };

  const handleNodeConfigUpdate = (
    nodeId: string,
    config: Record<string, unknown>
  ) => {
    setNodes((nds) =>
      nds.map((n) =>
        n.id === nodeId
          ? { ...n, data: { ...n.data, config } }
          : n
      )
    );
    setSelectedNode(null);
  };

  if (!pipeline) {
    return (
      <div className="p-8">
        <p className="text-gray-500">Loading editor...</p>
      </div>
    );
  }

  return (
    <div className="flex flex-col h-screen">
      {/* Top bar */}
      <div className="flex items-center justify-between px-4 py-3 bg-white border-b border-gray-200">
        <div className="flex items-center gap-3">
          <Link href="/pipelines">
            <Button variant="ghost" size="sm">
              <ArrowLeft className="w-4 h-4" />
            </Button>
          </Link>
          <h1 className="text-lg font-semibold text-gray-900">
            {pipeline.name}
          </h1>
          <span className="text-xs text-gray-400">v{pipeline.version}</span>
        </div>
        <div className="flex items-center gap-2">
          <Button
            variant="secondary"
            size="sm"
            onClick={handleSave}
            disabled={saving}
          >
            <Save className="w-4 h-4 mr-1" />
            {saving ? "Saving..." : "Save"}
          </Button>
          <Button size="sm" onClick={handleRun}>
            <Play className="w-4 h-4 mr-1" />
            Run
          </Button>
        </div>
      </div>

      {error && (
        <div className="bg-red-50 border-b border-red-200 text-red-700 px-4 py-2 text-sm">
          {error}
        </div>
      )}

      {/* Editor body */}
      <div className="flex flex-1 overflow-hidden">
        <NodePalette nodeTypes={nodeTypes} />
        <PipelineCanvas
          nodes={nodes}
          edges={edges}
          onNodesChange={onNodesChange}
          onEdgesChange={onEdgesChange}
          onConnect={onConnect}
          onNodeSelect={setSelectedNode}
          onNodesUpdate={setNodes}
          onEdgesUpdate={setEdges}
        />
        {selectedNode && (
          <NodeConfigPanel
            node={selectedNode}
            onUpdate={handleNodeConfigUpdate}
            onClose={() => setSelectedNode(null)}
          />
        )}
      </div>
    </div>
  );
}
