import React, { createContext, useContext, useState, useCallback, useEffect } from "react";
import { authService } from "../services/api";

const AuthContext = createContext(null);

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(false);
  const [initializing, setInitializing] = useState(true);

  useEffect(() => {
    const checkAuth = async () => {
      const saved = localStorage.getItem("smartspend_user");
      const token = localStorage.getItem("smartspend_token");
      
      if (saved && token) {
        try {
          // Add a timeout to prevent infinite loading
          const timeoutPromise = new Promise((_, reject) => 
            setTimeout(() => reject(new Error('Auth check timeout')), 5000)
          );
          const userData = await Promise.race([authService.me(), timeoutPromise]);
          setUser({
            id: userData.id,
            name: userData.name,
            email: userData.email,
            avatar: userData.name?.[0]?.toUpperCase() || userData.email[0].toUpperCase(),
          });
        } catch (error) {
          console.error("Auth check failed:", error);
          localStorage.removeItem("smartspend_user");
          localStorage.removeItem("smartspend_token");
          setUser(null);
        }
      }
      setInitializing(false);
    };
    checkAuth();
  }, []);

  const login = useCallback(async (email, password) => {
    setLoading(true);
    try {
      await authService.login(email, password);
      const userData = await authService.me();
      const user = {
        id: userData.id,
        name: userData.name,
        email: userData.email,
        avatar: userData.name?.[0]?.toUpperCase() || userData.email[0].toUpperCase(),
      };
      setUser(user);
      localStorage.setItem("smartspend_user", JSON.stringify(user));
      setLoading(false);
      return { success: true };
    } catch (error) {
      setLoading(false);
      return { success: false, error: error.detail || "Invalid credentials" };
    }
  }, []);

  const logout = useCallback(async () => {
    try {
      await authService.logout();
    } catch (error) {
      console.error("Logout error:", error);
    }
    setUser(null);
    localStorage.removeItem("smartspend_user");
    localStorage.removeItem("smartspend_token");
  }, []);

  return (
    <AuthContext.Provider value={{ user, loading, login, logout, initializing }}>
      {initializing ? (
        <div className="min-h-screen bg-[#0A0A0F] flex items-center justify-center">
          <div className="text-[#C8F135] text-lg">Loading...</div>
        </div>
      ) : (
        children
      )}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
};
