import React from "react";

const variants = {
  primary:
    "bg-netflix-red text-white hover:bg-netflix-lightred active:bg-netflix-darkred font-semibold shadow-lg hover:shadow-xl hover:scale-105 active:scale-100",
  secondary:
    "bg-[#2a2a2a] text-white border border-[#404040] hover:bg-[#3a3a3a] hover:border-[#505050]",
  ghost:
    "bg-transparent text-gray-400 hover:text-white hover:bg-[#2a2a2a]",
  danger:
    "bg-red-900/30 text-red-400 border border-red-900/50 hover:bg-red-900/50 hover:border-red-900/70",
};

const sizes = {
  sm: "px-4 py-2 text-sm rounded-lg",
  md: "px-6 py-3 text-sm rounded-lg",
  lg: "px-8 py-4 text-base rounded-lg",
  xl: "px-10 py-5 text-lg rounded-lg",
};

const Button = ({
  children,
  variant = "primary",
  size = "md",
  loading = false,
  disabled = false,
  icon,
  iconPosition = "left",
  fullWidth = false,
  className = "",
  onClick,
  type = "button",
  ...props
}) => {
  const isDisabled = disabled || loading;

  return (
    <button
      type={type}
      onClick={onClick}
      disabled={isDisabled}
      className={[
        "inline-flex items-center justify-center gap-2.5 font-body transition-all duration-200 cursor-pointer select-none",
        "focus:outline-none focus-visible:ring-2 focus-visible:ring-netflix-red/50 focus-visible:ring-offset-2 focus-visible:ring-offset-[#141414]",
        variants[variant],
        sizes[size],
        fullWidth ? "w-full" : "",
        isDisabled ? "opacity-50 cursor-not-allowed pointer-events-none" : "",
        className,
      ]
        .filter(Boolean)
        .join(" ")}
      {...props}
    >
      {loading ? (
        <>
          <LoadingSpinner />
          <span>Loading…</span>
        </>
      ) : (
        <>
          {icon && iconPosition === "left" && <span className="flex-shrink-0">{icon}</span>}
          {children && <span>{children}</span>}
          {icon && iconPosition === "right" && <span className="flex-shrink-0">{icon}</span>}
        </>
      )}
    </button>
  );
};

const LoadingSpinner = () => (
  <svg
    className="animate-spin h-4 w-4"
    xmlns="http://www.w3.org/2000/svg"
    fill="none"
    viewBox="0 0 24 24"
  >
    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
    <path
      className="opacity-75"
      fill="currentColor"
      d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"
    />
  </svg>
);

export default Button;
