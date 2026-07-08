import requests


class OSRMService:

    @staticmethod
    def get_route(stops):
        if len(stops) < 2:
            return None

        coordinates = ";".join(
            [f"{stop['lng']},{stop['lat']}" for stop in stops]
        )

        url = (
            f"https://router.project-osrm.org/route/v1/driving/"
            f"{coordinates}"
            f"?overview=full&geometries=geojson"
        )

        response = requests.get(url, timeout=15)

        if response.status_code != 200:
            return None

        data = response.json()

        if data.get("code") != "Ok" or not data.get("routes"):
            return None

        route = data["routes"][0]

        return {
            "distance_km": round(route["distance"] / 1000, 2),
            "duration_min": round(route["duration"] / 60, 2),
            "geometry": route["geometry"]["coordinates"],
        }

    @staticmethod
    def get_duration_matrix(points):
        coordinates = ";".join([f"{p['lng']},{p['lat']}" for p in points])
        url = (
            f"https://router.project-osrm.org/table/v1/driving/"
            f"{coordinates}"
            f"?annotations=duration"
        )
        response = requests.get(url, timeout=15)
        if response.status_code != 200:
            return None
        data = response.json()
        return data.get("durations")
