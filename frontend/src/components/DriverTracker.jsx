import { useEffect } from "react";
import { updateDriverLocation } from "../api/api";

export default function DriverTracker() {
  useEffect(() => {
    const watchId = navigator.geolocation.watchPosition(
      async (position) => {
        try {
          await updateDriverLocation({
            lat: position.coords.latitude,
            lng: position.coords.longitude,
          });
        } catch (error) {
          console.error("Failed to update location:", error);
        }
      },
      (error) => {
        console.error("Geolocation tracking error:", error);
      },
      {
        enableHighAccuracy: true,
      }
    );

    navigator.geolocation.getCurrentPosition(
  (position) => {
    console.log(position.coords.latitude);
    console.log(position.coords.longitude);
  },
  (error) => {
    console.log(error);
  }
);

    return () => {
      navigator.geolocation.clearWatch(watchId);
    };
  }, []);

  return null;
}