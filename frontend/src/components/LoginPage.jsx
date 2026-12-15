import React, { useState } from "react";

export default function LoginPage({ onLogin, onRegister, errorMessage }) {
  const [mode, setMode] = useState("login");
  const [username, setUsername] = useState("");
  const [name, setName] = useState("");
  const [role, setRole] = useState("employee");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      if (mode === "login") {
        await onLogin(username, password);
      } else {
        await onRegister({ username, name, role, password });
      }
    } finally {
      setSubmitting(false);
    }
  };

  const fillDemo = (user, pass) => {
    setMode("login");
    setUsername(user);
    setPassword(pass);
  };

  const loginTabClass =
    mode === "login"
      ? "border-b-2 border-indigo-600 text-indigo-600"
      : "text-slate-500 hover:text-slate-800";

  const registerTabClass =
    mode === "register"
      ? "border-b-2 border-indigo-600 text-indigo-600"
      : "text-slate-500 hover:text-slate-800";

  const submitLabel = mode === "login" ? "Sign In" : "Create Account";

  return (
    <div className="mx-auto max-w-md py-8">
      <div className="rounded-2xl border border-slate-200 bg-white p-8 shadow-sm">
        <div className="mb-6 flex border-b border-slate-200">
          <button
            type="button"
            onClick={() => setMode("login")}
            className={`flex-1 pb-3 text-sm font-semibold transition ${loginTabClass}`}
          >
            Sign In
          </button>
          <button
            type="button"
            onClick={() => setMode("register")}
            className={`flex-1 pb-3 text-sm font-semibold transition ${registerTabClass}`}
          >
            Create Account
          </button>
        </div>

        <h2 className="text-xl font-bold text-slate-900">
          {mode === "login" ? "Portal Sign In" : "Register New Account"}
        </h2>
        <p className="mt-1 text-sm text-slate-500">
          {mode === "login"
            ? "Authenticate as an Employee to submit requests, or as a CAB Board Member to govern releases."
            : "Create a new Employee or CAB Board user stored in MongoDB."}
        </p>

        {errorMessage && (
          <div className="mt-4 rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-sm font-medium text-rose-700">
            {errorMessage}
          </div>
        )}

        <form onSubmit={handleSubmit} className="mt-6 space-y-4">
          <div>
            <label htmlFor="login-username" className="mb-1 block text-xs font-semibold text-slate-700">
              Username
            </label>
            <input
              id="login-username"
              type="text"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              placeholder="e.g. rahul or ajay"
              required
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
            />
          </div>

          {mode === "register" && (
            <>
              <div>
                <label htmlFor="reg-name" className="mb-1 block text-xs font-semibold text-slate-700">
                  Full Name
                </label>
                <input
                  id="reg-name"
                  type="text"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="e.g. Ajay (DevOps)"
                  required
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
                />
              </div>

              <div>
                <label htmlFor="reg-role" className="mb-1 block text-xs font-semibold text-slate-700">
                  Account Role
                </label>
                <select
                  id="reg-role"
                  value={role}
                  onChange={(e) => setRole(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
                >
                  <option value="employee">Employee (Submit &amp; Track CRs)</option>
                  <option value="cab">CAB Board Member (Approve &amp; Release)</option>
                </select>
              </div>
            </>
          )}

          <div>
            <label htmlFor="login-password" className="mb-1 block text-xs font-semibold text-slate-700">
              Password
            </label>
            <input
              id="login-password"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder={mode === "register" ? "Minimum 4 characters" : "Enter password"}
              required
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
            />
          </div>

          <button
            type="submit"
            disabled={submitting}
            className="w-full rounded-lg bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-indigo-700 disabled:opacity-50"
          >
            {submitting ? "Please wait..." : submitLabel}
          </button>
        </form>

        <div className="mt-6 border-t border-slate-200 pt-5">
          <p className="mb-3 text-xs font-semibold uppercase tracking-wider text-slate-500">
            Quick Demo Accounts
          </p>
          <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
            <button
              type="button"
              onClick={() => fillDemo("rahul", "emp123")}
              className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-left text-xs hover:bg-slate-100"
            >
              <span className="block font-semibold text-slate-900">Employee Portal</span>
              <span className="font-mono text-slate-600">rahul / emp123</span>
            </button>
            <button
              type="button"
              onClick={() => fillDemo("cabchair", "cab123")}
              className="rounded-lg border border-indigo-200 bg-indigo-50 px-3 py-2 text-left text-xs hover:bg-indigo-100"
            >
              <span className="block font-semibold text-indigo-900">CAB Governance Board</span>
              <span className="font-mono text-indigo-700">cabchair / cab123</span>
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
