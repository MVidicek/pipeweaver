export interface PipelineNode {
  id: string;
  type: "source" | "transform" | "sink";
  subtype: string;
  label: string;
  config: Record<string, unknown>;
  position: { x: number; y: number };
}

export interface PipelineEdge {
  id: string;
  source: string;
  target: string;
  sourceHandle?: string | null;
  targetHandle?: string | null;
}

export interface Pipeline {
  id: string;
  name: string;
  description: string;
  nodes: PipelineNode[];
  edges: PipelineEdge[];
  schedule: string | null;
  is_active: boolean;
  version: number;
  created_at: string;
  updated_at: string;
}

export interface PipelineCreate {
  name: string;
  description?: string;
  nodes?: PipelineNode[];
  edges?: PipelineEdge[];
  schedule?: string | null;
}

export interface NodeRun {
  id: string;
  run_id: string;
  node_id: string;
  status: RunStatus;
  started_at: string | null;
  completed_at: string | null;
  records_processed: number;
  error: string | null;
  logs: string | null;
}

export interface PipelineRun {
  id: string;
  pipeline_id: string;
  status: RunStatus;
  started_at: string | null;
  completed_at: string | null;
  error: string | null;
  node_runs: NodeRun[];
}

export type RunStatus =
  | "pending"
  | "running"
  | "completed"
  | "failed"
  | "cancelled";

export interface ConnectorConfig {
  id: string;
  name: string;
  type: string;
  config: Record<string, unknown>;
  created_at: string;
}

export interface NodeType {
  type: "source" | "transform" | "sink";
  subtype: string;
  label: string;
  config_schema: Record<string, unknown>;
}

export interface NodeTypesResponse {
  sources: NodeType[];
  transforms: NodeType[];
  sinks: NodeType[];
}

export interface RunEvent {
  event: string;
  node_id?: string;
  status?: string;
  message: string;
  records_processed: number;
  timestamp: string;
}
