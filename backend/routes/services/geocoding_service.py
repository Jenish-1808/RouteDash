import requests

class GeocodingService:

    @staticmethod
    def geocode_address(address):
        url = "https://nominatim.openstreetmap.org/search"
        params = {
            "q": address,
            "format": "json",
            "limit": 1
        }
        headers = {
            "User-Agent": "RouteDash"
        }
        
        response = requests.get(url, params=params, headers=headers)
        data = response.json()
        
        if not data:
            return None
            
        return {
            "lat": float(data[0]["lat"]),
            "lng": float(data[0]["lon"])
        }