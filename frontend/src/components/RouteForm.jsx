import { useForm } from "react-hook-form";

export default function RouteForm({ drivers, defaultValues, onSubmit, isLoading, buttonText }) {
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm({ defaultValues });

  return (
    <form onSubmit={handleSubmit((data) => onSubmit({...data, driver_id: data.driver_id || null}))} className="route-form" style={{ maxWidth: "500px" }}>
      <div className="form-group">
        <label>Driver <span className="text-muted">(Optional for Smart Assignment)</span></label>
        <div className="field-box">
          <select {...register("driver_id")}>
            <option value="">Select Driver later</option>
            {drivers?.map((driver) => (
              <option key={driver.id} value={driver.id}>
                {driver.full_name} {driver.availability_status ? `(${driver.availability_status})` : ''}
              </option>
            ))}
          </select>
        </div>
      </div>

      <div className="form-group">
        <label>Date <span className="required-mark">*</span></label>
        <div className="field-box">
          <input type="date" {...register("date", { required: "Date is required" })} />
        </div>
        {errors.date && <p className="error-text">{errors.date.message}</p>}
      </div>

      <button className="btn btn-primary" type="submit" disabled={isLoading} style={{ marginTop: "10px" }}>
        {isLoading ? "Saving..." : buttonText}
      </button>
    </form>
  );
}