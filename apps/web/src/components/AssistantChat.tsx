import { useState, type FormEvent } from "react";
import { askAssistant } from "../lib/api";
import type { AssistantAnswer, ChatTurn } from "../lib/types";

const EXAMPLES = [
  "Which shipments to Dubai have open alerts?",
  "How many temperature excursions in the last 24 hours?",
  "Summarise the temperature of shipment 3 over the last 6 hours",
  "What is the fleet time in range today?",
];

interface Message extends ChatTurn {
  toolCalls?: AssistantAnswer["toolCalls"];
}

const describe = (call: AssistantAnswer["toolCalls"][number]) => {
  const args = Object.entries(call.arguments)
    .map(([k, v]) => `${k}=${String(v)}`)
    .join(", ");
  return `${call.name}(${args})`;
};

export default function AssistantChat() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function send(question: string) {
    const q = question.trim();
    if (!q || busy) return;
    setError("");
    setInput("");
    setBusy(true);

    // Only the last turns go back as context, without tool details
    const history: ChatTurn[] = messages.slice(-6).map(({ role, content }) => ({ role, content }));
    setMessages((m) => [...m, { role: "user", content: q }]);
    try {
      const reply = await askAssistant(q, history);
      setMessages((m) => [...m, { role: "assistant", content: reply.answer, toolCalls: reply.toolCalls }]);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Something went wrong.");
    } finally {
      setBusy(false);
    }
  }

  function onSubmit(e: FormEvent) {
    e.preventDefault();
    void send(input);
  }

  return (
    <div className="assistant">
      {messages.length === 0 && (
        <div className="examples">
          <p className="muted">Ask about shipments, alerts and temperatures. Try:</p>
          {EXAMPLES.map((q) => (
            <button key={q} onClick={() => void send(q)} disabled={busy}>
              {q}
            </button>
          ))}
        </div>
      )}

      <ol className="messages" aria-live="polite">
        {messages.map((m, i) => (
          <li key={i} className={`msg ${m.role}`}>
            <div className="bubble">{m.content}</div>
            {m.toolCalls && m.toolCalls.length > 0 && (
              <div className="tools muted">Data from: {m.toolCalls.map(describe).join(" · ")}</div>
            )}
          </li>
        ))}
        {busy && (
          <li className="msg assistant">
            <div className="bubble muted">Checking the live data…</div>
          </li>
        )}
      </ol>

      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}

      <form className="ask" onSubmit={onSubmit}>
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask about the fleet…"
          aria-label="Question for the assistant"
          maxLength={500}
          disabled={busy}
        />
        <button type="submit" disabled={busy || !input.trim()}>
          Ask
        </button>
      </form>
    </div>
  );
}
