const API_BASE = `${(import.meta.env.VITE_API_BASE_URL || "").replace(/\/$/, "")}/api`;

export function getStoredToken() {
  return localStorage.getItem("dlrvs_token") || "";
}

export function setStoredToken(token) {
  if (token) {
    localStorage.setItem("dlrvs_token", token);
  } else {
    localStorage.removeItem("dlrvs_token");
  }
}

export async function apiRequest(path, options = {}) {
  const token = getStoredToken();
  const headers = {
    ...(options.headers || {}),
  };

  if (!(options.body instanceof FormData) && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  const contentType = response.headers.get("content-type") || "";
  const isJson = contentType.includes("application/json");
  const data = isJson ? await response.json() : await response.text();

  if (!response.ok) {
    if (response.status === 401 && !path.startsWith("/auth/login")) {
      setStoredToken("");
      window.dispatchEvent(new Event("dlrvs-unauthorized"));
    }
    const errMsg = (isJson && data?.error) || `Request failed with status ${response.status}`;
    const err = new Error(errMsg);
    err.status = response.status;
    err.data = data;
    throw err;
  }
  return data;
}

export function uploadDocumentWithProgress(file, onProgress) {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open("POST", `${API_BASE}/documents/upload`);
    const token = getStoredToken();
    if (token) {
      xhr.setRequestHeader("Authorization", `Bearer ${token}`);
    }

    xhr.upload.onprogress = (event) => {
      if (event.lengthComputable && typeof onProgress === "function") {
        const pct = Math.round((event.loaded / event.total) * 100);
        onProgress(pct);
      }
    };

    xhr.onload = () => {
      try {
        const json = JSON.parse(xhr.responseText || "{}");
        if (xhr.status >= 200 && xhr.status < 300) {
          resolve(json);
        } else {
          reject(new Error(json.error || `Upload failed (${xhr.status})`));
        }
      } catch {
        reject(new Error(`Upload failed (${xhr.status})`));
      }
    };

    xhr.onerror = () => reject(new Error("Network error during document upload."));

    const formData = new FormData();
    formData.append("file", file);
    xhr.send(formData);
  });
}

export function getDocumentPreviewUrl(docId) {
  const token = encodeURIComponent(getStoredToken());
  return `${API_BASE}/documents/${docId}/preview?token=${token}`;
}

export function getDocumentFileUrl(docId) {
  const token = encodeURIComponent(getStoredToken());
  return `${API_BASE}/documents/${docId}/file?token=${token}`;
}

export async function downloadAuthenticatedBlob(path, filename) {
  const token = getStoredToken();
  const res = await fetch(`${API_BASE}${path}`, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });
  if (!res.ok) {
    let errText = "Failed to generate report.";
    try {
      const j = await res.json();
      if (j.error) errText = j.error;
    } catch {
      // ignore
    }
    throw new Error(errText);
  }
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}
