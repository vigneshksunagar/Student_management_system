import React from "react";
import AuditLog from "./AuditLog";
import ChangeRequestTable from "./ChangeRequestTable";
import DashboardStats from "./DashboardStats";

export default function CabBoardPage({
  user,
  dashboard,
  changes,
  reviews,
  statusFilter,
  onStatusFilterChange,
  filterChangeId,
  onFilterChangeId,
  onDecision,
  onDelete,
  onNavigateEmployee,
  onLogout
}) {
  if (user.role !== "cab") {
    return (
      <div className="mx-auto max-w-lg rounded-2xl border border-rose-200 bg-white p-8 text-center shadow-sm">
        <span className="inline-flex rounded-full bg-rose-100 px-3 py-1 text-xs font-bold uppercase tracking-wider text-rose-700">
          403 Forbidden
        </span>
        <h2 className="mt-4 text-xl font-bold text-slate-900">
          CAB Board Members Only
        </h2>
        <p className="mt-2 text-sm text-slate-600">
          Signed in as <span className="font-semibold">{user.name}</span> (Employee). Release approval and governance controls are restricted to Change Advisory Board members.
        </p>
        <div className="mt-6 flex justify-center gap-3">
          <button
            type="button"
            onClick={onNavigateEmployee}
            className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700"
          >
            Go to Employee Portal
          </button>
          <button
            type="button"
            onClick={onLogout}
            className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-semibold text-slate-700 hover:bg-slate-50"
          >
            Switch Account
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <DashboardStats stats={dashboard} />

      <ChangeRequestTable
        changes={changes}
        statusFilter={statusFilter}
        onStatusFilterChange={onStatusFilterChange}
        reviewerDisplay={user.name}
        onDecision={onDecision}
        onDelete={onDelete}
      />

      <AuditLog
        records={reviews}
        changes={changes}
        filterChangeId={filterChangeId}
        onFilterChange={onFilterChangeId}
      />
    </div>
  );
}
