import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { getDashboardStats } from "../api/api";

export default function Dashboard() {
  const navigate = useNavigate();
  const { profile } = useAuth();
  const [stats, setStats] = useState(null);
  const [loadingStats, setLoadingStats] = useState(false);

  useEffect(() => {
    if (profile?.role === "admin") {
      setLoadingStats(true);
      getDashboardStats()
        .then((res) => setStats(res.data))
        .catch((err) => console.error("Failed to load dashboard stats", err))
        .finally(() => setLoadingStats(false));
    }
  }, [profile]);

  if (!profile) {
    return <h2>Loading Dashboard...</h2>;
  }

  return (
    <div className="page-container" style={{ padding: "24px" }}>
      <div className="page-header" style={{ marginBottom: "32px" }}>
        <div>
          <h1 style={{ fontSize: "2rem", color: "var(--text-main)", fontWeight: "bold" }}>Dashboard</h1>
          <p style={{ color: "var(--text-muted)", marginTop: "4px" }}>
            Welcome back, <strong>{profile.full_name}</strong>. Here is your operational overview.
          </p>
        </div>
      </div>

      {profile.role === "admin" && (
        <>
          {loadingStats ? (
            <p style={{ color: "var(--text-muted)" }}>Loading latest statistics...</p>
          ) : stats ? (
            <div style={{ display: "flex", flexDirection: "column", gap: "32px" }}>
              {/* Row 1: Route KPIs */}
              <div>
                <h2 style={{ fontSize: "1.2rem", marginBottom: "16px", color: "var(--text-main)" }}>Route KPIs</h2>
                <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))", gap: "24px" }}>
                  <StatCard title="Planned Routes" value={stats.kpis.planned_routes} color="#3b82f6" />
                  <StatCard title="In Progress Routes" value={stats.kpis.active_routes} color="#f59e0b" />
                  <StatCard title="Completed Routes" value={stats.kpis.completed_routes} color="#10b981" />
                  <StatCard title="Failed Deliveries" value={stats.kpis.failed_deliveries} color="#ef4444" />
                </div>
              </div>

              {/* Row 2: Driver KPIs */}
              <div>
                <h2 style={{ fontSize: "1.2rem", marginBottom: "16px", color: "var(--text-main)" }}>Driver KPIs</h2>
                <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))", gap: "24px" }}>
                  <StatCard title="Available Drivers" value={stats.kpis.available_drivers} color="#10b981" />
                  <StatCard title="On Route Drivers" value={stats.kpis.on_route_drivers} color="#f59e0b" />
                  <StatCard title="Pending Stops" value={stats.kpis.pending_stops} color="#3b82f6" />
                  <StatCard title="Delivery Success Rate" value={`${stats.kpis.success_rate}%`} color={stats.kpis.success_rate > 80 ? "#10b981" : "#f59e0b"} />
                </div>
              </div>

              {/* Row 3: Operational Panels */}
              <div>
                <h2 style={{ fontSize: "1.2rem", marginBottom: "16px", color: "var(--text-main)" }}>Operational Panels</h2>
                <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(300px, 1fr))", gap: "24px" }}>
                  
                  {/* Panel 1: Active Routes */}
                  <div className="card" style={{ margin: 0 }}>
                    <h3 style={{ fontSize: "1.1rem", marginBottom: "16px", borderBottom: "1px solid #eee", paddingBottom: "8px" }}>
                      🚚 Active Routes
                    </h3>
                    <div style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
                      {stats.panels.active_routes?.length > 0 ? stats.panels.active_routes.map(r => (
                        <div key={r.id} style={{ display: "flex", justifyContent: "space-between" }}>
                          <span>Route #{r.id}</span>
                          <span style={{ color: "var(--text-muted)", fontSize: "0.9rem" }}>{r.driver}</span>
                        </div>
                      )) : <p style={{ color: "var(--text-muted)", fontSize: "0.9rem" }}>No active routes</p>}
                    </div>
                  </div>

                  {/* Panel 2: Failed Delivery Queue */}
                  <div className="card" style={{ margin: 0 }}>
                    <h3 style={{ fontSize: "1.1rem", marginBottom: "16px", borderBottom: "1px solid #eee", paddingBottom: "8px" }}>
                      ⚠ Failed Delivery Queue
                    </h3>
                    <div style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
                      {stats.panels.failed_queue?.length > 0 ? stats.panels.failed_queue.map(s => (
                        <div key={s.id} style={{ display: "flex", flexDirection: "column" }}>
                          <span style={{ fontSize: "0.95rem" }}>{s.address}</span>
                          <span style={{ color: "var(--danger)", fontSize: "0.85rem" }}>Stop #{s.id}</span>
                        </div>
                      )) : <p style={{ color: "var(--text-muted)", fontSize: "0.9rem" }}>No failed deliveries</p>}
                    </div>
                  </div>

                  {/* Panel 3: Driver Status */}
                  <div className="card" style={{ margin: 0 }}>
                    <h3 style={{ fontSize: "1.1rem", marginBottom: "16px", borderBottom: "1px solid #eee", paddingBottom: "8px" }}>
                      👨‍✈️ Driver Status
                    </h3>
                    <div style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
                      {stats.panels.driver_status?.length > 0 ? stats.panels.driver_status.map(d => (
                        <div key={d.id} style={{ display: "flex", justifyContent: "space-between" }}>
                          <span>{d.name}</span>
                          <span style={{ 
                            fontSize: "0.85rem", 
                            color: d.status === 'on_route' ? "#f59e0b" : d.status === 'available' ? "#10b981" : "#64748b" 
                          }}>
                            {d.status.replace("_", " ").toUpperCase()}
                          </span>
                        </div>
                      )) : <p style={{ color: "var(--text-muted)", fontSize: "0.9rem" }}>No drivers</p>}
                    </div>
                  </div>

                  {/* Panel 4: Recent Deliveries */}
                  <div className="card" style={{ margin: 0 }}>
                    <h3 style={{ fontSize: "1.1rem", marginBottom: "16px", borderBottom: "1px solid #eee", paddingBottom: "8px" }}>
                      📦 Recent Deliveries
                    </h3>
                    <div style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
                      {stats.panels.recent_deliveries?.length > 0 ? stats.panels.recent_deliveries.map(s => (
                        <div key={s.id} style={{ display: "flex", flexDirection: "column" }}>
                          <span style={{ fontSize: "0.95rem", whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>{s.address}</span>
                          <span style={{ color: "var(--text-muted)", fontSize: "0.85rem" }}>by {s.driver}</span>
                        </div>
                      )) : <p style={{ color: "var(--text-muted)", fontSize: "0.9rem" }}>No recent deliveries</p>}
                    </div>
                  </div>

                </div>
              </div>

            </div>
          ) : (
            <p style={{ color: "var(--danger)" }}>Failed to load dashboard statistics.</p>
          )}
        </>
      )}

      {profile.role === "driver" && (
        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(auto-fit, minmax(300px, 1fr))",
            gap: "24px",
            marginBottom: "32px",
          }}
        >
          {/* Quick action: View my routes */}
          <div
            className="card"
            style={{
              display: "flex",
              flexDirection: "column",
              justifyContent: "space-between",
              height: "200px",
              margin: 0,
            }}
          >
            <div>
              <h3 style={{ fontSize: "1.2rem", fontWeight: 700, marginBottom: "8px", color: "var(--primary-dark)" }}>
                My Routes
              </h3>
              <p style={{ color: "var(--text-muted)", fontSize: "0.95rem" }}>
                Access and manage your assigned delivery routes.
              </p>
            </div>
            <button
              className="btn btn-primary"
              style={{ width: "100%", marginTop: "16px" }}
              onClick={() => navigate("/routes")}
            >
              View My Routes
            </button>
          </div>

          {/* Driver Availability Toggle */}
          <DriverAvailabilityCard />

        </div>
      )}
    </div>
  );
}

