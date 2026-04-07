import React, { useState } from "react";

const Input = ({
  label,
  id,
  type = "text",
  placeholder,
  value,
  onChange,
  error,
  hint,
  icon,
  iconPosition = "left",
  required = false,
  disabled = false,
  className = "",
  inputClassName = "",
  ...props
}) => {
  const [showPassword, setShowPassword] = useState(false);
  const isPassword = type === "password";
  const inputType = isPassword ? (showPassword ? "text" : "password") : type;

  return (
    <div className={`flex flex-col gap-1.5 ${className}`}>
      {label && (
        <label
          htmlFor={id}
          className="text-xs font-semibold uppercase tracking-widest text-[#8888AA] font-display"
        >
          {label}
          {required && <span className="text-[#C8F135] ml-1">*</span>}
        </label>
      )}
      <div className="relative group">
        {icon && iconPosition === "left" && (
          <span className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-muted group-focus-within:text-netflix-red transition-colors pointer-events-none">
            {icon}
          </span>
        )}
        <input
          id={id}
          type={inputType}
          placeholder={placeholder}
          value={value}
          onChange={onChange}
          disabled={disabled}
          required={required}
          className={[
            "w-full bg-ink-900 text-white placeholder-[#444455]",
            "border transition-all duration-200 rounded-2xl py-3.5 text-sm font-body",
            "focus:outline-none focus:ring-2 focus:ring-netflix-red/30",
            icon && iconPosition === "left" ? "pl-12 pr-4" : "px-4",
            icon && iconPosition === "right" ? "pr-12" : "",
            isPassword ? "pr-12" : "",
            error
              ? "border-red-500/50 focus:border-red-500 focus:ring-red-500/20"
              : "border-[rgba(255,255,255,0.1)] focus:border-netflix-red/50",
            disabled ? "opacity-50 cursor-not-allowed" : "cursor-text",
            inputClassName,
          ]
            .filter(Boolean)
            .join(" ")}
          {...props}
        />
        {isPassword && (
          <button
            type="button"
            onClick={() => setShowPassword((p) => !p)}
            className="absolute right-4 top-1/2 -translate-y-1/2 text-slate-muted hover:text-netflix-red transition-colors"
            tabIndex={-1}
          >
            {showPassword ? <EyeOffIcon /> : <EyeIcon />}
          </button>
        )}
        {icon && iconPosition === "right" && !isPassword && (
          <span className="absolute right-4 top-1/2 -translate-y-1/2 text-[#8888AA] pointer-events-none">
            {icon}
          </span>
        )}
      </div>
      {error && (
        <p className="text-xs text-red-400 flex items-center gap-1.5 mt-0.5">
          <svg width="12" height="12" viewBox="0 0 24 24" fill="currentColor">
            <path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm1 15h-2v-2h2v2zm0-4h-2V7h2v6z" />
          </svg>
          {error}
        </p>
      )}
      {hint && !error && <p className="text-xs text-[#555566] mt-0.5">{hint}</p>}
    </div>
  );
};

const EyeIcon = () => (
  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
    <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z" />
    <circle cx="12" cy="12" r="3" />
  </svg>
);

const EyeOffIcon = () => (
  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
    <path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19m-6.72-1.07a3 3 0 1 1-4.24-4.24" />
    <line x1="1" y1="1" x2="23" y2="23" />
  </svg>
);

export default Input;
