import type { Movie, PreferenceContribution, QuestionnaireRequest } from "../types/movie";

export interface ChatMovie extends Movie {
  score?: number;
  contributions?: Record<string, PreferenceContribution>;
}
export interface ChatResponse {
  assistant: string;
  session_id: string | null;
  intent?: string;
  reply: string;
  status: string;
  count: number;
  results: ChatMovie[];
  preferences?: Omit<QuestionnaireRequest, "limit">;
  source_movie?: Movie;
  score_method?: string;
  explanation?: {
    source_id: number;
    target_id: number;
    score: number;
    components: Record<string, PreferenceContribution>;
    shared?: Record<string, string[]>;
  };
}

export async function sendChat(
  baseUrl: string,
  message: string,
  sessionId: string | null,
  followUp: boolean,
  signal?: AbortSignal
): Promise<ChatResponse> {
  const response = await fetch(`${baseUrl.replace(/\/+$/, "")}/chat/message`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      message,
      session_id: sessionId,
      follow_up: followUp,
      limit: 5,
    }),
    signal,
  });
  if (!response.ok) {
    const payload = await response.json().catch(() => null);
    const detail = typeof payload?.detail === "string" ? payload.detail : "Unable to complete your request. Please try again.";
    throw new Error(detail);
  }
  const result = (await response.json()) as ChatResponse;
  if (!Array.isArray(result.results) || typeof result.reply !== "string") {
    throw new Error("The backend returned an unexpected response.");
  }
  return result;
}
