import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { authService } from "../services/api";
import Button from "../components/Button";
import Input from "../components/Input";

const LoginPage = () => {
  const { login, loading } = useAuth();
  const navigate = useNavigate();
  const [isSignup, setIsSignup] = useState(false);
  const [form, setForm] = useState({ name: "", email: "", password: "" });
  const [errors, setErrors] = useState({});
  const [globalError, setGlobalError] = useState("");

  const validate = () => {
    const errs = {};
    if (isSignup && !form.name) errs.name = "Name is required";
    if (!form.email) errs.email = "Email is required";
    else if (!/\S+@\S+\.\S+/.test(form.email)) errs.email = "Enter a valid email";
    if (!form.password) errs.password = "Password is required";
    else if (form.password.length < 6) errs.password = "Minimum 6 characters";
    return errs;
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setGlobalError("");
    const errs = validate();
    if (Object.keys(errs).length) return setErrors(errs);
    setErrors({});
    
    if (isSignup) {
      try {
        await authService.signup(form.name, form.email, form.password);
        const result = await login(form.email, form.password);
        if (result.success) {
          navigate("/dashboard");
        } else {
          setGlobalError(result.error);
        }
      } catch (error) {
        setGlobalError(error?.detail || "Signup failed. Please try again.");
      }
    } else {
      const result = await login(form.email, form.password);
      if (result.success) {
        navigate("/dashboard");
      } else {
        setGlobalError(result.error);
      }
    }
  };

  const handleChange = (field) => (e) => {
    setForm((f) => ({ ...f, [field]: e.target.value }));
    if (errors[field]) setErrors((er) => ({ ...er, [field]: "" }));
  };

  const fillDemo = () => {
    setForm({ name: "Demo User", email: "demo@smartspend.app", password: "demo123" });
    setErrors({});
    setGlobalError("");
  };

  const toggleMode = () => {
    setIsSignup(!isSignup);
    setErrors({});
    setGlobalError("");
  };

  return (
    <div className="min-h-screen bg-[#141414] flex items-center justify-center p-4 relative overflow-hidden">
      {/* Background decoration */}
      <div className="absolute inset-0 overflow-hidden pointer-events-none">
        <div className="absolute top-1/4 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[600px] h-[600px] rounded-full bg-netflix-red opacity-[0.15] blur-[120px]" />
        <div className="absolute bottom-0 right-1/4 w-[300px] h-[300px] rounded-full bg-netflix-red opacity-[0.1] blur-[80px]" />
      </div>

      <div className="w-full max-w-md relative z-10">
        {/* Logo */}
        <div className="text-center mb-10 animate-fade-up">
          <div className="inline-flex items-center justify-center w-16 h-16 rounded-xl netflix-gradient mb-5 shadow-xl">
            <svg width="32" height="32" viewBox="0 0 24 24" fill="none">
              <path d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2" fill="white" />
              <rect x="9" y="3" width="6" height="4" rx="1" fill="white" />
              <path d="M9 12l2 2 4-4" stroke="#E50914" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
          </div>
          <h1 className="font-display text-4xl font-bold text-white tracking-tight mb-2">SmartSpend</h1>
          <p className="text-gray-500 text-sm font-mono tracking-wider uppercase">AI-Powered Expense Tracking</p>
        </div>

        {/* Card */}
        <div
          className="rounded-xl p-8 bg-[#181818] shadow-2xl animate-fade-up border border-[#2a2a2a]"
          style={{ animationDelay: "100ms", animationFillMode: "both" }}
        >
          <h2 className="font-display text-2xl font-bold text-white mb-2">
            {isSignup ? "Create Account" : "Welcome back"}
          </h2>
          <p className="text-gray-500 text-sm mb-8">
            {isSignup ? "Sign up to start tracking expenses" : "Sign in to manage your expenses"}
          </p>

          {globalError && (
            <div className="mb-6 px-4 py-3 rounded-lg bg-red-900/20 border border-red-900/50 text-red-400 text-sm flex items-center gap-2.5">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor" className="flex-shrink-0">
                <path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm1 15h-2v-2h2v2zm0-4h-2V7h2v6z" />
              </svg>
              {globalError}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-5" noValidate>
            {isSignup && (
              <Input
                id="name"
                label="Full Name"
                type="text"
                placeholder="John Doe"
                value={form.name}
                onChange={handleChange("name")}
                error={errors.name}
                required
                icon={
                  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
                    <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2" />
                    <circle cx="12" cy="7" r="4" />
                  </svg>
                }
              />
            )}
            <Input
              id="email"
              label="Email Address"
              type="email"
              placeholder="you@company.com"
              value={form.email}
              onChange={handleChange("email")}
              error={errors.email}
              required
              icon={
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
                  <path d="M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2z" />
                  <polyline points="22,6 12,13 2,6" />
                </svg>
              }
            />
            <Input
              id="password"
              label="Password"
              type="password"
              placeholder="Min. 6 characters"
              value={form.password}
              onChange={handleChange("password")}
              error={errors.password}
              required
              icon={
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
                  <rect x="3" y="11" width="18" height="11" rx="2" ry="2" />
                  <path d="M7 11V7a5 5 0 0110 0v4" />
                </svg>
              }
            />

            <div className="pt-2">
              <Button type="submit" loading={loading} fullWidth size="lg">
                {isSignup ? "Sign Up" : "Sign In"}
              </Button>
            </div>
          </form>

          <div className="mt-6 pt-6 border-t border-[#2a2a2a]">
            <button
              onClick={toggleMode}
              className="w-full text-center text-sm text-gray-400 hover:text-netflix-red transition-colors mb-3"
            >
              {isSignup ? "Already have an account? Sign in →" : "Don't have an account? Sign up →"}
            </button>
            {!isSignup && (
              <button
                onClick={fillDemo}
                className="w-full text-center text-sm text-gray-400 hover:text-netflix-red transition-colors"
              >
                Use demo credentials →
              </button>
            )}
          </div>
        </div>

        <p className="text-center text-xs text-gray-600 mt-8">
          © 2026 SmartSpend. AI-powered expense management.
        </p>
      </div>
    </div>
  );
};

export default LoginPage;
