import { useParams, useNavigate } from "react-router-dom";
import { useQuery, useMutation } from "@tanstack/react-query";
import { toast } from "react-toastify";
import RouteForm from "../components/RouteForm";
import { getRoute, getDrivers, updateRoute } from "../api/api";
import BackButton from "../components/BackButton"; 

export default function EditRoute() {
  const { routeId } = useParams();
  const navigate = useNavigate();

  const { data: route, isLoading: routeLoading } = useQuery({
    queryKey: ["route", routeId],
    queryFn: async () => (await getRoute(routeId)).data,
  });

  const { data: drivers, isLoading: driverLoading } = useQuery({
    queryKey: ["drivers"],
    queryFn: async () => (await getDrivers()).data,
  });

  const updateMutation = useMutation({
    mutationFn: (data) => updateRoute(routeId, data),
    onSuccess: () => navigate("/routes"),
    onError: (error) => {
      toast.error(error.response?.data?.message || "Failed to update route");
    },
  });

  if (routeLoading || driverLoading) return <h2>Loading...</h2>;

  if (route?.status === "in_progress") {
    return (
      <div className="page-container">
        <BackButton />
        <h2>Cannot edit a route that is in progress</h2>
      </div>
    );
  }

  return (
    <div className="page-container">
      <div className="page-header">
        <div>
          <BackButton />
          <h1 style={{ marginTop: "8px" }}>Edit Route</h1>
        </div>
      </div>
      <div className="card">
        <RouteForm
          drivers={drivers}
          defaultValues={{ driver_id: route.driver_id, date: route.date }}
          onSubmit={(data) => updateMutation.mutate(data)}
          isLoading={updateMutation.isPending}
          buttonText="Update Route"
        />
      </div>
    </div>
  );
}