export type ComponentState =
  | "healthy"
  | "unavailable"
  | "waiting_configuration"
  | "waiting_network";

export type DiagnosticResponse = {
  status: "ready" | "not_ready";
  api: { status: ComponentState };
  database: { status: ComponentState };
  worker: { status: ComponentState };
  dify: {
    status: ComponentState;
    task_status?: "waiting_network" | null;
  };
};

export type StatusItem = {
  id: "api" | "database" | "worker" | "dify";
  label: string;
  status: string;
  tone: "healthy" | "waiting" | "error" | "unknown";
};

type FetchResponse = {
  ok: boolean;
  json: () => Promise<unknown>;
};

type Fetcher = (
  input: string,
  init?: { cache?: "no-store" },
) => Promise<FetchResponse>;

const labels: Record<
  ComponentState,
  Pick<StatusItem, "status" | "tone">
> = {
  healthy: { status: "正常", tone: "healthy" },
  unavailable: { status: "不可用", tone: "error" },
  waiting_configuration: { status: "等待配置", tone: "waiting" },
  waiting_network: { status: "等待网络", tone: "waiting" },
};

export const unknownStatuses: StatusItem[] = [
  { id: "api", label: "API", status: "未知", tone: "unknown" },
  { id: "database", label: "数据库", status: "未知", tone: "unknown" },
  { id: "worker", label: "Worker", status: "未知", tone: "unknown" },
  { id: "dify", label: "Dify", status: "未知", tone: "unknown" },
];

export function mapDiagnosticResponse(
  response: DiagnosticResponse,
): StatusItem[] {
  return [
    { id: "api", label: "API", ...labels[response.api.status] },
    {
      id: "database",
      label: "数据库",
      ...labels[response.database.status],
    },
    {
      id: "worker",
      label: "Worker",
      ...labels[response.worker.status],
    },
    { id: "dify", label: "Dify", ...labels[response.dify.status] },
  ];
}

export async function loadSystemStatus(
  fetcher: Fetcher,
): Promise<StatusItem[]> {
  try {
    const response = await fetcher("/api/health/ready", {
      cache: "no-store",
    });
    if (!response.ok) {
      throw new Error("API request failed");
    }
    return mapDiagnosticResponse(
      (await response.json()) as DiagnosticResponse,
    );
  } catch {
    return unknownStatuses.map((item) =>
      item.id === "api"
        ? { ...item, status: "不可用", tone: "error" as const }
        : item,
    );
  }
}
