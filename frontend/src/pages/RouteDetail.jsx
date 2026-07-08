import { useParams, Link } from "react-router-dom";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import {simulateDriverMovement,getLiveStatus,updateRouteStatus,updateStopStatus,getMyRoutes,getSmartDriverRecommendations,assignDriver,getWarehouses,} from "../api/api";
import BackButton from "../components/BackButton";
import { toast } from "react-toastify";
import { useAuth } from "../context/AuthContext";
import MapView from "../components/MapView";
import { useEffect, useState } from "react";
import "./RouteDetail.css";

const FACTORS = [
  { label: "📍 Proximity", weight: "40%", color: "#3b82f6" },
  { label: "📦 Workload", weight: "25%", color: "#f59e0b" },
  { label: "🛣️ Active Routes", weight: "15%", color: "#8b5cf6" },
  { label: "✅ Completion Rate", weight: "10%", color: "#10b981" },
  { label: "🏭 Warehouse", weight: "10%", color: "#06b6d4" },
];

const STATUS_STYLES = {
  completed: { bg: "#d1fae5", text: "#10b981" },
  failed: { bg: "#fee2e2", text: "#ef4444" },
  pending: { bg: "#fef3c7", text: "#f59e0b" },
};

const FAILURE_REASONS = [
  "Customer Not Available",
  "Incorrect Address",
  "Customer Refused",
  "Payment Issue",
  "Other",
];

function completionBadgeClass(rate) {
  if (rate >= 80) return "completion-badge completion-badge--high";
  if (rate >= 50) return "completion-badge completion-badge--medium";
  return "completion-badge completion-badge--low";
}

