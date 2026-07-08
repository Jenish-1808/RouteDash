
import { useForm } from "react-hook-form";

export default function RegisterForm({ onSubmit, isLoading }) {
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm();

  return (
    <form className="auth-form" onSubmit={handleSubmit(onSubmit)}>
      <div className="form-group">
        <label>Full Name <span className="required-mark">*</span></label>
        <div className="field-box">
          <input
            type="text"
            placeholder="Enter full name"
            className={errors.full_name ? "input-error" : ""}
            {...register("full_name", {
              required: "Full name is required",
              validate: (value) => value.trim() !== "" || "Full name cannot be empty or just spaces"
            })}
          />
        </div>
        {errors.full_name && (
          <span className="error-text">{errors.full_name.message}</span>
        )}
      </div>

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
        <label>Role <span className="required-mark">*</span></label>
        <div className="field-box">
          <select
            className={errors.role ? "input-error" : ""}
            {...register("role", {
              required: "Role is required",
            })}
          >
            <option value="">Select Role</option>
            <option value="admin">Admin</option>
            <option value="driver">Driver</option>
          </select>
        </div>
        {errors.role && (
          <span className="error-text">{errors.role.message}</span>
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
              minLength: {
                value: 6,
                message: "Password must be at least 6 characters",
              },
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
          {isLoading ? "Creating..." : "Register"}
        </button>
      </div>
    </form>
  );
}