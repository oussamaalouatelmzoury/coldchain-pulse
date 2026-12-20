import { CircleMarker, MapContainer, Polyline, Popup, TileLayer } from "react-leaflet";
import type { Shipment } from "../lib/types";

interface Props {
  shipments: Shipment[];
  selectedId: number | null;
  onSelect: (id: number) => void;
}

export default function LiveMap({ shipments, selectedId, onSelect }: Props) {
  const selected = shipments.find((s) => s.id === selectedId);

  return (
    <MapContainer center={[24.9, 55.2]} zoom={8} className="map">
      <TileLayer
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
      />
      {selected && <Polyline positions={selected.route} pathOptions={{ color: "#2563eb", dashArray: "6" }} />}
      {shipments.filter((s) => s.last).map((s) => (
        <CircleMarker
          key={s.id}
          center={[s.last!.lat, s.last!.lng]}
          radius={s.id === selectedId ? 9 : 6}
          pathOptions={{
            color: s.openAlerts > 0 ? "#dc2626" : "#16a34a",
            fillOpacity: 0.85,
          }}
          eventHandlers={{ click: () => onSelect(s.id) }}
        >
          <Popup>
            <strong>{s.deviceSerial}</strong> · {s.product}
            <br />
            {s.origin} → {s.destination}
            <br />
            {s.last!.temp.toFixed(1)} °C (range {s.tempMin}–{s.tempMax} °C)
          </Popup>
        </CircleMarker>
      ))}
    </MapContainer>
  );
}
