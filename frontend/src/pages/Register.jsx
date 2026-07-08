import { useNavigate } from "react-router-dom";
import { useMutation } from "@tanstack/react-query";

import RegisterForm from "../components/RegisterForm";
import { registerUser } from "../api/api";
import "./LoginRegister.css";

export default function Register() {
  const navigate = useNavigate();

  const registerMutation = useMutation({
    mutationFn: registerUser,

    onSuccess: () => {
      alert("Registration successful! Please login.");
      navigate("/login");
    },

    onError: (error) => {
      alert(
        error?.response?.data?.error ||
        error?.response?.data?.message ||
        "Registration failed"
      );
    },
  });

  const handleRegister = (formData) => {
    registerMutation.mutate(formData);
  };

  return (
    <div className="auth-container">
      <div className="auth-card">
        <h1 className="auth-title">Create Account</h1>

        <RegisterForm
          onSubmit={handleRegister}
          isLoading={registerMutation.isPending}
        />

        <div className="auth-toggle">
          Already have an account?
          <button className="auth-toggle-btn" onClick={() => navigate("/login")}>
            Login
          </button>
        </div>
      </div>
    </div>
  );
}