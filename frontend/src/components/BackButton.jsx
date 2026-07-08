import { useNavigate } from "react-router-dom";
import "../pages/Route.css"

export default function BackButton() {

  const navigate = useNavigate();

  return (
    <button className="btn btn-primary"
      onClick={() => navigate(-1)}
    >
      Back
    </button>
  );
}