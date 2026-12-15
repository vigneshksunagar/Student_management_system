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
        release_window: editingChange.release_window || "",
        rollback_plan: editingChange.rollback_plan || ""
      });
    } else {
      setForm(EMPTY_FORM);
    }
  }, [editingChange]);

  const handleChange = (e) => {
    const { name, value } = e.target;
    setForm((prev) => ({ ...prev, [name]: value }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    const ok = await onSave(form);
    if (ok && !editingChange) {
      setForm(EMPTY_FORM);
    }
  };

  const idleLabel = editingChange ? "Update CR" : "Submit CR";
  const buttonLabel = saving ? "Saving..." : idleLabel;

  return (
    <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
      <div className="mb-4 flex items-center justify-between">
        <h2 className="text-lg font-semibold text-slate-900">
          {editingChange
            ? `Update Change Request (${editingChange.cr_number})`
            : "Submit New Change Request"}
        </h2>
        {editingChange && (
          <button
            type="button"
            onClick={onCancelEdit}
            className="text-sm font-medium text-slate-500 hover:text-slate-800"
          >
            Cancel Edit
          </button>
        )}
      </div>

      <form onSubmit={handleSubmit} className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <input
          type="text"
          name="cr_number"
          value={form.cr_number}
          onChange={handleChange}
          placeholder="CR Number (e.g. CR-2026-104)"
          required
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
        />
        <input
          type="text"
          name="title"
          value={form.title}
          onChange={handleChange}
          placeholder="Change Title"
          required
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
        />
        <input
          type="text"
          name="service_name"
          value={form.service_name}
          onChange={handleChange}
          placeholder="Service (e.g. Auth Service)"
          required
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
        />
        <input
          type="text"
          name="owner"
          value={form.owner}
          onChange={handleChange}
          placeholder="Change Owner"
          required
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
        />
        <select
          name="environment"
          value={form.environment}
          onChange={handleChange}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
        >
          <option value="Production">Production</option>
          <option value="Staging">Staging</option>
          <option value="DR">DR</option>
          <option value="Development">Development</option>
        </select>
        <select
          name="risk_level"
          value={form.risk_level}
          onChange={handleChange}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
        >
          <option value="Low">Low Risk</option>
          <option value="Medium">Medium Risk</option>
          <option value="High">High Risk</option>
          <option value="Emergency">Emergency</option>
        </select>
        <input
          type="text"
          name="release_window"
          value={form.release_window}
          onChange={handleChange}
          placeholder="Release Window (e.g. 2026-12-22 02:00 UTC)"
          required
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
        />
        <input
          type="text"
          name="rollback_plan"
          value={form.rollback_plan}
          onChange={handleChange}
          placeholder="Rollback Plan"
          required
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
        />
        <div className="sm:col-span-2 lg:col-span-4 flex justify-end">
          <button
            type="submit"
            disabled={saving}
            className="rounded-lg bg-indigo-600 px-6 py-2 text-sm font-semibold text-white transition hover:bg-indigo-700 disabled:opacity-50"
          >
            {buttonLabel}
          </button>
        </div>
      </form>
    </section>
  );
}
