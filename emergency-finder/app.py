
import streamlit as st
import requests
import folium

from geopy.geocoders import Nominatim
from streamlit_folium import st_folium

# -----------------------------
# PAGE CONFIGURATION
# -----------------------------

st.set_page_config(
    page_title="Emergency Service Finder",
    page_icon="🚑",
    layout="wide"
)

st.title("🚨 Emergency Service Finder")
st.write("Find emergency services in your city.")

# -----------------------------
# SERVICE CATEGORIES
# -----------------------------

services = {
    "Hospitals": '[amenity=hospital]',
    "Clinics": '[amenity=clinic]',
    "Pharmacies": '[amenity=pharmacy]',
    "Police Stations": '[amenity=police]',
    "Fire Stations": '[amenity=fire_station]',
    "Ambulance Stations": '[emergency=ambulance_station]'
}

# -----------------------------
# CITY LOCATION
# -----------------------------

def get_city_location(city):

    geolocator = Nominatim(
        user_agent="emergency_service_finder_student_project"
    )

    location = geolocator.geocode(
        city,
        country_codes="in",
        timeout=15
    )

    if location:
        return location.latitude, location.longitude

    return None


# -----------------------------
# SEARCH EMERGENCY SERVICES
# -----------------------------

def search_services(latitude, longitude, service):

    tag = services[service]

    query = f"""
    [out:json][timeout:30];

    (
      node(around:10000,{latitude},{longitude}){tag};
      way(around:10000,{latitude},{longitude}){tag};
      relation(around:10000,{latitude},{longitude}){tag};
    );

    out center tags;
    """

    url = "https://overpass-api.de/api/interpreter"

    response = requests.post(
        url,
        data={"data": query},
        headers={
            "User-Agent": "EmergencyServiceFinder/1.0"
        },
        timeout=40
    )

    response.raise_for_status()

    return response.json().get("elements", [])


# -----------------------------
# SIDEBAR
# -----------------------------

st.sidebar.header("🔍 Search Services")

city = st.sidebar.text_input(
    "Enter city name",
    value="Hassan"
)

service = st.sidebar.selectbox(
    "Select emergency service",
    list(services.keys())
)

search_button = st.sidebar.button(
    "Search Now",
    type="primary",
    use_container_width=True
)

# -----------------------------
# SEARCH ACTION
# -----------------------------

if search_button:

    if not city.strip():
        st.error("Please enter a city name.")

    else:

        try:

            with st.spinner("Finding city location..."):

                city_location = get_city_location(city)

            if not city_location:

                st.error("City not found. Try another city.")

            else:

                latitude, longitude = city_location

                with st.spinner(
                    f"Searching for {service}..."
                ):

                    results = search_services(
                        latitude,
                        longitude,
                        service
                    )

                # Save results
                places = []

                for item in results:

                    tags = item.get("tags", {})

                    if "lat" in item:
                        lat = item["lat"]
                        lon = item["lon"]

                    elif "center" in item:
                        lat = item["center"]["lat"]
                        lon = item["center"]["lon"]

                    else:
                        continue

                    places.append({
                        "name": tags.get(
                            "name", "Name not available"
                        ),
                        "latitude": lat,
                        "longitude": lon,
                        "address": tags.get(
                            "addr:full",
                            tags.get("addr:street", "Address not available")
                        ),
                        "phone": tags.get(
                            "phone",
                            tags.get("contact:phone", "Not listed")
                        )
                    })

                st.session_state["places"] = places
                st.session_state["city_coords"] = city_location
                st.session_state["searched_city"] = city
                st.session_state["searched_service"] = service

        except requests.exceptions.RequestException as e:
            st.error(
                f"Map data service is temporarily unavailable: {e}"
            )

        except Exception as e:
            st.error(f"Something went wrong: {e}")


# -----------------------------
# DISPLAY RESULTS
# -----------------------------

if "places" in st.session_state:

    places = st.session_state["places"]

    city = st.session_state["searched_city"]
    service = st.session_state["searched_service"]

    st.subheader(f"{service} in {city}")

    st.metric(
        "Places Found",
        len(places)
    )

    if places:

        # Create map
        city_lat, city_lon = st.session_state["city_coords"]

        map_object = folium.Map(
            location=[city_lat, city_lon],
            zoom_start=13
        )

        # Add city marker
        folium.Marker(
            [city_lat, city_lon],
            popup=city,
            tooltip="City centre",
            icon=folium.Icon(color="blue")
        ).add_to(map_object)

        # Add service markers
        for place in places:

            popup_text = (
                f"<b>{place['name']}</b><br>"
                f"Address: {place['address']}<br>"
                f"Phone: {place['phone']}"
            )

            folium.Marker(
                [
                    place["latitude"],
                    place["longitude"]
                ],
                popup=folium.Popup(
                    popup_text,
                    max_width=300
                ),
                tooltip=place["name"],
                icon=folium.Icon(
                    color="red",
                    icon="plus-sign"
                )
            ).add_to(map_object)

        st.subheader("📍 Map View")

        st_folium(
            map_object,
            width=None,
            height=450
        )

        # List results
        st.subheader("🏥 Available Locations")

        for index, place in enumerate(places, start=1):

            with st.container(border=True):

                st.markdown(
                    f"**{index}. {place['name']}**"
                )

                st.write(
                    f"📍 {place['address']}"
                )

                st.write(
                    f"📞 {place['phone']}"
                )

                maps_url = (
                    "https://www.google.com/maps/dir/?api=1"
                    f"&destination={place['latitude']},"
                    f"{place['longitude']}"
                )

                st.link_button(
                    "Get Directions",
                    maps_url
                )

    else:
        st.warning(
            "No matching locations found. "
            "Try another service or city."
        )

# -----------------------------
# FOOTER
# -----------------------------

st.divider()

st.caption(
    "Map data © OpenStreetMap contributors. "
    "Listings may be incomplete or outdated. "
    "Verify contact details and availability before relying on them."
)

st.info(
    "For emergencies in India, call 112. "
    "This application is a location-search aid, "
    "not an emergency dispatch service."
)
