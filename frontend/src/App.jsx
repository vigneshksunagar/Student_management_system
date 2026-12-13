import React, { useCallback, useEffect, useMemo, useState } from "react";
import { api } from "./api";
import AttendanceHistory from "./components/AttendanceHistory";
import DashboardStats from "./components/DashboardStats";
import StudentForm from "./components/StudentForm";
import StudentTable from "./components/StudentTable";

function todayIso() {
  return new Date().toISOString().slice(0, 10);
}

export default function App() {
  const [students, setStudents] = useState([]);
  const [dashboard, setDashboard] = useState({
    total_students: 0,
    present_today: 0,
    absent_today: 0,
    overall_attendance_percentage: 0
  });
  const [todayRecords, setTodayRecords] = useState([]);
  const [historyRecords, setHistoryRecords] = useState([]);
  const [selectedDate, setSelectedDate] = useState(todayIso());
  const [filterStudentId, setFilterStudentId] = useState("");
  const [editingStudent, setEditingStudent] = useState(null);
  const [saving, setSaving] = useState(false);
  const [banner, setBanner] = useState(null);

  const loadData = useCallback(async () => {
    try {
      const [studentsRes, dashRes, dayAttRes, histAttRes] = await Promise.all([
        api.getStudents(),
        api.getDashboard(selectedDate),
        api.getAttendance({ date: selectedDate }),
        api.getAttendance({ student_id: filterStudentId || undefined })
      ]);
      setStudents(studentsRes.students || []);
      setDashboard(dashRes);
      setTodayRecords(dayAttRes.records || []);
      setHistoryRecords(histAttRes.records || []);
    } catch (err) {
      setBanner({ type: "error", text: err.message });
    }
  }, [selectedDate, filterStudentId]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const attendanceByStudent = useMemo(() => {
    const map = {};
    for (const rec of todayRecords) {
      map[rec.student_id] = rec.status;
    }
    return map;
  }, [todayRecords]);

  const handleSaveStudent = async (form) => {
    setSaving(true);
    setBanner(null);
    try {
      if (editingStudent) {
        await api.updateStudent(editingStudent.id, form);
        setBanner({ type: "success", text: `Updated ${form.name} successfully.` });
        setEditingStudent(null);
      } else {
        await api.createStudent(form);
        setBanner({ type: "success", text: `Added ${form.name} successfully.` });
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

  const handleDeleteStudent = async (id, name) => {
    setBanner(null);
    try {
      await api.deleteStudent(id);
      if (editingStudent?.id === id) {
        setEditingStudent(null);
      }
      setBanner({ type: "success", text: `Deleted ${name} (#${id}).` });
      await loadData();
    } catch (err) {
      setBanner({ type: "error", text: err.message });
    }
  };

  const handleMarkAttendance = async (studentId, status) => {
    setBanner(null);
    try {
      await api.markAttendance({
        student_id: studentId,
        date: selectedDate,
        status
      });
      setBanner({ type: "success", text: `Marked student #${studentId} as ${status}.` });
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
              Student Management System
            </h1>
            <p className="text-sm text-slate-500">
              React + Tailwind CSS &middot; Flask REST API &middot; MySQL &middot; Jenkins &amp; Docker CI/CD
            </p>
          </div>
          <span className="inline-flex w-fit items-center rounded-full bg-emerald-50 px-3 py-1 text-xs font-semibold text-emerald-700 ring-1 ring-emerald-200">
            Two-Stage DevOps Pipeline Ready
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

        <StudentForm
          editingStudent={editingStudent}
          onSave={handleSaveStudent}
          onCancelEdit={() => setEditingStudent(null)}
          saving={saving}
        />

        <StudentTable
          students={students}
          attendanceByStudent={attendanceByStudent}
          selectedDate={selectedDate}
          onDateChange={setSelectedDate}
          onMarkAttendance={handleMarkAttendance}
          onEdit={setEditingStudent}
          onDelete={handleDeleteStudent}
        />

        <AttendanceHistory
          records={historyRecords}
          students={students}
          filterStudentId={filterStudentId}
          onFilterChange={setFilterStudentId}
        />
      </main>
    </div>
  );
}
