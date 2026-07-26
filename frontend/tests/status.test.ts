import { describe, expect, it } from "vitest";

import {
  loadSystemStatus,
  mapDiagnosticResponse,
  type DiagnosticResponse,
} from "../lib/status";

describe("system status mapping", () => {
  it("maps API component states to user-facing statuses", () => {
    const response: DiagnosticResponse = {
      status: "ready",
      api: { status: "healthy" },
      database: { status: "healthy" },
      worker: { status: "healthy" },
      dify: {
        status: "waiting_configuration",
        task_status: "waiting_network",
      },
    };

    expect(mapDiagnosticResponse(response)).toEqual([
      { id: "api", label: "API", status: "正常", tone: "healthy" },
      { id: "database", label: "数据库", status: "正常", tone: "healthy" },
      { id: "worker", label: "Worker", status: "正常", tone: "healthy" },
      {
        id: "dify",
        label: "Dify",
        status: "等待配置",
        tone: "waiting",
      },
    ]);
  });

  it("maps Dify network failures to waiting network", () => {
    const response: DiagnosticResponse = {
      status: "ready",
      api: { status: "healthy" },
      database: { status: "healthy" },
      worker: { status: "healthy" },
      dify: { status: "waiting_network", task_status: "waiting_network" },
    };

    expect(mapDiagnosticResponse(response)[3]).toEqual({
      id: "dify",
      label: "Dify",
      status: "等待网络",
      tone: "waiting",
    });
  });
});

describe("API failure state", () => {
  it("marks only the API unavailable and leaves dependent states unknown", async () => {
    const failedFetch = async () => {
      throw new Error("connection refused");
    };

    await expect(loadSystemStatus(failedFetch)).resolves.toEqual([
      { id: "api", label: "API", status: "不可用", tone: "error" },
      { id: "database", label: "数据库", status: "未知", tone: "unknown" },
      { id: "worker", label: "Worker", status: "未知", tone: "unknown" },
      { id: "dify", label: "Dify", status: "未知", tone: "unknown" },
    ]);
  });
});
