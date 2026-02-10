export type ChatResponse = {
  intent: "arrival" | "facility" | "timetable" | "unknown";
  answer: string;
  tool_used?: string[];
  data?: any;
};

const BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

export async function sendChat(message: string): Promise<ChatResponse> {
  const res = await fetch(`${BASE_URL}/myp/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message }),
  });

  if (!res.ok) {
    const text = await res.text().catch(() => "");
    throw new Error(`Failed to fetch (${res.status}) ${text}`);
  }
  return res.json();
}
