import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { Link, useNavigate } from "react-router-dom";
import { getRoutes, getRouteFilterDrivers, deleteRoute, getMyRoutes } from "../api/api";
import { toast } from "react-toastify";
import BackButton from "../components/BackButton";
import { useAuth } from "../context/AuthContext";

export default function RouteList() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { profile } = useAuth();
  const [page, setPage] = useState(1);
  const pageSize = 10;
  const [statusFilter, setStatusFilter] = useState("");
  const [driverFilter, setDriverFilter] = useState("");

  const { data: drivers } = useQuery({
    queryKey: ["route-filter-drivers"],
    enabled: profile?.role === "admin",
    queryFn: async () => (await getRouteFilterDrivers()).data,
  });

  const { data, isLoading, isError } = useQuery({
    queryKey: ["routes", page, statusFilter, driverFilter, profile?.role],
    enabled: !!profile,
    queryFn: async () => {
      if (profile.role === "admin") {
        return (await getRoutes(page, pageSize, statusFilter, driverFilter)).data;
      }
      return (await getMyRoutes(page, pageSize, statusFilter)).data;
    }
  });

  const routes = data?.routes || [];
  const totalPages = data?.total_pages || 0;
  const totalRecords = data?.total_records || 0;

  const deleteMutation = useMutation({
    mutationFn: deleteRoute,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["routes"] });
      toast.success("Route deleted successfully");
    },
    onError: (error) => {
      toast.error(error.response?.data?.message || "Failed to delete route");
    },
  });

  const handleDelete = (routeId) => {
    if (window.confirm("Are you sure you want to delete this route?")) {
      deleteMutation.mutate(routeId);
    }
  };

  if (isLoading) return <h2>Loading Routes...</h2>;
  if (isError) return <h2>Failed to load routes</h2>;

  const getVisiblePages = () => {
    const pages = [];
    if (totalPages <= 7) {
      return Array.from({ length: totalPages }, (_, i) => i + 1);
    }
    if (page <= 4) {
      pages.push(1, 2, 3, 4, 5, "...", totalPages);
      return pages;
    }
    if (page >= totalPages - 3) {
      pages.push(1, "...", totalPages - 4, totalPages - 3, totalPages - 2, totalPages - 1, totalPages);
      return pages;
    }
    pages.push(1, "...", page - 1, page, page + 1, "...", totalPages);
    return pages;
  };

  return (
    <div className="page-container">
      <div className="page-header">
        <div>
          <BackButton />
          <h1 style={{ marginTop: "8px" }}>
            {profile?.role === "admin" ? "All Routes" : "My Routes"}
          </h1>
        </div>
        <div className="header-actions">
          {profile?.role === "admin" && (
            <button className="btn btn-primary" onClick={() => navigate("/routes/create")}>
              + Create Route
            </button>
          )}
        </div>
      </div>

      <div className="route-filter-container">
        <div className="route-filter-left">
          <div className="route-filter-item">
            <label>Status</label>
            <select
              value={statusFilter}
              onChange={(e) => {
                setStatusFilter(e.target.value);
                setPage(1);
              }}
            >
              <option value="">All</option>
              <option value="planned">Planned</option>
              <option value="in_progress">In Progress</option>
              <option value="completed">Completed</option>
              <option value="cancelled">Cancelled</option>
            </select>
          </div>

          {profile?.role === "admin" && (
            <div className="route-filter-item">
              <label>Driver</label>
              <select
                value={driverFilter}
                onChange={(e) => {
                  setDriverFilter(e.target.value);
                  setPage(1);
                }}
              >
                <option value="">All Drivers</option>
                {drivers?.map((driver) => (
                  <option key={driver.id} value={driver.id}>
                    {driver.full_name}
                  </option>
                ))}
              </select>
            </div>
          )}
        </div>

        <div className="route-filter-right">
          <span>
            {totalRecords === 0 ? 0 : (page - 1) * pageSize + 1} - {Math.min(page * pageSize, totalRecords)} of {totalRecords} Routes
          </span>
        </div>
      </div>

      <div className="table-container">
        <table>
          <thead>
            <tr>
              <th>ID</th>
              <th>Driver</th>
              <th>Stops Count</th>
              <th>Date</th>
              <th>Status</th>
              <th style={{ textAlign: "center" }}>Actions</th>
            </tr>
          </thead>
          <tbody>
            {routes?.length === 0 ? (
              <tr>
                <td colSpan="6" style={{ textAlign: "center", color: "#64748b" }}>
                  No routes found. Click "+ Create Route" to create one.
                </td>
              </tr>
            ) : (
              routes?.map((route) => (
                <tr key={route.id}>
                  <td>{route.id}</td>
                  <td>
                    {route.full_name === 'Unassigned' ? (
                      <span style={{ color: '#f59e0b', fontStyle: 'italic', fontWeight: '600', fontSize: '0.85rem' }}>⚠ Unassigned</span>
                    ) : (
                      <strong>{route.full_name}</strong>
                    )}
                  </td>
                  <td>{route.total_stops} - Stops</td>
                  <td>{route.date}</td>
                  <td>
                    <span className={`route-status route-status-${route.status}`}>
                      {route.status === 'in_progress' ? 'In Progress' : route.status.charAt(0).toUpperCase() + route.status.slice(1)}
                    </span>
                  </td>
                  <td style={{ textAlign: "center" }}>
                    <div style={{ display: "inline-flex", gap: "8px", justifyContent: "center", flexWrap: "wrap" }}>
                      <Link to={`/routes/${route.id}`} className="action-btn action-btn-view">
                        View
                      </Link>
                      {profile?.role === "admin" && (
                        <>
                          {route.full_name === 'Unassigned' && (
                            <Link to={`/routes/${route.id}`} className="action-btn" style={{ backgroundColor: '#f59e0b', color: '#fff' }}>
                              Assign Driver
                            </Link>
                          )}
                          <Link to={`/routes/${route.id}/stops`} className="action-btn" style={{ backgroundColor: "#10b981", color: "#ffffff" }}>
                            Stops
                          </Link>
                          {route.status !== "in_progress" && (
                            <>
                              <Link to={`/routes/edit/${route.id}`} className="action-btn action-btn-edit">
                                Edit
                              </Link>
                              <button onClick={() => handleDelete(route.id)} className="action-btn action-btn-delete">
                                Delete
                              </button>
                            </>
                          )}
                        </>
                      )}
                    </div>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      <div className="pagination-container">
        <button className="pagination-btn" disabled={page === 1} onClick={() => setPage(page - 1)}>
          ← Previous
        </button>
        <div className="pagination-pages">
          {getVisiblePages().map((item, index) =>
            item === "..." ? (
              <span key={index} className="pagination-ellipsis">...</span>
            ) : (
              <button key={item} className={page === item ? "pagination-btn active" : "pagination-btn"} onClick={() => setPage(item)}>
                {item}
              </button>
            )
          )}
        </div>
        <button className="pagination-btn" disabled={page === totalPages || totalPages === 0} onClick={() => setPage(page + 1)}>
          Next →
        </button>
      </div>
    </div>
  );
}