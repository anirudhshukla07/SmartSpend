import React, { useState } from "react";
import { NavLink, useNavigate, useLocation } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

const navItems = [
  { path: "/dashboard", label: "Dashboard" },
  { path: "/expenses", label: "Expenses" },
  { path: "/budgets", label: "Budgets" },
  { path: "/analytics", label: "Analytics" },
  { path: "/upload", label: "Upload" },
];

const Navbar = () => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [menuOpen, setMenuOpen] = useState(false);

  const currentPage = navItems.find((n) => n.path === location.pathname)?.label || "App";

  const handleLogout = () => {
    logout();
    navigate("/login");
    setMenuOpen(false);
  };

  return (
    <header className="md:hidden sticky top-0 z-50 bg-[#141414]/98 backdrop-blur-lg border-b border-[#2a2a2a]">
      <div className="flex items-center justify-between px-4 h-16">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-lg netflix-gradient flex items-center justify-center shadow-lg">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none">
              <path d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2" fill="white" />
              <rect x="9" y="3" width="6" height="4" rx="1" fill="white" />
              <path d="M9 12l2 2 4-4" stroke="#E50914" strokeWidth="2" strokeLinecap="round" />
            </svg>
          </div>
          <span className="font-display font-bold text-white text-lg">{currentPage}</span>
        </div>
        <button
          onClick={() => setMenuOpen((o) => !o)}
          className="p-2 rounded-lg text-gray-400 hover:text-white hover:bg-[#2a2a2a] transition-all"
        >
          {menuOpen ? (
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <line x1="18" y1="6" x2="6" y2="18" />
              <line x1="6" y1="6" x2="18" y2="18" />
            </svg>
          ) : (
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <line x1="3" y1="12" x2="21" y2="12" />
              <line x1="3" y1="6" x2="21" y2="6" />
              <line x1="3" y1="18" x2="21" y2="18" />
            </svg>
          )}
        </button>
      </div>
      {menuOpen && (
        <div className="bg-[#141414] border-t border-[#2a2a2a] px-4 py-4 space-y-2 animate-fade-in">
          {navItems.map((item) => (
            <NavLink
              key={item.path}
              to={item.path}
              onClick={() => setMenuOpen(false)}
              className={({ isActive }) =>
                `block px-4 py-3 rounded-lg text-sm font-semibold transition-all ${
                  isActive
                    ? "bg-netflix-red text-white shadow-lg"
                    : "text-gray-400 hover:text-white hover:bg-[#2a2a2a]"
                }`
              }
            >
              {item.label}
            </NavLink>
          ))}
          
          {/* User Info */}
          {user && (
            <div className="flex items-center gap-3 px-4 py-3 mt-4 rounded-lg bg-[#1a1a1a] border-t border-[#2a2a2a]">
              <div className="w-10 h-10 rounded-full netflix-gradient flex items-center justify-center text-white font-bold text-sm shadow-lg">
                {user.avatar}
              </div>
              <div className="flex-1 min-w-0">
                <p className="text-sm font-semibold text-white truncate capitalize">{user.name}</p>
                <p className="text-xs text-gray-500 truncate">{user.email}</p>
              </div>
            </div>
          )}
          
          {/* Sign Out Button */}
          <button
            onClick={handleLogout}
            className="flex items-center justify-center gap-2 w-full px-4 py-3 rounded-lg text-sm font-semibold text-white bg-red-900/30 hover:bg-red-900/50 transition-all"
          >
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <path d="M9 21H5a2 2 0 01-2-2V5a2 2 0 012-2h4" />
              <polyline points="16 17 21 12 16 7" />
              <line x1="21" y1="12" x2="9" y2="12" />
            </svg>
            Sign Out
          </button>
        </div>
      )}
    </header>
  );
};

export default Navbar;
