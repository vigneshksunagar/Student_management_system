import React from "react";

const CARDS = [
  {
    key: "total_changes",
    label: "Total Change Requests",
    accent: "border-l-indigo-600 text-indigo-700"
  },
  {
    key: "pending_cab",
    label: "Pending CAB Review",
    accent: "border-l-amber-500 text-amber-700"
  },
  {
    key: "approved_changes",
    label: "Approved / Ready",
    accent: "border-l-emerald-600 text-emerald-700"
  },
  {
    key: "approval_rate",
    label: "CAB Approval Rate",
    suffix: "%",
    accent: "border-l-sky-600 text-sky-700"
  }
];

export default function DashboardStats({ stats }) {
  return (
    <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
      {CARDS.map((card) => (
        <div
          key={card.key}
          className={`rounded-xl border border-slate-200 border-l-4 ${card.accent} bg-white p-5 shadow-sm`}
        >
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
            {card.label}
          </p>
          <p className="mt-2 text-3xl font-bold text-slate-900">
            {stats[card.key] ?? 0}
            {card.suffix || ""}
          </p>
        </div>
      ))}
    </section>
  );
}