function DriverAvailabilityCard() {
  const [status, setStatus] = useState("available"); // Default fallback
  const [loading, setLoading] = useState(false);
  const { profile, refreshProfile } = useAuth();

  useEffect(() => {
    if (profile?.availability_status) {
      setStatus(profile.availability_status);
    }
  }, [profile]);

  const handleUpdate = async (newStatus) => {
    setLoading(true);
    try {
      const { updateAvailability } = await import("../api/api");
      await updateAvailability({ availability_status: newStatus });
      setStatus(newStatus);
      await refreshProfile();
    } catch (err) {
      console.error("Failed to update availability", err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div
      className="card"
      style={{
        display: "flex",
        flexDirection: "column",
        justifyContent: "space-between",
        height: "200px",
        margin: 0,
      }}
    >
      <div>
        <h3 style={{ fontSize: "1.2rem", fontWeight: 700, marginBottom: "8px", color: "var(--primary-dark)" }}>
          My Availability
        </h3>
        <p style={{ color: "var(--text-muted)", fontSize: "0.95rem" }}>
          Set your current status so dispatch knows if you're ready for new routes.
        </p>
      </div>
      <div style={{ marginTop: "16px" }}>
        <select
          className="field-box"
          value={status}
          onChange={(e) => handleUpdate(e.target.value)}
          disabled={loading || status === "on_route"}
          style={{ width: "100%", padding: "12px", cursor: "pointer" }}
        >
          <option value="available">🟢 Available</option>
          <option value="unavailable">🔴 Unavailable</option>
          <option value="on_route" disabled>🔵 On Route</option>
        </select>
        {status === "on_route" && (
          <p style={{ fontSize: "0.8rem", color: "var(--text-muted)", marginTop: "8px" }}>
            Status locked while actively on a route.
          </p>
        )}
      </div>
    </div>
  );
}

// Reusable Stat Card Component
function StatCard({ title, value, color = "var(--primary-dark)" }) {
  return (
    <div
      className="card"
      style={{
        margin: 0,
        padding: "20px",
        display: "flex",
        flexDirection: "column",
        justifyContent: "center",
        alignItems: "flex-start",
        borderLeft: `4px solid ${color}`,
      }}
    >
      <div style={{ fontSize: "0.85rem", color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "0.5px", marginBottom: "8px", fontWeight: "600" }}>
        {title}
      </div>
      <div style={{ fontSize: "2rem", fontWeight: "bold", color: "var(--text-main)" }}>{value}</div>
    </div>
  );
}