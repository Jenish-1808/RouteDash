import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { getFailedDeliveries, createRetryRoute, markStopPermanentlyFailed } from "../api/api";
import { toast } from "react-toastify";
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import "./Route.css";
import "./FailedDeliveries.css";

function priorityClass(priority) {
  if (priority <= 1) return "priority-badge priority-badge--high";
  if (priority <= 2) return "priority-badge priority-badge--medium";
  return "priority-badge priority-badge--low";
}

export default function FailedDeliveries() {
  const queryClient = useQueryClient();
  const navigate = useNavigate();
  const [selectedStops, setSelectedStops] = useState(new Set());

  const { data: failedDeliveries = [], isLoading, isError } = useQuery({
    queryKey: ["failed-deliveries"],
    queryFn: async () => {
      const res = await getFailedDeliveries();
      return res.data;
    },
  });

  const pendingStops = failedDeliveries.filter((d) => d.retry_status === "pending");
  const retriedStops = failedDeliveries.filter((d) => d.retry_status === "retried");

  const { mutate: handleRetryRoute, isPending } = useMutation({
    mutationFn: async () => {
      const stopIds = Array.from(selectedStops);
      const res = await createRetryRoute({ stop_ids: stopIds });
      return res.data;
    },
    onSuccess: (data) => {
      if (data.merged) {
        toast.success("Stops merged into driver's existing planned route for tomorrow!");
      } else if (data.driver_assigned) {
        toast.success("New retry route created and best driver assigned!");
      } else {
        toast.success("New retry route created (no driver available — assign manually).");
      }
      setSelectedStops(new Set());
      queryClient.invalidateQueries({ queryKey: ["failed-deliveries"] });
      queryClient.invalidateQueries({ queryKey: ["routes"] });
      navigate(`/routes/${data.route_id}`);
    },
    onError: (err) => {
      toast.error(err.response?.data?.message || "Failed to create retry route");
    },
  });

  const { mutate: handlePermanentlyFail, isPending: isFailing } = useMutation({
    mutationFn: async (stopId) => {
      const res = await markStopPermanentlyFailed(stopId);
      return res.data;
    },
    onSuccess: (_, stopId) => {
      toast.success("Stop permanently closed — removed from queue");
      // Remove the deleted stop from selection if it was selected
      setSelectedStops(prev => {
        const newSelected = new Set(prev);
        newSelected.delete(stopId);
        return newSelected;
      });
      queryClient.invalidateQueries({ queryKey: ["failed-deliveries"] });
    },
    onError: () => {
      toast.error("Failed to update stop status");
    },
  });

  const toggleSelection = (id) => {
    const newSelected = new Set(selectedStops);
    if (newSelected.has(id)) {
      newSelected.delete(id);
    } else {
      newSelected.add(id);
    }
    setSelectedStops(newSelected);
  };

  const toggleAll = () => {
    if (selectedStops.size === pendingStops.length) {
      setSelectedStops(new Set());
    } else {
      setSelectedStops(new Set(pendingStops.map((d) => d.id)));
    }
  };

  if (isLoading) return <div className="loading">Loading failed deliveries...</div>;
  if (isError) return <div className="loading loading--error">Failed to load deliveries. Please try again.</div>;

  return (
    <div className="page-container">
      <div className="page-header">
        <div>
          <h1 className="page-title">Failed Delivery Review Queue</h1>
          <p className="page-subtitle">Review, retry, or permanently close failed delivery stops.</p>
        </div>
        {selectedStops.size > 0 && (
          <button
            className="retry-route-btn"
            onClick={() => handleRetryRoute()}
            disabled={isPending}
          >
            {isPending ? "⏳ Scheduling..." : `🔄 Retry Tomorrow (${selectedStops.size} selected)`}
          </button>
        )}
      </div>

      <div className="stats-row">
        <div className="stat-card stat-card--pending">
          <div className="stat-icon">⏳</div>
          <div>
            <div className="stat-value">{pendingStops.length}</div>
            <div className="stat-label">Pending</div>
          </div>
        </div>
        <div className="stat-card stat-card--retried">
          <div className="stat-icon">🔁</div>
          <div>
            <div className="stat-value">{retriedStops.length}</div>
            <div className="stat-label">Retried</div>
          </div>
        </div>
        <div className="stat-card stat-card--total">
          <div className="stat-icon">📦</div>
          <div>
            <div className="stat-value">{failedDeliveries.length}</div>
            <div className="stat-label">Total</div>
          </div>
        </div>
      </div>

      <div className="card table-card">
        <div className="table-responsive">
          <table className="failed-deliveries-table">
            <colgroup>
              <col className="col-checkbox" />
              <col className="col-address" />
              <col className="col-contact" />
              <col className="col-driver" />
              <col className="col-priority" />
              <col className="col-failed-at" />
              <col className="col-reason" />
              <col className="col-retries" />
              <col className="col-status" />
              <col className="col-actions" />
            </colgroup>
            <thead>
              <tr>
                <th className="col-checkbox">
                  <input
                    type="checkbox"
                    checked={pendingStops.length > 0 && selectedStops.size === pendingStops.length}
                    onChange={toggleAll}
                    title="Select all pending stops"
                  />
                </th>
                <th>Address</th>
                <th>Contact</th>
                <th>Driver</th>
                <th className="text-center">Priority</th>
                <th>Failed At</th>
                <th>Failure Reason</th>
                <th className="text-center">Retries</th>
                <th className="text-center">Status</th>
                <th className="text-center">Actions</th>
              </tr>
            </thead>
            <tbody>
              {failedDeliveries.map((delivery) => {
                const isRetried = delivery.retry_status === "retried";
                return (
                  <tr
                    key={delivery.id}
                    className={`${isRetried ? "row-retried" : ""} ${selectedStops.has(delivery.id) ? "row-selected" : ""}`.trim()}
                  >
                    <td className="col-checkbox">
                      <input
                        type="checkbox"
                        checked={selectedStops.has(delivery.id)}
                        onChange={() => toggleSelection(delivery.id)}
                        disabled={isRetried}
                        title={isRetried ? "Already scheduled for retry" : "Select for retry"}
                      />
                    </td>
                    <td className="cell-truncate" title={delivery.address}>
                      <strong>{delivery.address}</strong>
                    </td>
                    <td className="cell-truncate" title={delivery.contact_name || ""}>
                      {delivery.contact_name || "-"}
                    </td>
                    <td className="cell-truncate" title={delivery.driver_name || ""}>
                      {delivery.driver_name || "Unassigned"}
                    </td>
                    <td className="text-center">
                      <span className={priorityClass(delivery.priority)}>P{delivery.priority}</span>
                    </td>
                    <td className="col-timestamp">
                      {delivery.failed_at ? new Date(delivery.failed_at).toLocaleString() : "-"}
                    </td>
                    <td>
                      <span className="reason-badge">{delivery.failure_reason || "Unknown"}</span>
                    </td>
                    <td className="text-center col-retries-value">{delivery.retry_count || 0}</td>
                    <td className="text-center">
                      {isRetried ? (
                        <span className="status-badge status-badge--retried">🔁 Retried</span>
                      ) : (
                        <span className="status-badge status-badge--pending">⏳ Pending</span>
                      )}
                    </td>
                    <td className="text-center">
                      <button
                        className="close-btn"
                        onClick={() => handlePermanentlyFail(delivery.id)}
                        disabled={isFailing}
                      >
                        ✕ Close
                      </button>
                    </td>
                  </tr>
                );
              })}
              {failedDeliveries.length === 0 && (
                <tr>
                  <td colSpan="10" className="empty-state-cell">
                    <div className="empty-state-icon">✅</div>
                    <div className="empty-state-title">No failed deliveries pending review</div>
                    <div className="empty-state-subtitle">All failed deliveries have been processed.</div>
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}