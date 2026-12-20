export interface Doc {
  id: string;
  filename: string;
  category: string;
  status: string;
  size: number;
  created_at: string;
  confidence?: number;
  page_count?: number;
  warnings?: string[];
  semantic_indexed?: boolean;
  snippet?: string;
  page?: number;
  score?: number;
}
export interface Field {
  id: string;
  kind: string;
  value: string;
  page: number;
  confidence: number;
  supporting_text: string;
  corrected: boolean;
}
export interface Citation {
  number: number;
  document_id: string;
  filename: string;
  page: number;
}
export interface Message {
  id?: string;
  question: string;
  answer: string;
  citations: Citation[];
  mode: string;
  warning?: string;
}
export const categories = [
  "Invoice",
  "Receipt",
  "Resume / CV",
  "Contract / Legal Document",
  "Bank Statement",
  "Medical Report",
  "Academic Document",
  "General Report",
  "Other",
];
export async function api<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const response = await fetch("/api" + path, {
    ...options,
    headers: {
      ...(options.method && options.method !== "GET"
        ? { "X-Enclave-Request": "1" }
        : {}),
      ...(options.body ? { "Content-Type": "application/json" } : {}),
      ...options.headers,
    },
  });
  if (
    response.status === 401 &&
    (!path.startsWith("/auth/") || path === "/auth/me")
  )
    redirectToSignin();
  let data;
  try {
    data = await response.json();
  } catch {
    throw new Error(
      "Cannot reach the Enclave API. Start FastAPI on 127.0.0.1:8000.",
    );
  }
  if (!response.ok)
    throw new Error(
      data.error?.details
        ?.map((x: { message: string }) => x.message)
        .join("; ") ||
        data.error?.message ||
        "Request failed",
    );
  return data;
}
export const post = <T>(path: string, body: unknown) =>
  api<T>(path, { method: "POST", body: JSON.stringify(body) });
export interface Result {
  items: Doc[];
  total: number;
  bounded?: boolean;
}
export function upload(
  files: File[],
  progress: (n: number) => void,
): Promise<{
  items: {
    document?: Doc;
    duplicate?: boolean;
    error?: string;
    filename?: string;
  }[];
}> {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open("POST", "/api/documents/upload");
    xhr.setRequestHeader("X-Enclave-Request", "1");
    xhr.upload.onprogress = (e) => {
      if (e.lengthComputable) progress(Math.round((e.loaded / e.total) * 100));
    };
    xhr.onerror = () =>
      reject(new Error("Upload failed. Check the backend connection."));
    xhr.onload = () => {
      try {
        if (xhr.status === 401) redirectToSignin();
        const data = JSON.parse(xhr.responseText);
        if (xhr.status >= 400)
          reject(new Error(data.error?.message || "Upload failed"));
        else resolve(data);
      } catch {
        reject(new Error("Invalid server response"));
      }
    };
    const form = new FormData();
    files.forEach((f) => form.append("files", f));
    xhr.send(form);
  });
}

function redirectToSignin() {
  window.location.replace(
    "/signin?next=" + encodeURIComponent(location.pathname + location.search),
  );
}
