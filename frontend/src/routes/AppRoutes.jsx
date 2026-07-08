import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import Login from "../pages/Login";
import Register from "../pages/Register";
import Dashboard from "../pages/Dashboard";
import RouteList from "../pages/RouteList";
import CreateRoute from "../pages/CreateRoute";
import RouteDetail from "../pages/RouteDetail";
import EditRoute from "../pages/EditRoute";
import RouteStops from "../pages/RouteStops";
import FailedDeliveries from "../pages/FailedDeliveries";
import AutoRouting from "../pages/AutoRouting";
import Warehouses from "../pages/Warehouses";
import ProtectedRoute from "./ProtectedRoute";
import Layout from "../components/Layout";

export default function AppRoutes() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Navigate to="/dashboard" replace />} />
        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<Register />} />

        {/* Protected Dashboard/Routes nested in Layout */}
        <Route element={
          <ProtectedRoute>
            <Layout />
          </ProtectedRoute>
        }>
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/routes" element={<RouteList />} />
          <Route path="/routes/failed" element={<FailedDeliveries />} />
          <Route path="/routes/auto-routing" element={<AutoRouting />} />
          <Route path="/warehouses" element={<Warehouses />} />
          <Route path="/routes/create" element={<CreateRoute />} />
          <Route path="/routes/:routeId" element={<RouteDetail />} />
          <Route path="/routes/edit/:routeId" element={<EditRoute />} />
          <Route path="/routes/:routeId/stops" element={<RouteStops />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}