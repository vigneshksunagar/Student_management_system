import React from "react";

const DECISION_BADGES = {
  Approved: "bg-emerald-100 text-emerald-700",
  "Changes Requested": "bg-orange-100 text-orange-700",
  Rejected: "bg-rose-100 text-rose-700",
  Released: "bg-sky-100 text-sky-700"
};

export default function AuditLog({ records, changes, filterChangeId, onFilterChange }) {
  return (
    <section className="rounded-xl border border-slate-200 bg-white shadow-sm">
      <div className="flex flex-col gap-3 border-b border-slate-200 p-6 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-lg font-semibold text-slate-900">
            CAB Governance &amp; Release Audit Log
          </h2>
          <p className="text-sm text-slate-500">
            Immutable approval and release history persisted in MongoDB.
          </p>
        </div>

        <select
          value={filterChangeId}
          onChange={(e) => onFilterChange(e.target.value)}
          aria-label="Filter Audit Log by Change Request"
          className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm focus:border-indigo-500 focus:outline-none"
        >
          <option value="">All Change Requests</option>
          {changes.map((cr) => (
            <option key={cr.id} value={cr.id}>
              {cr.cr_number} - {cr.title}
            </option>
          ))}
        </select>
      </div>

      <div className="overflow-x-auto">
        <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
          <thead className="bg-slate-50 text-xs font-semibold uppercase tracking-wider text-slate-500">
            <tr>
              <th className="px-4 py-3">Timestamp</th>
              <th className="px-4 py-3">CR #</th>
              <th className="px-4 py-3">Service</th>
              <th className="px-4 py-3">Reviewer</th>
              <th className="px-4 py-3">Decision</th>
              <th className="px-4 py-3">Notes</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 bg-white">
            {records.length === 0 ? (
              <tr>
                <td colSpan="6" className="px-4 py-6 text-center text-slate-500">
                  No CAB review records found.
                </td>
              </tr>
            ) : (
              records.map((rec) => {
                const badgeClass = DECISION_BADGES[rec.decision] || "bg-slate-100 text-slate-700";

                return (
                  <tr key={rec.id} className="hover:bg-slate-50/70">
                    <td className="px-4 py-3 font-mono text-xs text-slate-600">
                      {rec.reviewed_at}
                    </td>
                    <td className="px-4 py-3 font-mono text-xs font-semibold text-indigo-700">
                      {rec.cr_number}
                    </td>
                    <td className="px-4 py-3 text-slate-800">{rec.service_name}</td>
                    <td className="px-4 py-3 font-medium text-slate-900">{rec.reviewer}</td>
                    <td className="px-4 py-3">
                      <span className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${badgeClass}`}>
                        {rec.decision}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-slate-600">{rec.comments || "-"}</td>
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
      </div>
    </section>
  );
}
