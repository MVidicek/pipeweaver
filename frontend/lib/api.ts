import type {
  Pipeline,
  PipelineCreate,
  PipelineRun,
  ConnectorConfig,
  NodeTypesResponse,
} from "./types";

const API_BASE = "/api";

async function request<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const url = `${API_BASE}${path}`;
  const res = await fetch(url, {
    headers: {
      "Content-Type": "application/json",
      ...options.headers,
    },
    ...options,
  });

  if (!res.ok) {
    const body = await res.text();
    throw new Error(`API error ${res.status}: ${body}`);
  }

  if (res.status === 204) {
    return undefined as T;
  }

  return res.json();
}

// --- Pipelines ---

export async function listPipelines(): Promise<Pipeline[]> {
  return request<Pipeline[]>("/pipelines");
}

export async function getPipeline(id: string): Promise<Pipeline> {
  return request<Pipeline>(`/pipelines/${id}`);
}

export async function createPipeline(
  data: PipelineCreate
): Promise<Pipeline> {
  return request<Pipeline>("/pipelines", {
    method: "POST",
    body: JSON.stringify(data),
  });
}

export async function updatePipeline(
  id: string,
  data: Partial<Pipeline>
): Promise<Pipeline> {
  return request<Pipeline>(`/pipelines/${id}`, {
    method: "PUT",
    body: JSON.stringify(data),
  });
}

export async function deletePipeline(id: string): Promise<void> {
  return request<void>(`/pipelines/${id}`, { method: "DELETE" });
}

// --- Runs ---

export async function triggerRun(pipelineId: string): Promise<{ message: string }> {
  return request<{ message: string }>(`/runs?pipeline_id=${pipelineId}`, {
    method: "POST",
  });
}

export async function listRuns(
  pipelineId?: string,
  status?: string
): Promise<PipelineRun[]> {
  const params = new URLSearchParams();
  if (pipelineId) params.set("pipeline_id", pipelineId);
  if (status) params.set("status", status);
  const qs = params.toString();
  return request<PipelineRun[]>(`/runs${qs ? `?${qs}` : ""}`);
}

export async function getRun(id: string): Promise<PipelineRun> {
  return request<PipelineRun>(`/runs/${id}`);
}

export async function cancelRun(id: string): Promise<void> {
  return request<void>(`/runs/${id}/cancel`, { method: "POST" });
}

export function subscribeToRunEvents(
  runId: string,
  onEvent: (event: MessageEvent) => void,
  onError?: (error: Event) => void
): EventSource {
  const es = new EventSource(`${API_BASE}/runs/${runId}/events`);
  es.onmessage = onEvent;
  if (onError) es.onerror = onError;
  return es;
}

// --- Connectors ---

export async function listConnectors(): Promise<ConnectorConfig[]> {
  return request<ConnectorConfig[]>("/connectors");
}

export async function createConnector(data: {
  name: string;
  type: string;
  config: Record<string, unknown>;
}): Promise<ConnectorConfig> {
  return request<ConnectorConfig>("/connectors", {
    method: "POST",
    body: JSON.stringify(data),
  });
}

export async function deleteConnector(id: string): Promise<void> {
  return request<void>(`/connectors/${id}`, { method: "DELETE" });
}

// --- Node Types ---

export async function getNodeTypes(): Promise<NodeTypesResponse> {
  return request<NodeTypesResponse>("/nodes/types");
}