export default function RouteDetail() {
  const { routeId } = useParams();
  const { profile } = useAuth();
  const [failureReason, setFailureReason] = useState("Other");
  const queryClient = useQueryClient();

  const { data: myRoutes } = useQuery({
    queryKey: ["my-routes"],
    queryFn: async () => (await getMyRoutes()).data,
    enabled: profile?.role === "driver",
  });

  const hasActiveRoute = (myRoutes?.routes || []).some(
    (r) => r.status === "in_progress" && Number(r.id) !== Number(routeId)
  );

  const { data: live, isLoading, isError } = useQuery({
    queryKey: ["live-status", routeId],
    queryFn: async () => (await getLiveStatus(routeId)).data,
    refetchOnWindowFocus: false,
    staleTime: 0,
  });

  const route = live?.route;
  const stops = live?.stops || [];
  const driverLocation = live?.driver;
  const activeStop = live?.active_stop;

  const { data: smartDrivers } = useQuery({
    queryKey: ["smart-drivers", routeId],
    queryFn: async () => (await getSmartDriverRecommendations(routeId)).data,
    enabled: !route?.driver_id && !!stops?.length && profile?.role === "admin",
  });

  const { data: warehouses } = useQuery({
    queryKey: ["warehouses"],
    queryFn: async () => (await getWarehouses()).data,
  });

  const assignMutation = useMutation({
    mutationFn: ({ driver_id }) => assignDriver(routeId, { driver_id }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["live-status", routeId] });
      queryClient.invalidateQueries({ queryKey: ["routes"] });
      toast.success("Driver assigned successfully!");
    },
    onError: () => toast.error("Failed to assign driver"),
  });

  const statusMutation = useMutation({
    mutationFn: ({ routeId, data }) => updateRouteStatus(routeId, data),
    onSuccess: (response) => {
      queryClient.invalidateQueries({ queryKey: ["live-status", routeId] });
      queryClient.invalidateQueries({ queryKey: ["routes"] });

      if (response.data?.reached_stop) {
        toast.info("Stop Reached — confirm delivery to continue");
      } else {
        toast.success("Route started — simulation ready");
      }
    },
    onError: (error) => {
      toast.error(error.response?.data?.message || "Failed to update route status");
    },
  });

  const handleStatusChange = (status) => {
    statusMutation.mutate({ routeId, data: { status } });
  };

  const stopStatusMutation = useMutation({
    mutationFn: ({ stopId, data }) => updateStopStatus(stopId, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["live-status", routeId] });
      queryClient.invalidateQueries({ queryKey: ["routes"] });
      toast.success("Stop updated — simulation resumed");
    },
    onError: (error) => {
      toast.error(error.response?.data?.message || "Failed to update stop status");
    },
  });

  const handleStopStatusChange = (stopId, status) => {
    stopStatusMutation.mutate({
      stopId,
      data: { status, failure_reason: status === "failed" ? failureReason : undefined },
    });
  };

  const isInProgress = route?.status === "in_progress";
  const routeGeometry = live?.remaining_geometry?.map(([lng, lat]) => [lat, lng]) || [];
  const mapMarkers = stops || [];

  const simulationMutation = useMutation({
    mutationFn: () => simulateDriverMovement(routeId),
    onSuccess: (response) => {
      if (response.data.lat && response.data.lng) {
        queryClient.setQueryData(["live-status", routeId], (old) => {
          if (!old) return old;
          return {
            ...old,
            driver: {
              ...old.driver,
              lat: response.data.lat,
              lng: response.data.lng,
            },
            current_index: response.data.current_index,
            remaining_geometry: old.remaining_geometry
              ? old.remaining_geometry.slice(1)
              : old.remaining_geometry,
          };
        });
      }

      if (response.data.reached_stop) {
        toast.info("Stop Reached — confirm delivery to continue", {
          toastId: `stop-reached-${response.data.stop_id}`,
        });

        const currentData = queryClient.getQueryData(["live-status", routeId]);
        if (!currentData?.active_stop || currentData.active_stop.id !== response.data.stop_id) {
          if (!queryClient.isFetching({ queryKey: ["live-status", routeId] })) {
            queryClient.invalidateQueries({ queryKey: ["live-status", routeId] });
          }
        }
      }

      if (response.data.completed) {
        toast.success(response.data.message || "Route completed!");
        queryClient.invalidateQueries({ queryKey: ["live-status", routeId] });
        queryClient.invalidateQueries({ queryKey: ["routes"] });
      }
    },
    onError: (error) => {
      toast.error(error.response?.data?.message || "Simulation failed");
    },
  });

  useEffect(() => {
    if (route?.status !== "in_progress" || activeStop) {
      return;
    }

    let isActive = true;
    let tickCount = 0;

    const runSimulation = () => {
      if (!isActive) return;
      if (simulationMutation.isPending) return;
      if (queryClient.isFetching({ queryKey: ["live-status", routeId] })) return;

      simulationMutation.mutate();

      tickCount++;
      if (tickCount >= 10) {
        tickCount = 0;
        queryClient.invalidateQueries({ queryKey: ["live-status", routeId] });
      }
    };

    const intervalId = setInterval(runSimulation, 400);

    return () => {
      isActive = false;
      clearInterval(intervalId);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [route?.status, activeStop]);

  if (isLoading) {
    return <h2>Loading Route Details...</h2>;
  }

  if (isError) {
    return (
      <div className="page-container">
        <h2>Access Denied</h2>
        <p>This route is assigned to another driver.</p>
        <BackButton />
      </div>
    );
  }

  return (
    <div className="page-container">
      <div className="page-header">
        <div>
          <BackButton />
          <h1 className="route-detail-title">Read-Only Route #{route.id}</h1>
        </div>
        <div className="header-actions">
          {profile?.role === "admin" && route.status !== "in_progress" && (
            <Link to={`/routes/${route.id}/stops`} className="btn btn-primary">
              Manage Stops
            </Link>
          )}
        </div>
      </div>

      <div className="card">
        <h2>Route Overview</h2>
        <div className="profile-info-grid">
          <div className="profile-info-item">
            <strong>Driver</strong>
            <span>{route.full_name}</span>
          </div>
          <div className="profile-info-item">
            <strong>Date</strong>
            <span>{route.date}</span>
          </div>
          <div className="profile-info-item">
            <strong>Status</strong>
            <span className={`route-status route-status-${route.status}`}>{route.status}</span>
          </div>
          <div className="profile-info-item">
            <strong>Total Stops</strong>
            <span>{stops?.length || 0}</span>
          </div>
          <div className="profile-info-item">
            <strong>{isInProgress ? "Remaining Distance" : "Distance"}</strong>
            <span>{live?.distance_km || 0} km</span>
          </div>
          <div className="profile-info-item">
            <strong>{isInProgress ? "Remaining Duration" : "Duration"}</strong>
            <span>{live?.duration_min || 0} min</span>
          </div>
        </div>
      </div>

      {!route.driver_id && profile?.role === "admin" && (
        <div className="card">
          <h2>🧠 Smart Driver Assignment</h2>
          {stops?.length === 0 ? (
            <p className="text-muted">
              Please add stops before assigning a driver for smart recommendations.
            </p>
          ) : (
            <div>
              <p className="text-muted smart-driver-intro">
                Enterprise scoring based on <strong>5 factors</strong>: Proximity, Workload,
                Active Routes, Completion Rate, and Warehouse Affinity.
              </p>
              <div className="factor-badges-row">
                {FACTORS.map((f) => (
                  <span
                    key={f.label}
                    className="factor-badge"
                    style={{ "--factor-color": f.color }}
                  >
                    {f.label} ({f.weight})
                  </span>
                ))}
              </div>
              {smartDrivers?.length > 0 ? (
                <div className="smart-drivers-grid">
                  {smartDrivers.map((d, index) => {
                    const isBest = index === 0;
                    return (
                      <div
                        key={d.driver_id}
                        className={`driver-card${isBest ? " driver-card--best" : ""}`}
                      >
                        {isBest && <div className="best-match-ribbon">Best Match</div>}
                        <div className="driver-card-header">
                          <div
                            className={`driver-avatar${isBest ? " driver-avatar--best" : ""}`}
                          >
                            {d.full_name?.charAt(0)}
                          </div>
                          <div>
                            <h3 className="driver-name">{d.full_name}</h3>
                            <span className="driver-score">
                              Score:{" "}
                              <strong className={isBest ? "driver-score-value--best" : "driver-score-value"}>
                                {Math.round(d.score)}
                              </strong>
                              /1000
                            </span>
                          </div>
                        </div>

                        <div className="driver-stats-grid">
                          <div className="driver-stat-box">
                            <div className="driver-stat-label">📍 Distance</div>
                            <div className="driver-stat-value">
                              {d.distance_km != null ? `${d.distance_km} km` : "N/A"}
                            </div>
                          </div>
                          <div className="driver-stat-box">
                            <div className="driver-stat-label">📦 Pending</div>
                            <div
                              className={`driver-stat-value${d.pending_stops > 10 ? " driver-stat-value--warning" : ""}`}
                            >
                              {d.pending_stops} stops
                            </div>
                          </div>
                          <div className="driver-stat-box">
                            <div className="driver-stat-label">🛣️ Active Routes</div>
                            <div className="driver-stat-value">{d.active_routes || 0}</div>
                          </div>
                          <div className="driver-stat-box">
                            <div className="driver-stat-label">✅ Today</div>
                            <div className="driver-stat-value">
                              {d.today_completed || 0} done
                              {d.today_failed > 0 && (
                                <span className="driver-stat-value--warning">
                                  {" "}
                                  / {d.today_failed} fail
                                </span>
                              )}
                            </div>
                          </div>
                        </div>

                        <div className="driver-badges-row">
                          {d.completion_rate != null && (
                            <span className={completionBadgeClass(d.completion_rate)}>
                              {d.completion_rate}% success rate
                            </span>
                          )}
                          {d.is_same_warehouse && (
                            <span className="warehouse-badge">🏭 Same Warehouse</span>
                          )}
                        </div>

                        <button
                          className={`assign-btn${isBest ? " assign-btn--best" : ""}`}
                          onClick={() => assignMutation.mutate({ driver_id: d.driver_id })}
                          disabled={assignMutation.isPending}
                        >
                          {isBest ? "⚡ Auto Assign (Best Match)" : "Assign Driver"}
                        </button>
                      </div>
                    );
                  })}
                </div>
              ) : (
                <p>No available drivers found to recommend.</p>
              )}
            </div>
          )}
        </div>
      )}

      <div className="route-actions">
        {profile?.role === "driver" && route.status === "planned" && !hasActiveRoute && (
          <button className="btn btn-success" onClick={() => handleStatusChange("in_progress")}>
            Start Route
          </button>
        )}

        {route.status === "completed" && (
          <div className="status-message success">Route Completed</div>
        )}

        {route.status === "cancelled" && (
          <div className="status-message danger">Route Cancelled</div>
        )}
      </div>

      {profile?.role === "driver" && route.status === "in_progress" && activeStop && (
        <div key={activeStop.id} className="card active-stop-card">
          <div className="active-stop-header">
            <h3 className="active-stop-title">
              <span>📍</span> Reached Stop #{activeStop.id}
            </h3>
            <span className="active-stop-required-badge">Action Required</span>
          </div>

          <div className="active-stop-grid">
            <div>
              <div className="active-stop-label">Delivery Address</div>
              <div className="active-stop-value">{activeStop.address}</div>
            </div>
            <div>
              <div className="active-stop-label">Contact Name</div>
              <div className="active-stop-value">{activeStop.contact_name || "Anonymous User"}</div>
            </div>
            <div>
              <div className="active-stop-label">Package ID</div>
              <div className="active-stop-value active-stop-value--mono">
                {activeStop.package_id || "N/A"}
              </div>
            </div>
          </div>

          <div className="active-stop-actions">
            <div className="confirm-box">
              <div className="confirm-box-title">Confirm Delivery</div>
              <div className="confirm-icon">✓</div>
              <p className="confirm-box-text">Mark this stop as delivered to the customer.</p>
              <button
                className="delivered-btn"
                disabled={stopStatusMutation.isPending}
                onClick={() => handleStopStatusChange(activeStop.id, "completed")}
              >
                {stopStatusMutation.isPending ? (
                  <>
                    <span className="spinner"></span> Confirming...
                  </>
                ) : (
                  "Delivered successfully"
                )}
              </button>
            </div>
            <div className="fail-box">
              <div className="fail-box-title">Mark as Failed</div>
              <div className="fail-icon">✕</div>
              <p className="confirm-box-text">Select a reason if delivery could not be completed.</p>
              <select
                className="fail-select"
                value={failureReason}
                onChange={(e) => setFailureReason(e.target.value)}
                disabled={stopStatusMutation.isPending}
              >
                {FAILURE_REASONS.map((reason) => (
                  <option key={reason} value={reason}>
                    {reason}
                  </option>
                ))}
              </select>
              <button
                className="submit-fail-btn"
                disabled={stopStatusMutation.isPending}
                onClick={() => handleStopStatusChange(activeStop.id, "failed")}
              >
                {stopStatusMutation.isPending ? (
                  <>
                    <span className="spinner"></span> Submitting...
                  </>
                ) : (
                  "Submit Failure"
                )}
              </button>
            </div>
          </div>
        </div>
      )}

      <MapView
        center={
          driverLocation?.lat
            ? [Number(driverLocation.lat), Number(driverLocation.lng)]
            : stops?.length > 0
            ? [Number(stops[0].lat), Number(stops[0].lng)]
            : [23.0225, 72.5714]
        }
        markers={mapMarkers}
        driverLocation={driverLocation}
        routeGeometry={routeGeometry}
        warehouses={warehouses || []}
      />

      <div className="card">
        <h2>Stops Sequence</h2>

        {stops?.length === 0 ? (
          <p className="no-stops-message">No stops assigned to this route.</p>
        ) : (
          <div className="table-container">
            <table>
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Address</th>
                  <th>Contact Name</th>
                  <th>Package ID</th>
                  <th>Priority</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {stops.map((stop) => (
                  <tr key={stop.id}>
                    <td>{stop.id}</td>
                    <td>
                      <strong>{stop.address}</strong>
                    </td>
                    <td>{stop.contact_name || "-"}</td>
                    <td>{stop.package_id || "-"}</td>
                    <td>{stop.priority}</td>
                    <td>
                      <span
                        className="read-only-stop-badge"
                        style={{
                          "--stop-bg": STATUS_STYLES[stop.status]?.bg || "#eee",
                          "--stop-text": STATUS_STYLES[stop.status]?.text || "#333",
                        }}
                      >
                        {stop.status}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}