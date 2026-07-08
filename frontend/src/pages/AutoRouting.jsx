import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { getDrivers, generateAutoRoutes } from "../api/api";
import { useNavigate } from "react-router-dom";
import { toast } from "react-toastify";
import "./Route.css";
import BackButton from "../components/BackButton";

export default function AutoRouting() {
  const queryClient = useQueryClient();
  const navigate = useNavigate();
  const [deliveries, setDeliveries] = useState([
    { address: "", contact_name: "", package_description: "", priority: 3 }
  ]);
  const [selectedDrivers, setSelectedDrivers] = useState(new Set());

  const { data: drivers = [], isLoading: isLoadingDrivers } = useQuery({
    queryKey: ["drivers"],
    queryFn: async () => {
      const res = await getDrivers();
      return res.data;
    },
  });

  const { mutate: handleGenerate, isPending } = useMutation({
    mutationFn: async () => {
      const validDeliveries = deliveries.filter(d => d.address.trim() !== "");
      if (validDeliveries.length === 0) throw new Error("Please add at least one delivery with an address");
      if (selectedDrivers.size === 0) throw new Error("Please select at least one driver");

      const res = await generateAutoRoutes({
        deliveries: validDeliveries,
        driver_ids: Array.from(selectedDrivers)
      });
      return res.data;
    },
    onSuccess: (data) => {
      toast.success(`Successfully generated ${data.routes?.length || 0} routes!`);
      queryClient.invalidateQueries({ queryKey: ["routes"] });
      navigate("/routes");
    },
    onError: (err) => {
      toast.error(err.response?.data?.message || err.message || "Failed to generate auto routes");
    }
  });

  const toggleDriver = (id) => {
    const newSelected = new Set(selectedDrivers);
    if (newSelected.has(id)) {
      newSelected.delete(id);
    } else {
      newSelected.add(id);
    }
    setSelectedDrivers(newSelected);
  };

  const addDeliveryRow = () => {
    setDeliveries([...deliveries, { address: "", contact_name: "", package_description: "", priority: 3 }]);
  };

  const updateDelivery = (index, field, value) => {
    const newDeliveries = [...deliveries];
    newDeliveries[index][field] = value;
    setDeliveries(newDeliveries);
  };

  const removeDelivery = (index) => {
    const newDeliveries = deliveries.filter((_, i) => i !== index);
    setDeliveries(newDeliveries);
  };

  return (
    <div className="page-container">
      <div className="page-header">
        <div>
          <BackButton />
          <h1 className="page-title" style={{ marginTop: "8px" }}>Auto Routing</h1>
          <p className="page-subtitle text-muted">Automatically cluster and assign deliveries to drivers using AI and real-time distances.</p>
        </div>
        <button 
          className="btn btn-primary" 
          onClick={() => handleGenerate()}
          disabled={isPending || selectedDrivers.size === 0 || deliveries.filter(d => d.address.trim()).length === 0}
        >
          {isPending ? "Generating..." : "Generate Routes"}
        </button>
      </div>

      <div className="auto-routing-grid" style={{ display: 'grid', gridTemplateColumns: '1fr 350px', gap: '2rem' }}>
        
        {/* Deliveries Form */}
        <div className="card" style={{ padding: "24px" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "20px" }}>
            <h2 className="card-title" style={{ margin: 0 }}>Delivery Stops</h2>
            <button className="btn btn-secondary" onClick={addDeliveryRow}>+ Add Stop</button>
          </div>
          
          <div className="deliveries-list" style={{ display: "flex", flexDirection: "column", gap: "16px" }}>
            {deliveries.map((delivery, index) => (
              <div key={index} style={{
                display: "grid", gridTemplateColumns: "2fr 1fr 1.5fr 100px auto", gap: "12px",
                alignItems: "center", padding: "16px", background: "#f8fafc", borderRadius: "8px",
                border: "1px solid #e2e8f0"
              }}>
                <div>
                  <label style={{ fontSize: "12px", fontWeight: "bold", color: "#64748b" }}>Address *</label>
                  <input className="field-box" 
                    value={delivery.address} onChange={e => updateDelivery(index, "address", e.target.value)}
                    placeholder="123 Main St, City" />
                </div>
                <div>
                  <label style={{ fontSize: "12px", fontWeight: "bold", color: "#64748b" }}>Contact Name</label>
                  <input className="field-box" 
                    value={delivery.contact_name} onChange={e => updateDelivery(index, "contact_name", e.target.value)}
                    placeholder="John Doe" />
                </div>
                <div>
                  <label style={{ fontSize: "12px", fontWeight: "bold", color: "#64748b" }}>Package Info</label>
                  <input className="field-box" 
                    value={delivery.package_description} onChange={e => updateDelivery(index, "package_description", e.target.value)}
                    placeholder="Small box" />
                </div>
                <div>
                  <label style={{ fontSize: "12px", fontWeight: "bold", color: "#64748b" }}>Priority</label>
                  <select className="field-box" 
                    value={delivery.priority} onChange={e => updateDelivery(index, "priority", parseInt(e.target.value))}>
                    <option value={1}>1 - Low</option>
                    <option value={2}>2</option>
                    <option value={3}>3 - Med</option>
                    <option value={4}>4</option>
                    <option value={5}>5 - High</option>
                  </select>
                </div>
                {deliveries.length > 1 && (
                  <button onClick={() => removeDelivery(index)} style={{
                    background: "transparent", border: "none", color: "#ef4444", cursor: "pointer",
                    fontSize: "20px", marginTop: "16px"
                  }} title="Remove Stop">&times;</button>
                )}
              </div>
            ))}
          </div>
        </div>

        {/* Drivers Sidebar */}
        <div className="card" style={{ padding: "24px", height: "fit-content" }}>
          <h2 className="card-title" style={{ marginBottom: "8px" }}>Available Drivers</h2>
          <p className="text-muted" style={{ marginBottom: "20px", fontSize: "14px" }}>
            Select drivers to distribute these deliveries.
          </p>
          
          {isLoadingDrivers ? (
            <p>Loading drivers...</p>
          ) : (
            <div className="driver-list" style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
              {drivers.filter(d => d.availability_status === 'available').map(driver => (
                <div key={driver.id} className="driver-item" style={{
                  display: 'flex', alignItems: 'center', padding: '14px 16px',
                  border: selectedDrivers.has(driver.id) ? '2px solid var(--primary)' : '1px solid #e2e8f0',
                  borderRadius: 'var(--radius)', cursor: 'pointer',
                  background: selectedDrivers.has(driver.id) ? 'var(--primary-light)' : '#fff',
                  transition: 'all 0.2s ease',
                  boxShadow: selectedDrivers.has(driver.id) ? '0 2px 8px rgba(6,182,212,0.15)' : 'none'
                }} onClick={() => toggleDriver(driver.id)}>
                  <input 
                    type="checkbox" 
                    checked={selectedDrivers.has(driver.id)}
                    onChange={() => {}} // handled by div click
                    style={{ marginRight: '14px', transform: 'scale(1.3)', accentColor: 'var(--primary)' }}
                  />
                  <div style={{ flex: 1, minWidth: 0 }}>
                    <div style={{ fontWeight: '700', color: '#0f172a', fontSize: '0.95rem' }}>{driver.full_name}</div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '6px', marginTop: '4px' }}>
                      <span style={{
                        display: 'inline-block', width: '8px', height: '8px',
                        borderRadius: '50%', background: '#10b981', flexShrink: 0
                      }}></span>
                      <span style={{ fontSize: '12px', color: '#10b981', fontWeight: '600' }}>Available</span>
                    </div>
                    {driver.current_lat && driver.current_lng && (
                      <div style={{
                        fontSize: '11px', color: '#64748b', marginTop: '4px',
                        display: 'flex', alignItems: 'center', gap: '4px'
                      }}>
                        <span>📍</span>
                        <span>{Number(driver.current_lat).toFixed(4)}, {Number(driver.current_lng).toFixed(4)}</span>
                      </div>
                    )}
                  </div>
                  {selectedDrivers.has(driver.id) && (
                    <span style={{
                      background: 'var(--primary)', color: '#fff', fontSize: '11px',
                      fontWeight: '700', padding: '2px 8px', borderRadius: '6px', flexShrink: 0
                    }}>Selected</span>
                  )}
                </div>
              ))}
              {drivers.filter(d => d.availability_status === 'available').length === 0 && (
                <div style={{ padding: "20px", background: "#f8fafc", borderRadius: "var(--radius)", textAlign: "center", color: "#64748b", border: "1px dashed #cbd5e1" }}>
                  <div style={{ fontSize: '1.5rem', marginBottom: '8px' }}>🚫</div>
                  No available drivers found. All drivers may be on route or unavailable.
                </div>
              )}
            </div>
          )}
        </div>

      </div>
    </div>
  );
}
