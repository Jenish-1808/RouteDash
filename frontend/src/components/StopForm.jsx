import { useForm } from "react-hook-form";
import { useEffect } from "react";
import { toast } from "react-toastify";

export default function StopForm({ routeId, onSubmit, isLoading, defaultValues, buttonText, isLocked }) {
  const { register, handleSubmit, reset } = useForm({
    defaultValues: defaultValues || { priority: 3, address: "", contact_name: "", package_id: "", package_description: "" },
  });

  useEffect(() => {
    if (defaultValues) {
      reset(defaultValues);
    }
  }, [defaultValues, reset]);

  const submitHandler = (data) => {
    onSubmit({ ...data, route_id: routeId });
    if (!defaultValues) {
      reset();
    }
  };

  const onError = (errors) => {
    if (errors.address) {
      toast.error(errors.address.message);
    }
  };

  return (
    <form onSubmit={handleSubmit(submitHandler, onError)} className="stop-form">
      <div className="form-group">
        <label>Address <span className="required-mark">*</span></label>
        <div className="field-box">
          <input 
            placeholder="Enter address" 
            disabled={isLocked}
            {...register("address", { 
              required: "Address is required",
              validate: (value) => value.trim() !== "" || "Address cannot be empty or just spaces"
            })} 
          />
        </div>
      </div>

      <div className="form-group">
        <label>Contact Name</label>
        <div className="field-box">
          <input 
            placeholder="Enter contact name" 
            {...register("contact_name", {
              setValueAs: v => v?.trim()
            })} 
          />
        </div>
      </div>

      <div className="form-group">
        <label>Package ID</label>
        <div className="field-box">
          <input
            placeholder="Enter package ID"
            {...register("package_id", {
              setValueAs: v => v?.trim()
            })}
          />
        </div>
      </div>

      <div className="form-group">
        <label>Package Description</label>
        <div className="field-box">
          <input 
            placeholder="Enter package description" 
            {...register("package_description", {
              setValueAs: v => v?.trim()
            })} 
          />
        </div>
      </div>

      <div className="form-group">
        <label>Priority (1-5)</label>
        <div className="field-box">
          <input 
            type="number" 
            min="1" 
            max="5" 
            disabled={isLocked}
            {...register("priority", { valueAsNumber: true })} 
          />
        </div>
      </div>

      <button className="btn btn-primary" type="submit" disabled={isLoading}>
        {isLoading ? "Saving..." : buttonText || "Add Stop"}
      </button>
    </form>
  );
}