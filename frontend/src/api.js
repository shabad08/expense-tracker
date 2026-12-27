async function send(path, options) {
  const res = await fetch("/api" + path, options);
  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    if (res.status === 401 && path !== "/login") window.dispatchEvent(new Event("logged-out"));
    throw new Error(data.error || "Request failed. Is the server running?");
  }
  return res.status === 204 ? null : res.json();
}

export async function api(path, method = "GET", body) {
  if (method === "GET") return send(path);
  const { csrf } = await send("/me");
  return send(path, {
    method,
    headers: { "Content-Type": "application/json", "X-CSRFToken": csrf },
    body: body && JSON.stringify(body),
  });
}
