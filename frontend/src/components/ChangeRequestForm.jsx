import React, { useEffect, useState } from "react";

const EMPTY_FORM = {
  cr_number: "",
  title: "",
  service_name: "",
  owner: "",
  environment: "Production",
  risk_level: "Medium",
  release_window: "",
  rollback_plan: ""
};

const COMMON_SERVICES = [
  "Auth Service",
  "API Gateway",
  "Database Cluster",
  "Payment Service",
  "Frontend Web",
  "Notification Worker"
];

function toDatetimeLocal(value) {
  if (!value) return "";
  const match = /^(\d{4}-\d{2}-\d{2})[ T](\d{2}:\d{2})/.exec(value.trim());
  return match ? `${match[1]}T${match[2]}` : "";
}

function formatReleaseWindow(localValue) {
  if (!localValue) return "";
  return `${localValue.replace("T", " ")} UTC`;
}

export default function ChangeRequestForm({ editingChange, onSave, onCancelEdit, saving }) {
  const [form, setForm] = useState(EMPTY_FORM);

  useEffect(() => {
    if (editingChange) {
      setForm({
        cr_number: editingChange.cr_number || "",
        title: editingChange.title || "",
        service_name: editingChange.service_name || "",
        owner: editingChange.owner || "",
        environment: editingChange.environment || "Production",
        risk_level: editingChange.risk_level || "Medium",
        release_window: toDatetimeLocal(editingChange.release_window),
        rollback_plan: editingChange.rollback_plan || ""
      });
    } else {
      setForm(EMPTY_FORM);
    }
  }, [editingChange]);

  const handleChange = (e) => {
    const { name, value } = e.target;
    const nextValue = name === "cr_number" ? value.toUpperCase() : value;
    setForm((prev) => ({ ...prev, [name]: nextValue }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    const payload = {
      ...form,
      release_window: formatReleaseWindow(form.release_window)
    };
    const ok = await onSave(payload);
    if (ok && !editingChange) {
      setForm(EMPTY_FORM);
    }
  };

  const idleLabel = editingChange ? "Update CR" : "Submit CR";
  const buttonLabel = saving ? "Saving..." : idleLabel;
  const headingText = editingChange
    ? `Update Change Request (${editingChange.cr_number})`
    : "Submit New Change Request";

  return (
    <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
      <div className="mb-5 flex items-center justify-between">
        <div>
          <h2 className="text-lg font-semibold text-slate-900">{headingText}</h2>
          <p className="text-xs text-slate-500">
            Complete the change details, target release window, and rollback plan for CAB review.
          </p>
        </div>
        {editingChange && (
          <button
            type="button"
            onClick={onCancelEdit}
            className="rounded-md border border-slate-200 px-3 py-1 text-xs font-medium text-slate-600 hover:bg-slate-50"
          >
            Cancel Edit
          </button>
        )}
      </div>

      <form onSubmit={handleSubmit} className="space-y-4">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <div>
            <label htmlFor="cr_number" className="mb-1 block text-xs font-semibold text-slate-700">
              CR Number
            </label>
            <input
              id="cr_number"
              type="text"
              name="cr_number"
              value={form.cr_number}
              onChange={handleChange}
              placeholder="CR-2026-104"
              required
              className="w-full rounded-lg border border-slate-300 px-3 py-2 font-mono text-sm uppercase focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
            />
          </div>

          <div>
            <label htmlFor="title" className="mb-1 block text-xs font-semibold text-slate-700">
              Change Title
            </label>
            <input
              id="title"
              type="text"
              name="title"
              value={form.title}
              onChange={handleChange}
              placeholder="e.g. Zero-Downtime API Rollout"
              required
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
            />
          </div>

          <div>
            <label htmlFor="service_name" className="mb-1 block text-xs font-semibold text-slate-700">
              Target Service
            </label>
            <input
              id="service_name"
              type="text"
              name="service_name"
              list="common-services"
              value={form.service_name}
              onChange={handleChange}
              placeholder="Select or type service"
              required
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
            />
            <datalist id="common-services">
              {COMMON_SERVICES.map((svc) => (
                <option key={svc} value={svc} />
              ))}
            </datalist>
          </div>

          <div>
            <label htmlFor="owner" className="mb-1 block text-xs font-semibold text-slate-700">
              Change Owner
            </label>
            <input
              id="owner"
              type="text"
              name="owner"
              value={form.owner}
              onChange={handleChange}
              placeholder="e.g. Ajay"
              required
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
            />
          </div>
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          <div>
            <label htmlFor="environment" className="mb-1 block text-xs font-semibold text-slate-700">
              Environment
            </label>
            <select
              id="environment"
              name="environment"
              value={form.environment}
              onChange={handleChange}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
            >
              <option value="Production">Production</option>
              <option value="Staging">Staging</option>
              <option value="DR">DR</option>
              <option value="Development">Development</option>
            </select>
          </div>

          <div>
            <label htmlFor="risk_level" className="mb-1 block text-xs font-semibold text-slate-700">
              Risk Level
            </label>
            <select
              id="risk_level"
              name="risk_level"
              value={form.risk_level}
              onChange={handleChange}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
            >
              <option value="Low">Low Risk</option>
              <option value="Medium">Medium Risk</option>
              <option value="High">High Risk</option>
              <option value="Emergency">Emergency</option>
            </select>
          </div>

          <div>
            <label htmlFor="release_window" className="mb-1 block text-xs font-semibold text-slate-700">
              Release Window (UTC)
            </label>
            <input
              id="release_window"
              type="datetime-local"
              name="release_window"
              value={form.release_window}
              onChange={handleChange}
              required
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
            />
          </div>
        </div>

        <div className="flex flex-col gap-3 sm:flex-row sm:items-end">
          <div className="flex-1">
            <label htmlFor="rollback_plan" className="mb-1 block text-xs font-semibold text-slate-700">
              Rollback Plan
            </label>
            <textarea
              id="rollback_plan"
              name="rollback_plan"
              rows={2}
              value={form.rollback_plan}
              onChange={handleChange}
              placeholder="e.g. Revert container tag via docker-compose and restore DB snapshot."
              required
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
            />
          </div>
          <button
            type="submit"
            disabled={saving}
            className="h-10 shrink-0 rounded-lg bg-indigo-600 px-6 text-sm font-semibold text-white transition hover:bg-indigo-700 disabled:opacity-50"
          >
            {buttonLabel}
          </button>
        </div>
      </form>
    </section>
  );
}
