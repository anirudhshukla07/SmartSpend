import React from "react";

const StatCard = ({ label, value, sub, icon, accent = false, delay = 0 }) => {
  return (
    <div
      className={`relative rounded-2xl p-6 border transition-all duration-300 group animate-fade-up ${
        accent
          ? "netflix-gradient border-transparent shadow-glow"
          : "bg-ink-900 border-[rgba(255,255,255,0.1)] hover:border-netflix-red/30"
      }`}
      style={{ animationDelay: `${delay}ms`, animationFillMode: "both" }}
    >
      <div className="flex items-start justify-between">
        <div>
          <p
            className={`text-xs font-semibold uppercase tracking-widest font-display mb-3 ${
              accent ? "text-white/70" : "text-slate-muted"
            }`}
          >
            {label}
          </p>
          <p
            className={`text-3xl font-bold font-display tracking-tight ${
              accent ? "text-white" : "text-white"
            }`}
          >
            {value}
          </p>
          {sub && (
            <p className={`text-xs mt-2 ${accent ? "text-white/70" : "text-slate-muted"}`}>
              {sub}
            </p>
          )}
        </div>
        {icon && (
          <div
            className={`w-10 h-10 rounded-xl flex items-center justify-center flex-shrink-0 ${
              accent ? "bg-[rgba(0,0,0,0.2)]" : "bg-netflix-red/10"
            }`}
          >
            <span className={accent ? "text-white" : "text-netflix-red"}>{icon}</span>
          </div>
        )}
      </div>
    </div>
  );
};

export default StatCard;
