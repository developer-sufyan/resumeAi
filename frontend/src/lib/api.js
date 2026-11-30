import axios from "axios";
import { healthSchema } from "./contracts.js";

const client = axios.create({ baseURL: "/backend-api", timeout: 210_000 });

export class ApiError extends Error {
  constructor(message, status) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

export async function request(path, schema, options = {}) {
  let response;
  try {
    response = await client.request({ url: path, ...options });
  } catch (error) {
    if (axios.isCancel(error)) throw error;
    const status = error.response?.status;
    const detail = error.response?.data?.detail;
    const issues = Array.isArray(detail)
      ? detail.map((issue) => issue?.msg).filter((msg) => typeof msg === "string")
      : [];
    const message = typeof detail === "string" ? detail : issues.join(" ");
    if (message) throw new ApiError(message, status);
    if (error.code === "ECONNABORTED") throw new ApiError("The request timed out. Try again.");
    if (!status || status >= 500) {
      throw new ApiError("Could not connect to the job agent. Check that the FastAPI server is running.", status);
    }
    throw new ApiError(`The request failed (HTTP ${status}).`, status);
  }
  const parsed = schema.safeParse(response.data);
  if (!parsed.success) throw new ApiError("The job agent returned an unexpected response.");
  return parsed.data;
}

export const fetchHealth = (signal) => request("/health", healthSchema, { signal });
