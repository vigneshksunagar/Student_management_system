import React from "react";

const STATUS_BADGES = {
  "Pending CAB": "bg-amber-100 text-amber-800",
  Approved: "bg-emerald-100 text-emerald-800",
  "Changes Requested": "bg-orange-100 text-orange-800",
  Rejected: "bg-rose-100 text-rose-800",
  Released: "bg-sky-100 text-sky-800"
};

function getRiskBarColor(score) {
  if (score >= 80) return "bg-rose-500";
  if (score >= 50) return "bg-amber-500";
  return "bg-emerald-500";
}

export default function ChangeRequestTable({
  changes,
  statusFilter,
  onStatusFilterChange,
  reviewerName,
  onReviewerNameChange,
  onDecision,
  onEdit,
  onDelete
}) {
  return (
    <section className="rounded-xl border border-slate-200 bg-white shadow-sm">
      <div className="flex flex-col gap-3 border-b border-slate-200 p-6 lg:flex-row lg:items-center lg:justify-between">
        <div>
          <h2 className="text-lg font-semibold text-slate-900">
            Change Advisory Board Queue &amp; Release Gate
          </h2>
          <p className="text-sm text-slate-500">
            Review risk scores, enforce CAB approval before production release, and manage release windows.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <input
            type="text"
            value={reviewerName}
            onChange={(e) => onReviewerNameChange(e.target.value)}
            placeholder="CAB Reviewer Name"
            aria-label="CAB Reviewer Name"
            className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm focus:border-indigo-500 focus:outline-none"
          />
          <select
            value={statusFilter}
            onChange={(e) => onStatusFilterChange(e.target.value)}
            aria-label="Filter by Status"
            className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm focus:border-indigo-500 focus:outline-none"
          >
            <option value="">All Statuses</option>
            <option value="Pending CAB">Pending CAB</option>
            <option value="Approved">Approved</option>
            <option value="Changes Requested">Changes Requested</option>
            <option value="Rejected">Rejected</option>
            <option value="Released">Released</option>
          </select>
        </div>
      </div>

      <div className="overflow-x-auto">
        <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
          <thead className="bg-slate-50 text-xs font-semibold uppercase tracking-wider text-slate-500">
            <tr>
              <th className="px-4 py-3">CR #</th>
              <th className="px-4 py-3">Change &amp; Service</th>
              <th className="px-4 py-3">Owner</th>
              <th className="px-4 py-3">Environment</th>
              <th className="px-4 py-3">Risk Score</th>
              <th className="px-4 py-3">Release Window</th>
              <th className="px-4 py-3">Status</th>
              <th className="px-4 py-3">CAB Gate Actions</th>
              <th className="px-4 py-3 text-right">Manage</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 bg-white">
            {changes.length === 0 ? (
              <tr>
                <td colSpan="9" className="px-4 py-8 text-center text-slate-500">
                  No change requests match the current filter.
                </td>
              </tr>
            ) : (
              changes.map((cr) => {
                const badgeClass = STATUS_BADGES[cr.status] || "bg-slate-100 text-slate-700";

                return (
                  <tr key={cr.id} className="hover:bg-slate-50/70">
                    <td className="px-4 py-3 font-mono text-xs font-semibold text-indigo-700">
                      {cr.cr_number}
                    </td>
                    <td className="px-4 py-3">
                      <p className="font-medium text-slate-900">{cr.title}</p>
                      <p className="text-xs text-slate-500">
                        {cr.service_name} &middot; Rollback: {cr.rollback_plan}
                      </p>
                    </td>
                    <td className="px-4 py-3 text-slate-800">{cr.owner}</td>
                    <td className="px-4 py-3">
                      <span className="rounded-full bg-indigo-50 px-2.5 py-0.5 text-xs font-semibold text-indigo-700">
                        {cr.environment}
                      </span>
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-2">
                        <div className="h-2 w-16 overflow-hidden rounded-full bg-slate-200">
                          <div
                            className={`h-full ${getRiskBarColor(cr.risk_score)}`}
                            style={{ width: `${Math.min(cr.risk_score, 100)}%` }}
                          />
                        </div>
                        <span className="text-xs font-semibold text-slate-700">
                          {cr.risk_level} ({cr.risk_score})
                        </span>
                      </div>
                    </td>
                    <td className="px-4 py-3 font-mono text-xs text-slate-600">
                      {cr.release_window}
                    </td>
                    <td className="px-4 py-3">
                      <span className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${badgeClass}`}>
                        {cr.status}
                      </span>
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex flex-wrap items-center gap-1.5">
                        <button
                          type="button"
                          onClick={() => onDecision(cr.id, "Approved")}
                          className="rounded-md border border-emerald-200 bg-emerald-50 px-2 py-1 text-xs font-semibold text-emerald-700 hover:bg-emerald-100"
                        >
                          Approve
                        </button>
                        <button
                          type="button"
                          onClick={() => onDecision(cr.id, "Rejected")}
                          className="rounded-md border border-rose-200 bg-rose-50 px-2 py-1 text-xs font-semibold text-rose-700 hover:bg-rose-100"
                        >
                          Reject
                        </button>
                        <button
                          type="button"
                          onClick={() => onDecision(cr.id, "Released")}
                          className="rounded-md border border-sky-200 bg-sky-50 px-2 py-1 text-xs font-semibold text-sky-700 hover:bg-sky-100"
                        >
                          Release
                        </button>
                      </div>
                    </td>
                    <td className="px-4 py-3 text-right">
                      <div className="inline-flex gap-2">
                        <button
                          type="button"
                          onClick={() => onEdit(cr)}
                          className="rounded-md border border-slate-200 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-100"
                        >
                          Edit
                        </button>
                        <button
                          type="button"
                          onClick={() => onDelete(cr.id, cr.cr_number)}
                          className="rounded-md border border-rose-200 px-2.5 py-1 text-xs font-medium text-rose-600 hover:bg-rose-50"
                        >
                          Delete
                        </button>
                      </div>
                    </td>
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
