import React from "react";
import ChangeRequestForm from "./ChangeRequestForm";

const STATUS_BADGES = {
  "Pending CAB": "bg-amber-100 text-amber-800",
  Approved: "bg-emerald-100 text-emerald-800",
  "Changes Requested": "bg-orange-100 text-orange-800",
  Rejected: "bg-rose-100 text-rose-800",
  Released: "bg-sky-100 text-sky-800"
};

export default function EmployeePortal({
  user,
  changes,
  editingChange,
  onSave,
  onCancelEdit,
  onEdit,
  onDelete,
  saving
}) {
  const myChanges = changes.filter((cr) => cr.submitted_by === user.username);
  const pendingCount = myChanges.filter((cr) => cr.status === "Pending CAB").length;
  const approvedCount = myChanges.filter(
    (cr) => cr.status === "Approved" || cr.status === "Released"
  ).length;

  return (
    <div className="space-y-6">
      <section className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <div className="rounded-xl border border-slate-200 border-l-4 border-l-indigo-600 bg-white p-5 shadow-sm">
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
            My Submitted Requests
          </p>
          <p className="mt-2 text-3xl font-bold text-slate-900">{myChanges.length}</p>
        </div>
        <div className="rounded-xl border border-slate-200 border-l-4 border-l-amber-500 bg-white p-5 shadow-sm">
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
            Awaiting CAB Decision
          </p>
          <p className="mt-2 text-3xl font-bold text-slate-900">{pendingCount}</p>
        </div>
        <div className="rounded-xl border border-slate-200 border-l-4 border-l-emerald-600 bg-white p-5 shadow-sm">
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
            Approved / Released
          </p>
          <p className="mt-2 text-3xl font-bold text-slate-900">{approvedCount}</p>
        </div>
      </section>

      <ChangeRequestForm
        editingChange={editingChange}
        onSave={onSave}
        onCancelEdit={onCancelEdit}
        saving={saving}
      />

      <section className="rounded-xl border border-slate-200 bg-white shadow-sm">
        <div className="border-b border-slate-200 p-6">
          <h2 className="text-lg font-semibold text-slate-900">
            Employee Change Requests Tracker
          </h2>
          <p className="text-sm text-slate-500">
            You can edit or withdraw requests you submitted. Only CAB Board Members can approve or release changes.
          </p>
        </div>

        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
            <thead className="bg-slate-50 text-xs font-semibold uppercase tracking-wider text-slate-500">
              <tr>
                <th className="px-4 py-3">CR #</th>
                <th className="px-4 py-3">Change &amp; Service</th>
                <th className="px-4 py-3">Submitted By</th>
                <th className="px-4 py-3">Environment</th>
                <th className="px-4 py-3">Risk</th>
                <th className="px-4 py-3">Release Window</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3 text-right">My Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 bg-white">
              {changes.length === 0 ? (
                <tr>
                  <td colSpan="8" className="px-4 py-8 text-center text-slate-500">
                    No change requests found. Submit one above to begin.
                  </td>
                </tr>
              ) : (
                changes.map((cr) => {
                  const badgeClass = STATUS_BADGES[cr.status] || "bg-slate-100 text-slate-700";
                  const canManage = user.role === "cab" || cr.submitted_by === user.username;

                  return (
                    <tr key={cr.id} className="hover:bg-slate-50/70">
                      <td className="px-4 py-3 font-mono text-xs font-semibold text-indigo-700">
                        {cr.cr_number}
                      </td>
                      <td className="px-4 py-3">
                        <p className="font-medium text-slate-900">{cr.title}</p>
                        <p className="text-xs text-slate-500">{cr.service_name}</p>
                      </td>
                      <td className="px-4 py-3 text-slate-700">{cr.owner}</td>
                      <td className="px-4 py-3">
                        <span className="rounded-full bg-indigo-50 px-2.5 py-0.5 text-xs font-semibold text-indigo-700">
                          {cr.environment}
                        </span>
                      </td>
                      <td className="px-4 py-3 text-xs font-semibold text-slate-700">
                        {cr.risk_level} ({cr.risk_score})
                      </td>
                      <td className="px-4 py-3 font-mono text-xs text-slate-600">
                        {cr.release_window}
                      </td>
                      <td className="px-4 py-3">
                        <span className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${badgeClass}`}>
                          {cr.status}
                        </span>
                      </td>
                      <td className="px-4 py-3 text-right">
                        {canManage ? (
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
                              Withdraw
                            </button>
                          </div>
                        ) : (
                          <span className="text-xs text-slate-400">Read-only</span>
                        )}
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
