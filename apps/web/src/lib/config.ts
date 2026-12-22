// Development: same origin through the Vite proxy. Production: the Render URL.
export const API_URL = ((import.meta.env.VITE_API_URL as string | undefined) ?? "/api").replace(/\/$/, "");

export const WS_URL = API_URL.startsWith("http")
  ? API_URL.replace(/^http/, "ws") // https -> wss
  : `${location.protocol === "https:" ? "wss" : "ws"}://${location.host}${API_URL}`;
