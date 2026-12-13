import React, { useEffect, useState } from "react";

const EMPTY_FORM = { usn: "", name: "", department: "", email: "" };

export default function StudentForm({ editingStudent, onSave, onCancelEdit, saving }) {
  const [form, setForm] = useState(EMPTY_FORM);

  useEffect(() => {
    if (editingStudent) {
      setForm({
        usn: editingStudent.usn || "",
        name: editingStudent.name || "",
        department: editingStudent.department || "",
        email: editingStudent.email || ""
      });
    } else {
      setForm(EMPTY_FORM);
    }
  }, [editingStudent]);

  const handleChange = (e) => {
    const { name, value } = e.target;
    setForm((prev) => ({ ...prev, [name]: value }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    const ok = await onSave(form);
    if (ok && !editingStudent) {
      setForm(EMPTY_FORM);
    }
  };

  const idleLabel = editingStudent ? "Update" : "Save";
  const buttonLabel = saving ? "Saving..." : idleLabel;

  return (
    <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
      <div className="mb-4 flex items-center justify-between">
        <h2 className="text-lg font-semibold text-slate-900">
          {editingStudent ? `Update Student #${editingStudent.id}` : "Add Student"}
        </h2>
        {editingStudent && (
          <button
            type="button"
            onClick={onCancelEdit}
            className="text-sm font-medium text-slate-500 hover:text-slate-800"
          >
            Cancel Edit
          </button>
        )}
      </div>

      <form onSubmit={handleSubmit} className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-5">
        <input
          type="text"
          name="usn"
          value={form.usn}
          onChange={handleChange}
          placeholder="USN (e.g. 1MS21CS104)"
          required
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
        />
        <input
          type="text"
          name="name"
          value={form.name}
          onChange={handleChange}
          placeholder="Full Name"
          required
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
        />
        <input
          type="text"
          name="department"
          value={form.department}
          onChange={handleChange}
          placeholder="Department (e.g. CSE)"
          required
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
        />
        <input
          type="email"
          name="email"
          value={form.email}
          onChange={handleChange}
          placeholder="Email Address"
          required
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
        />
        <button
          type="submit"
          disabled={saving}
          className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white transition hover:bg-indigo-700 disabled:opacity-50"
        >
          {buttonLabel}
        </button>
      </form>
    </section>
  );
}
