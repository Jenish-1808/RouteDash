import { useParams} from "react-router-dom";
import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { getRoute, getRouteStops, createStop, updateStop, deleteStop } from "../api/api";
import { toast } from "react-toastify";
import StopForm from "../components/StopForm";
import BackButton from "../components/BackButton";
import MapView from "../components/MapView";
import {useAuth} from "../context/AuthContext";

export default function RouteStops() {
  const { routeId } = useParams();
  const queryClient = useQueryClient();
  const { profile } = useAuth();

  const [isAddModalOpen, setIsAddModalOpen] = useState(false);
  const [editingStop, setEditingStop] = useState(null); // stores stop object when editing

  const { data: route, isLoading: isRouteLoading, isError: isRouteError } = useQuery({
    queryKey: ["route", routeId],
    queryFn: async () => (await getRoute(routeId)).data,
  });

  const { data: stops, isLoading: isStopsLoading, isError: isStopsError } = useQuery({
    queryKey: ["stops", routeId],
    queryFn: async () => (await getRouteStops(routeId)).data,
  });

  const addStopMutation = useMutation({
    mutationFn: createStop,
    onSuccess: () => {
    queryClient.invalidateQueries({ queryKey: ["stops", routeId] });
    queryClient.invalidateQueries({ queryKey: ["routes"] });
    queryClient.invalidateQueries({ queryKey: ["optimization", routeId] });
    toast.success("Stop added — route re-optimized");
    setIsAddModalOpen(false);
  },
    onError: (error) => {
      toast.error(error.response?.data?.message || "Failed to add stop");
    }
  });

  const updateStopMutation = useMutation({
    mutationFn: ({ stopId, data }) => updateStop(stopId, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["stops", routeId] });
      queryClient.invalidateQueries({ queryKey: ["routes"] });
      queryClient.invalidateQueries({ queryKey: ["route", routeId] });
      queryClient.invalidateQueries({ queryKey: ["optimization", routeId] });
      toast.success("Stop updated — route re-optimized");
      setEditingStop(null);
    },
    onError: (error) => {
      toast.error(error.response?.data?.message || "Failed to update stop");
    }
  });

  const deleteStopMutation = useMutation({
    mutationFn: deleteStop,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["stops", routeId] });
      queryClient.invalidateQueries({ queryKey: ["routes"] });
      queryClient.invalidateQueries({ queryKey: ["route", routeId] });
      queryClient.invalidateQueries({ queryKey: ["optimization", routeId] });
      toast.success("Stop deleted — route re-optimized");
    },
    onError: (error) => {
      toast.error(error.response?.data?.message || "Failed to delete stop");
    }
  });

  const handleDelete = (stopId) => {
    if (window.confirm("Are you sure you want to delete this stop?")) {
      deleteStopMutation.mutate(stopId);
    }
  };

  const handleEditClick = (stop) => {
    setEditingStop({
      id: stop.id,
      address: stop.address,
      contact_name: stop.contact_name || "",
      package_id: stop.package_id || "",
      package_description: stop.package_description || "",
      priority: stop.priority || 3
    });
  };

  if (isRouteLoading || isStopsLoading) return <h2>Loading Stops...</h2>;
  if (isRouteError || isStopsError) return <h2>Error loading route/stops data.</h2>;

  return (
    <div className="page-container">
      <div className="page-header">
        <div>
          <BackButton />
          <h1 style={{ marginTop: "8px" }}>Route #{route.id} Stops</h1>
        </div>
        {profile?.role === "admin" && route?.status !== "in_progress" && (
          <div className="header-actions">
            <button className="btn btn-primary" onClick={() => setIsAddModalOpen(true)}>
              + Add Stop
            </button>
          </div>
        )}
      </div>

      {route?.status === "in_progress" && (
        <div className="status-message" style={{ marginBottom: "16px", background: "#fef3c7", color: "#92400e", padding: "12px", borderRadius: "8px" }}>
          Route is in progress — stops cannot be added, edited, or deleted.
        </div>
      )}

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
            <span>{route.status}</span>
          </div>
          <div className="profile-info-item">
            <strong>Total Stops</strong>
            <span>{stops?.length || 0}</span>
          </div>
        </div>
      </div>

        <MapView
            center={stops?.length >0 ? [Number(stops[0].lat), Number(stops[0].lng)] : [23.0225, 72.5714]}
            markers={stops || []}
        />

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
              {profile?.role === "admin" && route?.status !== "in_progress" && (
                <th style={{ textAlign: "center" }}>Actions</th>
              )}
            </tr>
          </thead>
          <tbody>
            {stops?.length === 0 ? (
              <tr>
                <td colSpan={profile?.role === "admin" ? 7 : 6} style={{ textAlign: "center", color: "#64748b" }}>
                  No stops found for this route.
                </td>
              </tr>
            ) : (
              stops?.map((stop) => (
                <tr key={stop.id}>
                  <td>{stop.id}</td>
                  <td><strong>{stop.address}</strong></td>
                  <td>{stop.contact_name || "-"}</td>
                  <td>{stop.package_id || "-"}</td>
                  <td>{stop.priority}</td>
                  <td>
                    <span 
                      className="read-only-stop-badge"
                      style={{ 
                        backgroundColor: stop.status === "completed" ? "#d1fae5" : stop.status === "failed" ? "#fee2e2" : "#fef3c7",
                        color: stop.status === "completed" ? "#10b981" : stop.status === "failed" ? "#ef4444" : "#f59e0b",
                      }}
                    >
                      {stop.status}
                    </span>
                  </td>
              {profile?.role === "admin" && route?.status !== "in_progress" && (
                    <td style={{ textAlign: "center" }}>
                      <div style={{ display: "inline-flex", gap: "8px", justifyContent: "center" }}>
                        <button 
                          className="action-btn action-btn-edit"
                          onClick={() => handleEditClick(stop)}
                        >
                          Edit
                        </button>
                        <button 
                          className="action-btn action-btn-delete"
                          onClick={() => handleDelete(stop.id)}
                        >
                          Delete
                        </button>
                      </div>
                    </td>
                  )}
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      {/* Add Stop Modal */}
      {isAddModalOpen && (
        <div className="modal-overlay">
          <div className="modal-content">
            <div className="modal-header">
              <h3>Add New Stop</h3>
              <button className="modal-close" onClick={() => setIsAddModalOpen(false)}>&times;</button>
            </div>
            <StopForm
              routeId={routeId}
              buttonText="Add Stop"
              isLoading={addStopMutation.isPending}
              isLocked={route?.status === "in_progress"}
              onSubmit={(data) => addStopMutation.mutate(data)}
            />
          </div>
        </div>
      )}

      {/* Edit Stop Modal */}
      {editingStop && (
        <div className="modal-overlay">
          <div className="modal-content">
            <div className="modal-header">
              <h3>Edit Stop #{editingStop.id}</h3>
              <button className="modal-close" onClick={() => setEditingStop(null)}>&times;</button>
            </div>
            <StopForm
              routeId={routeId}
              buttonText="Update Stop"
              defaultValues={editingStop}
              isLoading={updateStopMutation.isPending}
              isLocked={route?.status === "in_progress"}
              onSubmit={(data) => updateStopMutation.mutate({ stopId: editingStop.id, data })}
            />
          </div>
        </div>
      )}
    </div>
  );
}
