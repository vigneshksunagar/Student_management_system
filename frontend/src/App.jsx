import React, { useCallback, useEffect, useState } from "react";
import { api } from "./api";
import AuditLog from "./components/AuditLog";
import ChangeRequestForm from "./components/ChangeRequestForm";
import ChangeRequestTable from "./components/ChangeRequestTable";
import DashboardStats from "./components/DashboardStats";

export default function App() {
  const [changes, setChanges] = useState([]);
  const [dashboard, setDashboard] = useState({
    total_changes: 0,
    pending_cab: 0,
    approved_changes: 0,
    high_risk_changes: 0,
    approval_rate: 0
  });
  const [reviews, setReviews] = useState([]);
  const [statusFilter, setStatusFilter] = useState("");
  const [filterChangeId, setFilterChangeId] = useState("");
  const [reviewerName, setReviewerName] = useState("CAB Chair");
  const [editingChange, setEditingChange] = useState(null);
  const [saving, setSaving] = useState(false);
  const [banner, setBanner] = useState(null);

  const loadData = useCallback(async () => {
    try {
      const [changesRes, dashRes, reviewsRes] = await Promise.all([
        api.getChanges({ status: statusFilter || undefined }),
        api.getDashboard(),
        api.getReviews({ change_id: filterChangeId || undefined })
      ]);
      setChanges(changesRes.changes || []);
      setDashboard(dashRes);
      setReviews(reviewsRes.records || []);
    } catch (err) {
      setBanner({ type: "error", text: err.message });
    }
  }, [statusFilter, filterChangeId]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleSaveChange = async (form) => {
    setSaving(true);
    setBanner(null);
    try {
      if (editingChange) {
        await api.updateChange(editingChange.id, form);
        setBanner({ type: "success", text: `Updated ${form.cr_number} successfully.` });
        setEditingChange(null);
      } else {
        await api.createChange(form);
        setBanner({ type: "success", text: `Submitted ${form.cr_number} for CAB review.` });
      }
      await loadData();
      return true;
    } catch (err) {
      setBanner({ type: "error", text: err.message });
      return false;
    } finally {
      setSaving(false);
    }
  };

  const handleDeleteChange = async (id, crNumber) => {
    setBanner(null);
    try {
      await api.deleteChange(id);
      if (editingChange?.id === id) {
        setEditingChange(null);
      }
      setBanner({ type: "success", text: `Deleted ${crNumber}.` });
      await loadData();
    } catch (err) {
      setBanner({ type: "error", text: err.message });
    }
  };

  const handleDecision = async (changeId, decision) => {
    setBanner(null);
    try {
      const res = await api.reviewChange(changeId, {
        reviewer: reviewerName.trim() || "CAB Chair",
        decision,
        comments: `CAB gate action: ${decision}`
      });
      setBanner({ type: "success", text: res.message });
      await loadData();
    } catch (err) {
      setBanner({ type: "error", text: err.message });
    }
  };

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-7xl flex-col gap-2 px-4 py-6 sm:flex-row sm:items-center sm:justify-between sm:px-6 lg:px-8">
          <div>
            <h1 className="text-2xl font-bold tracking-tight text-slate-900">
              Change Advisory Board &amp; Release Governance System
            </h1>
            <p className="text-sm text-slate-500">
              React + Tailwind CSS &middot; Flask REST API &middot; MongoDB &middot; Jenkins &amp; Docker CI/CD
            </p>
          </div>
          <span className="inline-flex w-fit items-center rounded-full bg-emerald-50 px-3 py-1 text-xs font-semibold text-emerald-700 ring-1 ring-emerald-200">
            High-Risk CRs: {dashboard.high_risk_changes ?? 0} &middot; Automated CI/CD Active
          </span>
        </div>
      </header>

      <main className="mx-auto max-w-7xl space-y-6 px-4 py-8 sm:px-6 lg:px-8">
        {banner && (
          <div
            className={`flex items-center justify-between rounded-lg border px-4 py-3 text-sm font-medium ${
              banner.type === "error"
                ? "border-rose-200 bg-rose-50 text-rose-800"
                : "border-emerald-200 bg-emerald-50 text-emerald-800"
            }`}
          >
            <span>{banner.text}</span>
            <button
              type="button"
              onClick={() => setBanner(null)}
              className="ml-4 text-xs underline opacity-75 hover:opacity-100"
            >
              Dismiss
            </button>
          </div>
        )}

        <DashboardStats stats={dashboard} />

        <ChangeRequestForm
          editingChange={editingChange}
          onSave={handleSaveChange}
          onCancelEdit={() => setEditingChange(null)}
          saving={saving}
        />

        <ChangeRequestTable
          changes={changes}
          statusFilter={statusFilter}
          onStatusFilterChange={setStatusFilter}
          reviewerName={reviewerName}
          onReviewerNameChange={setReviewerName}
          onDecision={handleDecision}
          onEdit={setEditingChange}
          onDelete={handleDeleteChange}
        />

        <AuditLog
          records={reviews}
          changes={changes}
          filterChangeId={filterChangeId}
          onFilterChange={setFilterChangeId}
        />
      </main>
    </div>
  );
}
