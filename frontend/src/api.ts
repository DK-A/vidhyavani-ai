export type SayObj = { text: string; audio: string | null };
export type FeedbackObj = { kind: string; text: string; audio: string | null };

export async function fetchConfig() {
  const r = await fetch("/api/config");
  if (!r.ok) throw new Error("Failed to load config");
  return r.json();
}

export async function configureLlm(payload: { api_key: string; base_url: string; model: string }) {
  const r = await fetch("/api/config/llm", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!r.ok) throw new Error("Failed to configure LLM");
  return r.json();
}

export async function routeUtterance(utterance: string, lang: string) {
  const r = await fetch("/api/route", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ utterance, lang }),
  });
  return r.json();
}

export async function exploreDoubt(utterance: string, lang: string, grade: string, stepIdx: number, context = "") {
  const r = await fetch("/api/explore", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ utterance, lang, grade, step_idx: stepIdx, context }),
  });
  return r.json();
}

export async function startSession(deviceId: string, topicId: string, lang: string) {
  const r = await fetch("/api/session/start", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ device_id: deviceId, topic_id: topicId, lang }),
  });
  if (!r.ok) throw new Error("Failed to start session");
  return r.json();
}

export async function sendTurn(payload: {
  session_id: string;
  transcript: string;
  confidence: number | null;
  source: "voice" | "typed" | "chip" | "not_sure" | "reveal_now";
  replace_last?: boolean;
}) {
  const r = await fetch("/api/turn", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!r.ok) throw new Error("Turn request failed");
  return r.json();
}

export async function fetchSummary(lang: string, deviceId: string, sample: 0 | 1 = 0) {
  const r = await fetch(
    `/api/summary?lang=${encodeURIComponent(lang)}&device_id=${encodeURIComponent(deviceId)}&sample=${sample}`
  );
  if (!r.ok) throw new Error("Failed to load summary");
  return r.json();
}
