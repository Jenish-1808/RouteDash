import axios from "axios";

const API_BASE_URL = "http://127.0.0.1:8000/api/";

const api = axios.create({
  baseURL: API_BASE_URL,
});

let refreshPromise = null;

const refreshAccessToken = async () => {
  const refreshToken = localStorage.getItem("refresh");
  if (!refreshToken) {
    throw new Error("No refresh token");
  }

  const response = await axios.post(`${API_BASE_URL}accounts/token/refresh/`, {
    refresh: refreshToken,
  });

  const newAccessToken = response.data.access;
  localStorage.setItem("access", newAccessToken);
  if (response.data.refresh) {
    localStorage.setItem("refresh", response.data.refresh);
  }

  return newAccessToken;
};

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("access");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;

    if (
      !error.response ||
      error.response.status !== 401 ||
      originalRequest._retry ||
      originalRequest.url?.includes("accounts/token/refresh/") ||
      originalRequest.url?.includes("accounts/login/")
    ) {
      return Promise.reject(error);
    }

    originalRequest._retry = true;

    try {
      if (!refreshPromise) {
        refreshPromise = refreshAccessToken().finally(() => {
          refreshPromise = null;
        });
      }

      const newAccessToken = await refreshPromise;
      originalRequest.headers.Authorization = `Bearer ${newAccessToken}`;
      return api(originalRequest);
    } catch (refreshError) {
      localStorage.removeItem("access");
      localStorage.removeItem("refresh");
      window.location.href = "/login";
      return Promise.reject(refreshError);
    }
  }
);

// AUTH
export const loginUser = (data) => api.post("accounts/login/", data);
export const registerUser = (data) => api.post("accounts/register/", data);
export const getProfile = () => api.get("accounts/profile/");
export const getDrivers = () => api.get("accounts/drivers/");
export const updateLocation = (data) => api.post("accounts/update-location/", data);

// ROUTES
export const getRoutes = (page = 1 , pageSize = 10 , status = "",driverId = "") => {return api.get("routes/", {
  params: {
    page,
    page_size: pageSize,
    status,
    driver_id: driverId,
  },
});
}
export const getRouteFilterDrivers = () =>api.get("/routes/route-filter-drivers/");
export const getRoute = (routeId) => api.get(`routes/${routeId}/`);
export const createRoute = (data) => api.post("routes/create/", data);
export const updateRoute = (routeId, data) => api.put(`routes/update/${routeId}/`, data);
export const deleteRoute = (routeId) => api.delete(`routes/delete/${routeId}/`);
export const updateRouteStatus = (routeId,data) =>api.put(`routes/status/${routeId}/`,data);
export const getMyRoutes = (page,
  pageSize,
  status) => api.get("routes/my-routes/" , { params: {
    page,
    page_size: pageSize,
    status,
},});
export const getLiveStatus = (routeId) => api.get(`/routes/${routeId}/live-status/?t=${new Date().getTime()}`);

// STOPS
export const createStop = (data) => api.post("routes/stops/create/", data);
export const getRouteStops = (routeId) => api.get(`routes/stops/${routeId}/`);
export const getStop = (stopId) => api.get(`routes/stop/${stopId}/`);
export const updateStop = (stopId, data) => api.put(`routes/stop/update/${stopId}/`, data);
export const deleteStop = (stopId) => api.delete(`routes/stop/delete/${stopId}/`);
export const updateStopStatus = (stopId,data) =>api.patch(`/routes/stops/${stopId}/status/`,data);
export const getRouteOptimization = (routeId) =>api.get(`/routes/${routeId}/optimization/`);

//Driver
export const updateDriverLocation = (data) =>api.post("/routes/update-location/",data);
export const getDriverLocation =(driverId) =>api.get(`/routes/driver-location/${driverId}/`);
export const updateAvailability = (data) => api.put("/accounts/availability/",data);
export const simulateDriverMovement = (routeId) => api.post(`/routes/${routeId}/simulate/`);
export const getDashboardStats = () => api.get("/routes/dashboard-stats/");


// Phase 6 new endpoints
export const getSmartDriverRecommendations = (routeId) => api.get(`/routes/${routeId}/smart-drivers/`);
export const assignDriver = (routeId, data) => api.post(`/routes/${routeId}/assign-driver/`, data);
export const getFailedDeliveries = () => api.get(`/routes/failed-deliveries/`);
export const createRetryRoute = (data) => api.post(`/routes/retry-route/`, data);
export const markStopPermanentlyFailed = (stopId) => api.put(`/routes/stop/permanently-fail/${stopId}/`);
export const generateAutoRoutes = (data) => api.post(`/routes/auto-routing/`, data);

// Warehouses
export const getWarehouses = () => api.get(`/routes/warehouses/`);
export const createWarehouse = (data) => api.post(`/routes/warehouses/`, data);
export const updateWarehouse = (id, data) => api.put(`/routes/warehouses/${id}/`, data);
export const deleteWarehouse = (id) => api.delete(`/routes/warehouses/${id}/`);


export default api;