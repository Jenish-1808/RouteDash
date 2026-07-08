import { useNavigate } from "react-router-dom";
import { useQuery, useMutation } from "@tanstack/react-query";
import RouteForm from "../components/RouteForm";
import { getDrivers, createRoute } from "../api/api";
import BackButton from "../components/BackButton";

export default function CreateRoute() {
  const navigate = useNavigate();

  const { data: drivers, isLoading, isError } = useQuery({
    queryKey: ["drivers"],
    queryFn: async () => (await getDrivers()).data,
  });

  const createRouteMutation = useMutation({
    mutationFn: createRoute,
    onSuccess: () => navigate("/routes"),
    onError: (error) => {
      console.error(error);
      alert("Failed to create route");
    },
  });

  const handleSubmit = (formData) => {
    createRouteMutation.mutate(formData);
  };

  if (isLoading) return <h2>Loading...</h2>;
  if (isError) return <h2>Failed to load drivers</h2>;

  return (
    <div className="page-container">
      <div className="page-header">
        <div>
          <BackButton />
          <h1 style={{ marginTop: "8px" }}>Create Route</h1>
        </div>
      </div>
      <div className="card">
        <RouteForm
          drivers={drivers}
          defaultValues={{ driver_id: "", date: "" }}
          onSubmit={handleSubmit}
          isLoading={createRouteMutation.isPending}
          buttonText="Create Route"
        />
      </div>
    </div>
  );
}