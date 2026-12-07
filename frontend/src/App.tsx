import { FormEvent, useEffect, useState } from "react";

type Device = {
  device_id: string;
  name: string;
  device_type: "router" | "switch" | "server";
  ip_address: string;
  status: "online" | "offline";
};
type Analytics = {
  total_alerts: number;
  by_type: { device_type: string; online_count: number; offline_count: number }[];
  repeated_alert_devices: { device_id: string; name: string; alert_count: number }[];
  latest_alerts: { id: number; device_id: string; device_name: string; message: string; timestamp: string }[];
};

export default function App() {
  const [inventory, setInventory] = useState<Device[]>([]);
  const [rows, setRows] = useState<Device[]>([]);
  const [loading, setLoading] = useState(true);
  const [summaryLoading, setSummaryLoading] = useState(true);
  const [error, setError] = useState("");
  const [summaryError, setSummaryError] = useState("");
  const [refresh, setRefresh] = useState(0);
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("");
  const [deviceType, setDeviceType] = useState("");
  const [formOpen, setFormOpen] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [message, setMessage] = useState("");
  const [formError, setFormError] = useState("");
  const [analytics, setAnalytics] = useState<Analytics | null>(null);
  const [analyticsError, setAnalyticsError] = useState("");

  useEffect(() => {
    const controller = new AbortController();
    setSummaryLoading(true);
    setSummaryError("");
    fetch("/devices", { signal: controller.signal })
      .then(async (response) => {
        if (!response.ok) throw new Error(`API returned ${response.status}`);
        return (await response.json()) as Device[];
      })
      .then(setInventory)
      .catch((reason: unknown) => {
        if (!controller.signal.aborted) {
          setSummaryError(reason instanceof Error ? reason.message : "Unable to load summary");
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) setSummaryLoading(false);
      });
    return () => controller.abort();
  }, [refresh]);

  useEffect(() => {
    const params = new URLSearchParams();
    if (search.trim()) params.set("search", search.trim());
    if (status) params.set("status", status);
    if (deviceType) params.set("device_type", deviceType);
    const query = params.toString();
    const controller = new AbortController();
    setLoading(true);
    setError("");
    fetch(`/devices${query ? `?${query}` : ""}`, { signal: controller.signal })
      .then(async (response) => {
        if (!response.ok) throw new Error(`API returned ${response.status}`);
        return (await response.json()) as Device[];
      })
      .then(setRows)
      .catch((reason: unknown) => {
        if (!controller.signal.aborted) {
          setError(reason instanceof Error ? reason.message : "Unable to load devices");
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });
    return () => controller.abort();
  }, [search, status, deviceType, refresh]);

  useEffect(() => {
    const controller = new AbortController();
    setAnalytics(null);
    setAnalyticsError("");
    fetch("/analytics/devices", { signal: controller.signal })
      .then(async (response) => {
        if (!response.ok) throw new Error(`Analytics API returned ${response.status}`);
        return (await response.json()) as Analytics;
      })
      .then(setAnalytics)
      .catch((reason: unknown) => {
        if (!controller.signal.aborted) {
          setAnalyticsError(reason instanceof Error ? reason.message : "Unable to load analytics");
        }
      });
    return () => controller.abort();
  }, [refresh]);

  const online = inventory.filter((device) => device.status === "online").length;
  const offline = inventory.length - online;

  async function submitDevice(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSubmitting(true);
    setFormError("");
    setMessage("");
    const form = new FormData(event.currentTarget);
    const payload = Object.fromEntries(form.entries());
    try {
      const response = await fetch("/devices", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      if (!response.ok) {
        const body = await response.json();
        throw new Error(typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail));
      }
      setMessage("Device registered successfully.");
      setFormOpen(false);
      setRefresh((value) => value + 1);
    } catch (reason) {
      setFormError(reason instanceof Error ? reason.message : "Registration failed");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <main className="shell">
      <header><span className="eyebrow">NETWORK OPERATIONS</span><h1>NetPulse</h1><p>Device inventory overview</p><button className="primary" onClick={() => { setFormError(""); setFormOpen(!formOpen); }}>Add Device</button></header>
      {message && <p className="success" role="status">{message}</p>}
      {formOpen && <section className="panel form-panel"><h2>Register a device</h2><form onSubmit={submitDevice}>
        <label>Device ID<input name="device_id" required maxLength={50} /></label>
        <label>Name<input name="name" required maxLength={100} /></label>
        <label>Device type<select name="device_type" required defaultValue="router"><option value="router">Router</option><option value="switch">Switch</option><option value="server">Server</option></select></label>
        <label>IPv4 address<input name="ip_address" required type="text" inputMode="decimal" pattern="[0-9]{1,3}([.][0-9]{1,3}){3}" /></label>
        <label>Status<select name="status" defaultValue="online"><option value="online">Online</option><option value="offline">Offline</option></select></label>
        <div className="form-actions"><button className="primary" disabled={submitting}>{submitting ? "Saving…" : "Save device"}</button><button type="button" className="secondary" onClick={() => setFormOpen(false)}>Cancel</button></div>
      </form>{formError && <p role="alert">{formError}</p>}</section>}
      <section className="cards" aria-label="Device summary">
        <Summary title="Total Devices" value={summaryLoading ? "…" : summaryError ? "—" : inventory.length} />
        <Summary title="Online Devices" value={summaryLoading ? "…" : summaryError ? "—" : online} />
        <Summary title="Offline Devices" value={summaryLoading ? "…" : summaryError ? "—" : offline} />
      </section>
      {summaryError && <p role="alert">{summaryError}</p>}
      <section className="panel">
        <div className="inventory-heading"><h2>Device inventory</h2><div className="filters">
          <label className="search-label">Search<input aria-label="Search devices" placeholder="Name, ID or IP" value={search} onChange={(event) => setSearch(event.target.value)} /></label>
          <label>Status<select aria-label="Filter by status" value={status} onChange={(event) => setStatus(event.target.value)}><option value="">All</option><option value="online">Online</option><option value="offline">Offline</option></select></label>
          <label>Type<select aria-label="Filter by device type" value={deviceType} onChange={(event) => setDeviceType(event.target.value)}><option value="">All</option><option value="router">Router</option><option value="switch">Switch</option><option value="server">Server</option></select></label>
          <button className="secondary" onClick={() => { setSearch(""); setStatus(""); setDeviceType(""); }}>Clear Filters</button>
        </div></div>
        {loading ? <p role="status">Loading devices…</p> : error ? <p role="alert">{error}</p> : rows.length === 0 ? <p>No devices match these filters.</p> : (
          <div className="table-wrap"><table><thead><tr><th>ID</th><th>Name</th><th>Type</th><th>IP address</th><th>Status</th></tr></thead>
            <tbody>{rows.map((device) => <tr key={device.device_id}><td>{device.device_id}</td><td>{device.name}</td><td>{device.device_type}</td><td>{device.ip_address}</td><td><span className={`status ${device.status}`}>{device.status}</span></td></tr>)}</tbody>
          </table></div>
        )}
      </section>
      <section className="analytics-grid">
        <article className="panel"><h2>Device analytics</h2>
          {analyticsError ? <p role="alert">{analyticsError}</p> : analytics ? analytics.by_type.length === 0 ? <p>No device data yet.</p> : analytics.by_type.map((item) => {
            const total = item.online_count + item.offline_count;
            const onlineWidth = total ? (item.online_count / total) * 100 : 0;
            return <div className="chart-row" key={item.device_type}><div><strong>{item.device_type}</strong><span>{item.online_count} online · {item.offline_count} offline</span></div><div className="bar" aria-label={`${item.device_type}: ${item.online_count} online and ${item.offline_count} offline`}><span style={{ width: `${onlineWidth}%` }} /><i style={{ width: `${100 - onlineWidth}%` }} /></div></div>;
          }) : <p role="status">Loading analytics…</p>}
        </article>
        <article className="panel"><h2>Alert analytics</h2>
          {analyticsError ? <p role="alert">{analyticsError}</p> : analytics ? <>
            <p><strong>{analytics.total_alerts}</strong> total alerts · <strong>{analytics.repeated_alert_devices.length}</strong> repeated-alert devices</p>
            <h3>Repeated alerts</h3>{analytics.repeated_alert_devices.length ? <ul>{analytics.repeated_alert_devices.map((item) => <li key={item.device_id}>{item.name} ({item.device_id}) — {item.alert_count}</li>)}</ul> : <p>No repeated alerts.</p>}
            <h3>Latest alerts</h3>{analytics.latest_alerts.length ? <ul>{analytics.latest_alerts.map((item) => <li key={item.id}><strong>{item.device_name}</strong>: {item.message}<small>{new Date(item.timestamp).toLocaleString()}</small></li>)}</ul> : <p>No alerts recorded.</p>}
          </> : <p role="status">Loading analytics…</p>}
        </article>
      </section>
    </main>
  );
}

function Summary({ title, value }: { title: string; value: number | string }) {
  return <article className="card"><span>{title}</span><strong>{value}</strong></article>;
}
