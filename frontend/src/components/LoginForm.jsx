import { useForm } from "react-hook-form";

export default function LoginForm({ onSubmit, isLoading }) {
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm();

  return (
    <form className="auth-form" onSubmit={handleSubmit(onSubmit)}>
      <div className="form-group">
        <label>Email <span className="required-mark">*</span></label>
        <div className="field-box">
          <input
            type="email"
            placeholder="Enter email"
            className={errors.email ? "input-error" : ""}
            {...register("email", {
              required: "Email is required",
            })}
          />
        </div>
        {errors.email && (
          <span className="error-text">{errors.email.message}</span>
        )}
      </div>

      <div className="form-group">
        <label>Password <span className="required-mark">*</span></label>
        <div className="field-box">
          <input
            type="password"
            placeholder="Enter password"
            className={errors.password ? "input-error" : ""}
            {...register("password", {
              required: "Password is required",
            })}
          />
        </div>
        {errors.password && (
          <span className="error-text">{errors.password.message}</span>
        )}
      </div>

      <div className="form-actions">
        <button
          className="btn btn-primary"
          type="submit"
          disabled={isLoading}
          style={{ width: "100%" }}
        >
          {isLoading ? "Logging in..." : "Login"}
        </button>
      </div>
    </form>
  );
}