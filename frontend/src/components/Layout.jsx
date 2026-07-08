import { Outlet, useNavigate, useLocation } from "react-router-dom";
import { removeTokens } from "../utils/token";
import {useAuth} from "../context/AuthContext";

export default function Layout() {
  const navigate = useNavigate();
  const location = useLocation();

  const {profile} = useAuth();

  const logout = () => {
    removeTokens();
    navigate("/login");
  };

  const currentPath = location.pathname;
  const isDashboardActive = currentPath.startsWith("/dashboard");
  const isRoutesActive = currentPath.startsWith("/routes");

  const userName = profile?.full_name || "User";
  const userInitial = userName.charAt(0);

  return (
    <div className="layout">
      <aside className="sidebar">
        <div className="sidebar-brand">RouteDashboard</div>

        <nav className="sidebar-menu">
          <button
            className={`menu-btn ${isDashboardActive ? "active" : ""}`}
            onClick={() => navigate("/dashboard")}
          >
            Dashboard
          </button>

          <button
            className={`menu-btn ${isRoutesActive && !currentPath.startsWith("/routes/failed") && !currentPath.startsWith("/routes/auto-routing") ? "active" : ""}`}
            onClick={() => navigate("/routes")}
          >
            Routes
          </button>

          {profile?.role === "admin" && (
            <>
              <button
                className={`menu-btn ${currentPath.startsWith("/routes/failed") ? "active" : ""}`}
                onClick={() => navigate("/routes/failed")}
              >
                Failed Deliveries
              </button>
              <button
                className={`menu-btn ${currentPath.startsWith("/routes/auto-routing") ? "active" : ""}`}
                onClick={() => navigate("/routes/auto-routing")}
              >
                Auto Routing
              </button>
              <button
                className={`menu-btn ${currentPath.startsWith("/warehouses") ? "active" : ""}`}
                onClick={() => navigate("/warehouses")}
              >
                Warehouses
              </button>
            </>
          )}
        </nav>

        <div className="sidebar-footer">
          <button className="logout-menu-btn" onClick={logout}>
            Logout
          </button>
        </div>
      </aside>

      <div className="content-wrapper">
        <header className="top-header">
          <div className="user-profile">
            <span className="user-name">{userName.toLowerCase()}</span>
            <div className="user-avatar">{userInitial}</div>
          </div>
        </header>

        <main className="main-content">
          <Outlet />
        </main>
      </div>
    </div>
  );
}