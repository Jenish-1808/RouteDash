import { createContext, useContext, useState, useEffect } from "react";
import { getAccessToken, removeTokens } from "../utils/token";
import { getProfile } from "../api/api";

const AuthContext = createContext();

export const AuthProvider = ({ children }) => {
  const [isLoggedIn, setIsLoggedIn] = useState(!!getAccessToken());
  const [profile, setProfile] = useState(null);

  useEffect(() => {
    const initializeAuth = async () => {
      const token = getAccessToken();

      if (!token) {
        return;
      }

      try {
        const response = await getProfile();
        setProfile(response.data);
        setIsLoggedIn(true);
      } catch {
        removeTokens();
        setProfile(null);
        setIsLoggedIn(false);
      }
    };

    initializeAuth();
  }, []);

  const login = (userData) => {
    setIsLoggedIn(true);
    setProfile(userData);
  };

  const logout = () => {
    removeTokens();
    setIsLoggedIn(false);
    setProfile(null);
  };

  const refreshProfile = async () => {
    const response = await getProfile();
    setProfile(response.data);
    return response.data;
  };

  return (
    <AuthContext.Provider value={{ isLoggedIn, profile, login, logout, refreshProfile }}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => useContext(AuthContext);