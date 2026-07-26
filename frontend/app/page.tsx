"use client";

import { useEffect, useState } from "react";

import {
  loadSystemStatus,
  unknownStatuses,
  type StatusItem,
} from "../lib/status";

export default function SystemStatusPage() {
  const [statuses, setStatuses] =
    useState<StatusItem[]>(unknownStatuses);

  useEffect(() => {
    let active = true;

    const refresh = async () => {
      const result = await loadSystemStatus(fetch);
      if (active) {
        setStatuses(result);
      }
    };

    void refresh();
    const timer = window.setInterval(refresh, 30_000);

    return () => {
      active = false;
      window.clearInterval(timer);
    };
  }, []);

  return (
    <main>
      <section className="status-panel" aria-labelledby="status-title">
        <header>
          <p className="product-name">小说知识库 Plus</p>
          <h1 id="status-title">系统状态</h1>
        </header>
        <ul className="status-list">
          {statuses.map((item) => (
            <li key={item.id}>
              <span>{item.label}</span>
              <span className={`status status-${item.tone}`}>
                <i aria-hidden="true" />
                {item.status}
              </span>
            </li>
          ))}
        </ul>
      </section>
    </main>
  );
}
