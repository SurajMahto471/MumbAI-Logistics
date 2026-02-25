"use client";

import React, { useEffect, useState } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeaderCell,
  TableRow,
} from "@/components/ui/table";

type DecisionStatus = "AUTO_BOOKED" | "PENDING_APPROVAL";

type DecisionLog = {
  decision_id: string;
  created_at: string;
  origin: string;
  destination: string;
  delay_probability: number;
  chosen_strategy: string;
  status: DecisionStatus;
  estimated_cost_inr: number;
  tracking_id?: string | null;
  reasoning: string;
  carbon_saved_kg: number;
  rationale: string;
  options_summary: {
    strategy: string;
    total_distance_km: number;
    estimated_travel_time_hours: number;
    total_toll_inr: number;
    estimated_cost_inr: number;
    description: string;
  }[];
};

const WS_URL =
  (typeof window !== "undefined" && window.location.protocol === "https:"
    ? "wss://"
    : "ws://") + "localhost:8000/ws/decisions";

export default function DashboardPage() {
  const [decisions, setDecisions] = useState<DecisionLog[]>([]);
  const [pending, setPending] = useState<DecisionLog[]>([]);

  useEffect(() => {
    let retryDelay = 1000;
    let socket: WebSocket | null = null;
    let stopped = false;

    function connect() {
      if (stopped) return;
      socket = new WebSocket(WS_URL);

      socket.onopen = () => {
        retryDelay = 1000;
        // Send a lightweight heartbeat to keep connection active.
        socket?.send("hello");
      };

      socket.onmessage = (event) => {
        try {
          const data: DecisionLog = JSON.parse(event.data);
          setDecisions((prev) => [data, ...prev].slice(0, 100));
          if (data.status === "PENDING_APPROVAL") {
            setPending((prev) => {
              const exists = prev.some((p) => p.decision_id === data.decision_id);
              return exists ? prev : [data, ...prev];
            });
          }
        } catch {
          // Ignore malformed payloads.
        }
      };

      socket.onclose = () => {
        if (stopped) return;
        setTimeout(connect, retryDelay);
        retryDelay = Math.min(retryDelay * 2, 15000);
      };

      socket.onerror = () => {
        socket?.close();
      };
    }

    connect();

    return () => {
      stopped = true;
      socket?.close();
    };
  }, []);

  async function handleApproval(decision: DecisionLog, approve: boolean) {
    try {
      await fetch(
        `http://localhost:8000/decisions/${decision.decision_id}/${
          approve ? "approve" : "deny"
        }`,
        { method: "POST" }
      );
    } catch {
      // For now, ignore failures.
    } finally {
      setPending((prev) =>
        prev.filter((p) => p.decision_id !== decision.decision_id)
      );
    }
  }

  return (
    <main className="mx-auto flex min-h-screen max-w-6xl flex-col gap-4 p-4">
      <header className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-semibold tracking-tight">
            MumbAI-Logistics Control Tower
          </h1>
          <p className="text-xs text-slate-400">
            Live view of port status, agent reasoning, and routing actions.
          </p>
        </div>
      </header>

      <section className="grid grid-cols-1 gap-4 md:grid-cols-3">
        <Card className="md:col-span-2">
          <CardHeader>
            <CardTitle>Route Map (JNPT → Warehouse)</CardTitle>
            <Badge variant="success">Atal Setu highlighted</Badge>
          </CardHeader>
          <CardContent>
            <div className="flex h-64 items-center justify-center rounded-lg border border-dashed border-slate-700 bg-slate-950/40 text-xs text-slate-500">
              Map placeholder: render Leaflet map here showing primary Sion-Panvel
              and Atal Setu (MTHL) as high-speed alternative.
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Pending Actions</CardTitle>
          </CardHeader>
          <CardContent>
            {pending.length === 0 ? (
              <p className="text-xs text-slate-500">
                No shipments awaiting approval.
              </p>
            ) : (
              <ul className="space-y-2">
                {pending.map((d) => (
                  <li
                    key={d.decision_id}
                    className="rounded-lg border border-slate-800 bg-slate-900/60 p-2 text-xs"
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-medium">{d.origin} → {d.destination}</span>
                      <Badge variant="warning">₹{d.estimated_cost_inr.toFixed(0)}</Badge>
                    </div>
                    <p className="mt-1 text-slate-400">{d.rationale}</p>
                    <div className="mt-2 flex gap-2">
                      <button
                        onClick={() => handleApproval(d, true)}
                        className="rounded-md bg-emerald-600 px-2 py-1 text-[11px] font-medium text-white hover:bg-emerald-500"
                      >
                        Approve
                      </button>
                      <button
                        onClick={() => handleApproval(d, false)}
                        className="rounded-md bg-red-600 px-2 py-1 text-[11px] font-medium text-white hover:bg-red-500"
                      >
                        Deny
                      </button>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </CardContent>
        </Card>
      </section>

      <section className="grid grid-cols-1 gap-4 md:grid-cols-3">
        <Card className="md:col-span-2">
          <CardHeader>
            <CardTitle>Decision Feed</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex max-h-80 flex-col gap-2 overflow-y-auto pr-1">
              {decisions.map((d) => (
                <div
                  key={d.decision_id}
                  className="rounded-lg border border-slate-800 bg-slate-900/60 p-3 text-xs"
                >
                  <div className="flex items-center justify-between gap-2">
                    <div className="flex flex-col">
                      <span className="font-medium">
                        {d.origin} → {d.destination}
                      </span>
                      <span className="text-[11px] text-slate-400">
                        Strategy: {d.chosen_strategy} · CO₂ saved:{" "}
                        {d.carbon_saved_kg.toFixed(1)} kg
                      </span>
                    </div>
                    <div className="flex flex-col items-end gap-1">
                      <Badge
                        variant={
                          d.status === "AUTO_BOOKED" ? "success" : "warning"
                        }
                      >
                        {d.status === "AUTO_BOOKED"
                          ? "Auto-booked"
                          : "Pending approval"}
                      </Badge>
                      <Badge variant="default">
                        Delay: {(d.delay_probability * 100).toFixed(0)}%
                      </Badge>
                    </div>
                  </div>
                  <p className="mt-1 text-slate-300">{d.reasoning}</p>
                  <p className="mt-1 text-[11px] text-slate-400">
                    Rationale: {d.rationale}
                  </p>
                </div>
              ))}
              {decisions.length === 0 && (
                <p className="text-xs text-slate-500">
                  Waiting for first decision from MumbAI-Logistics agents…
                </p>
              )}
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Current Port Snapshot</CardTitle>
          </CardHeader>
          <CardContent>
            <Table>
              <TableHead>
                <TableRow>
                  <TableHeaderCell>Signal</TableHeaderCell>
                  <TableHeaderCell>Value</TableHeaderCell>
                </TableRow>
              </TableHead>
              <TableBody>
                <TableRow>
                  <TableCell>Port Status</TableCell>
                  <TableCell className="text-slate-400">
                    Streaming via mock JNPT API and Chaos Monkey events.
                  </TableCell>
                </TableRow>
                <TableRow>
                  <TableCell>Routing Choice</TableCell>
                  <TableCell className="text-slate-400">
                    Evaluated across Sion-Panvel, Atal Setu (MTHL), and secondary
                    arterials in real time.
                  </TableCell>
                </TableRow>
                <TableRow>
                  <TableCell>RTO Status</TableCell>
                  <TableCell className="text-slate-400">
                    Embedded in agent reasoning and reflected per decision card.
                  </TableCell>
                </TableRow>
              </TableBody>
            </Table>
          </CardContent>
        </Card>
      </section>
    </main>
  );
}

