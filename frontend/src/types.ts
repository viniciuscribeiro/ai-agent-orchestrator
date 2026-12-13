export type Agent = { id: string; name: string; role: string; prompt: string };
export type Node = {
  id: string;
  agent_id: string;
  depends_on: string[];
  approval: boolean;
  tool: string;
  timeout_seconds: number;
  retries: number;
};
export type Workflow = { id: string; name: string; nodes: Node[] };
export type Run = {
  id: string;
  task: string;
  status: string;
  mode: string;
  tokens: number;
  budget: number;
  created: string;
};
export type Event = {
  id: number;
  node_id: string | null;
  kind: string;
  created: string;
  payload: Record<string, unknown>;
};
export type Memory = {
  id: number;
  agent_id: string;
  content: string;
  created: string;
};
