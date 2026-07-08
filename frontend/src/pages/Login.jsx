import { useNavigate } from "react-router-dom";
import { useMutation } from "@tanstack/react-query";

import LoginForm from "../components/LoginForm";
import { getProfile, loginUser } from "../api/api";
import { setTokens } from "../utils/token";
import { useAuth } from "../context/AuthContext";
import "./LoginRegister.css";

export default function Login() {
  const navigate = useNavigate();
  const { login } = useAuth();

  const loginMutation = useMutation({
    mutationFn: loginUser,

    onSuccess: async (response) => {
      const data = response.data;

      setTokens(
        data.access,
        data.refresh
      );

      const profileResponse = await getProfile();
      login(profileResponse.data);
      navigate("/dashboard");
    },

    onError: (error) => {
      console.error(error);

      alert(
        error?.response?.data?.error ||
        error?.response?.data?.message ||
        "Login failed"
      );
    },
  });

  const handleLogin = (formData) => {
    loginMutation.mutate(formData);
  };

  return (
    <div className="auth-container">
      <div className="auth-card">
        <h1 className="auth-title">RouteDash Login</h1>

        <LoginForm
          onSubmit={handleLogin}
          isLoading={loginMutation.isPending}
        />

        <div className="auth-toggle">
          Don't have an account?
          <button className="auth-toggle-btn" onClick={() => navigate("/register")}>
            Register
          </button>
        </div>
      </div>
    </div>
  );
}