import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { getWarehouses, createWarehouse, updateWarehouse, deleteWarehouse } from "../api/api";
import { toast } from "react-toastify";
import BackButton from "../components/BackButton";

export default function Warehouses() {
  const queryClient = useQueryClient();
  const [name, setName] = useState("");
  const [address, setAddress] = useState("");
  const [editingId, setEditingId] = useState(null);

  const { data: warehouses, isLoading } = useQuery({
    queryKey: ["warehouses"],
    queryFn: async () => (await getWarehouses()).data,
  });

  const createMutation = useMutation({
    mutationFn: createWarehouse,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["warehouses"] });
      toast.success("Warehouse created successfully");
      resetForm();
    },
    onError: (err) => toast.error(err.response?.data?.message || "Failed to create warehouse"),
  });

  const updateMutation = useMutation({
    mutationFn: ({ id, data }) => updateWarehouse(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["warehouses"] });
      toast.success("Warehouse updated successfully");
      resetForm();
    },
    onError: (err) => toast.error(err.response?.data?.message || "Failed to update warehouse"),
  });

  const resetForm = () => {
    setName("");
    setAddress("");
    setEditingId(null);
  };

  const handleEditClick = (w) => {
    setEditingId(w.id);
    setName(w.name);
    setAddress(w.address);
  };

  const deleteMutation = useMutation({
    mutationFn: deleteWarehouse,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["warehouses"] });
      toast.success("Warehouse deleted successfully");
    },
    onError: () => toast.error("Failed to delete warehouse"),
  });

  const handleSubmit = (e) => {
    e.preventDefault();
    const trimmedName = name.trim();
    const trimmedAddress = address.trim();

    if (!trimmedName || !trimmedAddress) {
      toast.error("Fields cannot be empty or just spaces");
      return;
    }

    if (editingId) {
      updateMutation.mutate({ id: editingId, data: { name: trimmedName, address: trimmedAddress } });
    } else {
      createMutation.mutate({ name: trimmedName, address: trimmedAddress });
    }
  };

  if (isLoading) return <h2>Loading Warehouses...</h2>;

  return (
    <div className="page-container">
      <div className="page-header">
        <div>
          <BackButton />
          <h1 style={{ marginTop: "8px" }}>Warehouses</h1>
        </div>
      </div>

      <div className="card" style={{ marginBottom: "2rem" }}>
        <h2>{editingId ? "Edit Warehouse" : "Add New Warehouse"}</h2>
        <form onSubmit={handleSubmit} style={{ display: "flex", gap: "1rem", alignItems: "flex-end" }}>
          <div className="form-group" style={{ flex: 1, marginBottom: 0 }}>
            <label>Name</label>
            <input className="field-box" value={name} onChange={e => setName(e.target.value)} required placeholder="e.g. Central Hub" />
          </div>
          <div className="form-group" style={{ flex: 2, marginBottom: 0 }}>
            <label>Address</label>
            <input className="field-box" value={address} onChange={e => setAddress(e.target.value)} required placeholder="e.g. 123 Logistics Way, City" />
          </div>
          <button className="btn btn-primary" type="submit" disabled={createMutation.isPending || updateMutation.isPending}>
            {createMutation.isPending || updateMutation.isPending ? "Saving..." : (editingId ? "Save Changes" : "Add Warehouse")}
          </button>
          {editingId && (
            <button className="btn btn-secondary" type="button" onClick={resetForm}>
              Cancel
            </button>
          )}
        </form>
      </div>

      <div className="table-container">
        <table>
          <thead>
            <tr>
              <th>ID</th>
              <th>Name</th>
              <th>Address</th>
              <th>Coordinates</th>
              <th style={{ textAlign: "center" }}>Actions</th>
            </tr>
          </thead>
          <tbody>
            {warehouses?.length === 0 ? (
              <tr>
                <td colSpan="5" style={{ textAlign: "center", color: "#64748b" }}>
                  No warehouses found. Create one above.
                </td>
              </tr>
            ) : (
              warehouses?.map(w => (
                <tr key={w.id}>
                  <td>{w.id}</td>
                  <td><strong>{w.name}</strong></td>
                  <td>{w.address}</td>
                  <td>{w.lat.toFixed(4)}, {w.lng.toFixed(4)}</td>
                  <td style={{ textAlign: "center" }}>
                    <div style={{ display: "inline-flex", gap: "8px", justifyContent: "center" }}>
                      <button className="action-btn action-btn-edit" onClick={() => handleEditClick(w)}>
                        Edit
                      </button>
                      <button className="action-btn action-btn-delete" onClick={() => { if(window.confirm("Delete warehouse?")) deleteMutation.mutate(w.id); }}>
                        Delete
                      </button>
                    </div>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
