import { MapContainer, TileLayer, Marker, Popup, Polyline } from "react-leaflet";
import L from "leaflet";
import { useEffect, useRef } from "react";
import "./MapView.css";

const driverIcon = new L.Icon({
  iconUrl: "https://cdn-icons-png.flaticon.com/512/744/744465.png",
  iconSize: [40, 40],
  iconAnchor: [20, 40],
});

const pendingStopIcon = new L.Icon({
  iconUrl: "https://raw.githubusercontent.com/pointhi/leaflet-color-markers/master/img/marker-icon-blue.png",
  shadowUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png",
  iconSize: [25, 41],
  iconAnchor: [12, 41],
});

const completedStopIcon = new L.Icon({
  iconUrl: "https://raw.githubusercontent.com/pointhi/leaflet-color-markers/master/img/marker-icon-green.png",
  shadowUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png",
  iconSize: [25, 41],
  iconAnchor: [12, 41],
});

const failedStopIcon = new L.Icon({
  iconUrl: "https://raw.githubusercontent.com/pointhi/leaflet-color-markers/master/img/marker-icon-red.png",
  shadowUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png",
  iconSize: [25, 41],
  iconAnchor: [12, 41],
});

const warehouseIcon = new L.DivIcon({
  html: '<div style="font-size: 30px; text-shadow: 0 0 5px rgba(255,255,255,0.8);">🏢</div>',
  className: "warehouse-emoji-icon",
  iconSize: [30, 30],
  iconAnchor: [15, 15],
});

export default function MapView({
  center,
  markers = [],
  driverLocation,
  routeGeometry = [],
  warehouses = [],
}) {
  const driverMarkerRef = useRef(null);

  useEffect(() => {
    if (driverMarkerRef.current && driverLocation?.lat && driverLocation?.lng) {
      driverMarkerRef.current.setLatLng([driverLocation.lat, driverLocation.lng]);
    }
  }, [driverLocation?.lat, driverLocation?.lng]);

  return (
    <div className="map-wrapper">
      <MapContainer center={center} zoom={12} className="route-map">
        <TileLayer
          attribution="&copy; OpenStreetMap contributors"
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />

        {warehouses.map((wh) => (
          <Marker
            key={`wh-${wh.id}`}
            position={[Number(wh.lat), Number(wh.lng)]}
            icon={warehouseIcon}
          >
            <Popup>
              <strong>{wh.name}</strong>
              <br />
              <small>{wh.address}</small>
            </Popup>
          </Marker>
        ))}

        {markers.map((marker) => {
          let icon = pendingStopIcon;
          if (marker.status === "completed") {
            icon = completedStopIcon;
          } else if (marker.status === "failed") {
            icon = failedStopIcon;
          }
          return (
            <Marker
              key={marker.id}
              position={[Number(marker.lat), Number(marker.lng)]}
              icon={icon}
            >
              <Popup>
                <div className="map-popup">
                  <strong>{marker.address}</strong>
                  <br />
                  <small>Status: {marker.status || "pending"}</small>
                </div>
              </Popup>
            </Marker>
          );
        })}

        {routeGeometry.length > 1 && (
          <Polyline
            positions={routeGeometry}
            color="#3b82f6"
            weight={6}
            opacity={0.7}
          />
        )}

        {driverLocation && driverLocation.lat != null && driverLocation.lng != null && (
          <Marker
            key="driver-marker"
            position={[Number(driverLocation.lat), Number(driverLocation.lng)]}
            icon={driverIcon}
            ref={driverMarkerRef}
          >
            <Popup>
              <strong>Driver</strong>
              <br />
              Current Position
              <br />
              <small>{driverLocation.last_location_update}</small>
            </Popup>
          </Marker>
        )}
      </MapContainer>
    </div>
  );
}
