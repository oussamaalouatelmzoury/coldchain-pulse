import type { Shipment } from "../lib/types";
import TemperatureChart from "./TemperatureChart";

interface Props {
  shipment: Shipment;
  onClose: () => void;
}

export default function ShipmentDetail({ shipment, onClose }: Props) {
  const last = shipment.last;
  const inRange = last !== null && last.temp >= shipment.tempMin && last.temp <= shipment.tempMax;

  return (
    <section className="detail">
      <div className="detail-head">
        <div>
          <h2>{shipment.product}</h2>
          <p className="muted">
            {shipment.deviceSerial} · {shipment.origin} → {shipment.destination}
          </p>
        </div>
        <button className="close" aria-label="Close shipment details" onClick={onClose}>
          ×
        </button>
      </div>

      {last && (
        <dl className="stats">
          <div>
            <dt>Now</dt>
            <dd className={inRange ? "ok" : "bad"}>{last.temp.toFixed(1)} °C</dd>
          </div>
          <div>
            <dt>Range</dt>
            <dd>
              {shipment.tempMin}–{shipment.tempMax} °C
            </dd>
          </div>
          <div>
            <dt>Door</dt>
            <dd className={last.doorOpen ? "bad" : ""}>{last.doorOpen ? "Open" : "Closed"}</dd>
          </div>
          <div>
            <dt>Alerts</dt>
            <dd className={shipment.openAlerts ? "bad" : ""}>{shipment.openAlerts}</dd>
          </div>
        </dl>
      )}

      <TemperatureChart shipment={shipment} />
    </section>
  );
}
