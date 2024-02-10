"use client";

import { useCallback, useRef, useState } from "react";
import ReactFlow, {
  addEdge,
  applyNodeChanges,
  applyEdgeChanges,
  Background,
  Controls,
  MiniMap,
  type Node,
  type Edge,
  type OnNodesChange,
  type OnEdgesChange,
  type OnConnect,
  type ReactFlowInstance,
} from "reactflow";
import "reactflow/dist/style.css";

import SourceNode from "@/components/dag/nodes/SourceNode";
import TransformNode from "@/components/dag/nodes/TransformNode";
import SinkNode from "@/components/dag/nodes/SinkNode";
import type { PipelineNode, NodeType } from "@/lib/types";

const nodeTypes = {
  source: SourceNode,
  transform: TransformNode,
  sink: SinkNode,
};

interface PipelineCanvasProps {
  nodes: Node[];
  edges: Edge[];
  onNodesChange: OnNodesChange;
  onEdgesChange: OnEdgesChange;
  onConnect: OnConnect;
  onNodeSelect: (node: PipelineNode | null) => void;
  onNodesUpdate: (nodes: Node[]) => void;
  onEdgesUpdate: (edges: Edge[]) => void;
}

export default function PipelineCanvas({
  nodes,
  edges,
  onNodesChange,
  onEdgesChange,
  onConnect,
  onNodeSelect,
  onNodesUpdate,
  onEdgesUpdate,
}: PipelineCanvasProps) {
  const reactFlowWrapper = useRef<HTMLDivElement>(null);
  const [rfInstance, setRfInstance] = useState<ReactFlowInstance | null>(null);

  const onDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.dataTransfer.dropEffect = "move";
  }, []);

  const onDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();

      const rawData = e.dataTransfer.getData("application/pipeweaver-node");
      if (!rawData || !rfInstance || !reactFlowWrapper.current) return;

      const nodeType: NodeType = JSON.parse(rawData);
      const bounds = reactFlowWrapper.current.getBoundingClientRect();
      const position = rfInstance.screenToFlowPosition({
        x: e.clientX - bounds.left,
        y: e.clientY - bounds.top,
      });

      const newId = `${nodeType.subtype}_${Date.now()}`;
      const newNode: Node = {
        id: newId,
        type: nodeType.type,
        position,
        data: {
          label: nodeType.label,
          subtype: nodeType.subtype,
          config: {},
        },
      };

      onNodesUpdate([...nodes, newNode]);
    },
    [rfInstance, nodes, onNodesUpdate]
  );

  const handleNodeClick = useCallback(
    (_: React.MouseEvent, node: Node) => {
      onNodeSelect({
        id: node.id,
        type: node.type as PipelineNode["type"],
        subtype: node.data.subtype,
        label: node.data.label,
        config: node.data.config || {},
        position: node.position,
      });
    },
    [onNodeSelect]
  );

  const handlePaneClick = useCallback(() => {
    onNodeSelect(null);
  }, [onNodeSelect]);

  return (
    <div ref={reactFlowWrapper} className="flex-1 h-full">
      <ReactFlow
        nodes={nodes}
        edges={edges}
        onNodesChange={onNodesChange}
        onEdgesChange={onEdgesChange}
        onConnect={onConnect}
        onInit={setRfInstance}
        onDrop={onDrop}
        onDragOver={onDragOver}
        onNodeClick={handleNodeClick}
        onPaneClick={handlePaneClick}
        nodeTypes={nodeTypes}
        fitView
        snapToGrid
        snapGrid={[15, 15]}
        defaultEdgeOptions={{
          animated: true,
          style: { strokeWidth: 2, stroke: "#94a3b8" },
        }}
      >
        <Background gap={15} size={1} color="#e2e8f0" />
        <Controls />
        <MiniMap
          nodeStrokeWidth={3}
          className="!bg-gray-100 !border-gray-200"
        />
      </ReactFlow>
    </div>
  );
}
