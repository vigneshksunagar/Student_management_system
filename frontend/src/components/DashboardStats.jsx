import React from "react";

const CARDS = [
  {
    key: "total_students",
    label: "Total Students",
    accent: "border-l-indigo-600 text-indigo-700"
  },
  {
    key: "present_today",
    label: "Present Today",
    accent: "border-l-emerald-600 text-emerald-700"
  },
  {
    key: "absent_today",
    label: "Absent Today",
    accent: "border-l-rose-600 text-rose-700"
  },
  {
    key: "overall_attendance_percentage",
    label: "Overall Attendance",
    suffix: "%",
    accent: "border-l-amber-500 text-amber-700"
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
