import { MapContainer, TileLayer, Marker, Popup } from "react-leaflet";
import "leaflet/dist/leaflet.css";
import L from "leaflet";

// Fix for default marker icon in Leaflet + React
delete L.Icon.Default.prototype._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: require("leaflet/dist/images/marker-icon-2x.png"),
  iconUrl: require("leaflet/dist/images/marker-icon.png"),
  shadowUrl: require("leaflet/dist/images/marker-shadow.png"),
});

const MapView = ({ pets, shelters, vets = [], pois = [], userCoords = null }) => {
  // Mumbai default center for Nearby POI view
  const defaultCenter = [19.0760, 72.8777];
  const locationIqKey = process.env.REACT_APP_LOCATIONIQ_KEY;
  const locationIqTiles = locationIqKey
    ? `https://tiles.locationiq.com/v3/streets/r/{z}/{x}/{y}.png?key=${locationIqKey}`
    : null;
  const firstShelter = shelters?.find((s) => s.coordinates);
  const center = userCoords
    ? [userCoords.lat, userCoords.lng]
    : firstShelter
      ? [firstShelter.coordinates.lat, firstShelter.coordinates.lng]
      : defaultCenter;
  const zoom = userCoords || firstShelter ? 12 : 11;

  return (
    <div className="h-[500px] w-full rounded-2xl overflow-hidden border border-[#EAE8E3]">
      <MapContainer center={center} zoom={zoom} scrollWheelZoom={false} className="h-full w-full">
        <TileLayer
          attribution={
            locationIqTiles
              ? '&copy; <a href="https://locationiq.com/">LocationIQ</a> & OpenStreetMap contributors'
              : '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
          }
          url={locationIqTiles || "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"}
        />
        {shelters?.map((shelter) => (
          shelter.coordinates ? (
          <Marker key={shelter.id} position={[shelter.coordinates.lat, shelter.coordinates.lng]}>
            <Popup>
              <div className="p-2">
                <h3 className="font-bold">{shelter.shelter_name || shelter.name}</h3>
                <p className="text-xs mb-2">{shelter.location || "Location unavailable"}</p>
                {shelter.featured_pet && (
                  <>
                    {shelter.featured_pet.image && (
                      <img src={shelter.featured_pet.image} alt={shelter.featured_pet.name} className="w-24 h-24 object-cover rounded-lg mb-2" />
                    )}
                    <p className="text-xs font-medium">Featured Pet: {shelter.featured_pet.name}</p>
                    <p className="text-xs">{shelter.featured_pet.breed}</p>
                  </>
                )}
              </div>
            </Popup>
          </Marker>
          ) : null
        ))}
        {vets?.map((vet) => (
          vet.coordinates ? (
            <Marker key={`vet-${vet.id}`} position={[vet.coordinates.lat, vet.coordinates.lng]}>
              <Popup>
                <div className="p-2">
                  <h3 className="font-bold">Dr. {vet.name}</h3>
                  <p className="text-xs">{vet.specialization || "Veterinarian"}</p>
                  <p className="text-xs">{vet.location || "Location unavailable"}</p>
                </div>
              </Popup>
            </Marker>
          ) : null
        ))}
        {pois?.map((poi) => (
          poi.coordinates ? (
            <Marker key={`poi-${poi.id}`} position={[poi.coordinates.lat, poi.coordinates.lng]}>
              <Popup>
                <div className="p-2">
                  <h3 className="font-bold">{poi.name || "Nearby Place"}</h3>
                  {poi.type && <p className="text-xs capitalize">{poi.type.replace("_", " ")}</p>}
                  {poi.display_name && <p className="text-xs">{poi.display_name}</p>}
                  <p className="text-[10px] text-[#7A7D8C] mt-1">Source: LocationIQ</p>
                </div>
              </Popup>
            </Marker>
          ) : null
        ))}
        {userCoords && (
          <Marker position={[userCoords.lat, userCoords.lng]}>
            <Popup>
              <div className="p-2">
                <h3 className="font-bold">You are here</h3>
              </div>
            </Popup>
          </Marker>
        )}
      </MapContainer>
    </div>
  );
};

export default MapView;
