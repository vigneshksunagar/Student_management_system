import React, { useCallback, useEffect, useState } from "react";
import { api, clearSession, getStoredSession } from "./api";
import CabBoardPage from "./components/CabBoardPage";
import EmployeePortal from "./components/EmployeePortal";
import LoginPage from "./components/LoginPage";

function resolveRoute(user) {
  const path = window.location.pathname;
  if (!user) return "/login";
  if (path === "/employee" || path === "/cab") return path;
  return user.role === "cab" ? "/cab" : "/employee";
}

export default function App() {
  const [session, setSession] = useState(() => getStoredSession());
  const [route, setRoute] = useState(() => resolveRoute(getStoredSession()?.user));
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
  const [editingChange, setEditingChange] = useState(null);
  const [saving, setSaving] = useState(false);
  const [banner, setBanner] = useState(null);
  const [loginError, setLoginError] = useState(null);

  const navigate = useCallback((nextRoute) => {
    window.history.pushState({}, "", nextRoute);
    setRoute(nextRoute);
    setBanner(null);
  }, []);

  useEffect(() => {
    const onPopState = () => setRoute(resolveRoute(session?.user));
    window.addEventListener("popstate", onPopState);
    return () => window.removeEventListener("popstate", onPopState);
  }, [session]);

  const loadData = useCallback(async () => {
    if (!session?.user) return;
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
  }, [session, statusFilter, filterChangeId]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleLogin = async (username, password) => {
    setLoginError(null);
    try {
      const res = await api.login(username, password);
      setSession({ token: res.token, user: res.user });
      const target = res.user.role === "cab" ? "/cab" : "/employee";
      navigate(target);
    } catch (err) {
      setLoginError(err.message);
    }
  };

  const handleRegister = async (payload) => {
    setLoginError(null);
    try {
      const res = await api.register(payload);
      setSession({ token: res.token, user: res.user });
      const target = res.user.role === "cab" ? "/cab" : "/employee";
      navigate(target);
      setBanner({ type: "success", text: `Account '${res.user.username}' created and signed in.` });
    } catch (err) {
      setLoginError(err.message);
    }
  };

  const handleLogout = () => {
    clearSession();
    setSession(null);
    setEditingChange(null);
    setBanner(null);
    navigate("/login");
  };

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
        decision,
        comments: `CAB gate action: ${decision}`
      });
      setBanner({ type: "success", text: res.message });
      await loadData();
    } catch (err) {
      setBanner({ type: "error", text: err.message });
    }
  };

  const user = session?.user;
  const roleLabel = user?.role === "cab" ? "CAB Board" : "Employee";

  const employeeBtnClass =
    route === "/employee"
      ? "bg-indigo-600 text-white"
      : "border border-slate-200 bg-white text-slate-700 hover:bg-slate-50";

  const cabBtnClass =
    route === "/cab"
      ? "bg-indigo-600 text-white"
      : "border border-slate-200 bg-white text-slate-700 hover:bg-slate-50";

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-7xl flex-col gap-3 px-4 py-5 sm:flex-row sm:items-center sm:justify-between sm:px-6 lg:px-8">
          <div>
            <h1 className="text-2xl font-bold tracking-tight text-slate-900">
              Change Advisory Board &amp; Release Governance System
            </h1>
            <p className="text-sm text-slate-500">
              React + Tailwind CSS &middot; Flask REST API &middot; MongoDB &middot; Jenkins &amp; Docker CI/CD
            </p>
          </div>

          {user && (
            <div className="flex flex-wrap items-center gap-2">
              <button
                type="button"
                onClick={() => navigate("/employee")}
                className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition ${employeeBtnClass}`}
              >
                Employee Portal
              </button>
              <button
                type="button"
                onClick={() => navigate("/cab")}
                className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition ${cabBtnClass}`}
              >
                CAB Governance Board
              </button>
              <span className="rounded-full bg-emerald-50 px-3 py-1 text-xs font-semibold text-emerald-700 ring-1 ring-emerald-200">
                {user.name} &middot; {roleLabel}
              </span>
              <button
                type="button"
                onClick={handleLogout}
                className="rounded-lg border border-rose-200 px-3 py-1.5 text-xs font-semibold text-rose-600 hover:bg-rose-50"
              >
                Sign Out
              </button>
            </div>
          )}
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

        {!user && (
          <LoginPage
            onLogin={handleLogin}
            onRegister={handleRegister}
            errorMessage={loginError}
          />
        )}

        {user && route === "/employee" && (
          <EmployeePortal
            user={user}
            changes={changes}
            editingChange={editingChange}
            onSave={handleSaveChange}
            onCancelEdit={() => setEditingChange(null)}
            onEdit={setEditingChange}
            onDelete={handleDeleteChange}
            saving={saving}
          />
        )}

        {user && route === "/cab" && (
          <CabBoardPage
            user={user}
            dashboard={dashboard}
            changes={changes}
            reviews={reviews}
            statusFilter={statusFilter}
            onStatusFilterChange={setStatusFilter}
            filterChangeId={filterChangeId}
            onFilterChangeId={setFilterChangeId}
            onDecision={handleDecision}
            onDelete={handleDeleteChange}
            onNavigateEmployee={() => navigate("/employee")}
            onLogout={handleLogout}
          />
        )}
      </main>
    </div>
  );
}
