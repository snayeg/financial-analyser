import { useState, useEffect, useRef } from "react";
import { Send, Loader, Sparkles, ChevronLeft, ChevronRight } from "lucide-react";
import { sendChat } from "../api/client.js";

const MONTHS = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];
const now = new Date();

const SUGGESTIONS = [
  "What were my top 3 expenses this month?",
  "How does my savings rate compare to my target?",
  "Which category did I overspend in?",
  "Am I spending more or less than last month?",
];

export default function Chat() {
  const [month, setMonth]     = useState(now.getMonth() + 1);
  const [year, setYear]       = useState(now.getFullYear());
  const [owner, setOwner]     = useState("");
  const [messages, setMessages] = useState([]);
  const [input, setInput]     = useState("");
  const [loading, setLoading] = useState(false);
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  // Reset conversation when period changes
  useEffect(() => {
    setMessages([]);
  }, [month, year, owner]);

  const prevMonth = () => {
    if (month === 1) { setMonth(12); setYear(y => y - 1); }
    else setMonth(m => m - 1);
  };
  const nextMonth = () => {
    if (month === 12) { setMonth(1); setYear(y => y + 1); }
    else setMonth(m => m + 1);
  };

  const send = async (text) => {
    const msg = text.trim();
    if (!msg || loading) return;

    const userMsg = { role: "user", content: msg };
    const nextMessages = [...messages, userMsg];
    setMessages(nextMessages);
    setInput("");
    setLoading(true);

    try {
      const history = messages.map(m => ({ role: m.role, content: m.content }));
      const data = await sendChat({ message: msg, month, year, owner: owner || undefined, history });
      setMessages([...nextMessages, { role: "assistant", content: data.reply }]);
    } catch {
      setMessages([...nextMessages, { role: "assistant", content: "Something went wrong. Please try again." }]);
    } finally {
      setLoading(false);
    }
  };

  const handleKey = (e) => {
    if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(input); }
  };

  return (
    <div className="max-w-3xl mx-auto flex flex-col h-full" style={{ height: "calc(100vh - 56px - 2rem)" }}>

      {/* Toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-3 mb-4 shrink-0">
        <div className="flex items-center gap-1">
          <button onClick={prevMonth} className="p-1 rounded hover:bg-bg-hover text-txt-muted hover:text-txt-primary">
            <ChevronLeft size={16} />
          </button>
          <span className="font-mono text-sm font-medium w-28 text-center">
            {MONTHS[month - 1]} {year}
          </span>
          <button onClick={nextMonth} className="p-1 rounded hover:bg-bg-hover text-txt-muted hover:text-txt-primary">
            <ChevronRight size={16} />
          </button>
        </div>

        <select
          value={owner}
          onChange={e => setOwner(e.target.value)}
          className="bg-bg-card border border-bg-border rounded px-2 py-1 text-xs text-txt-primary focus:outline-none focus:border-neon-green"
        >
          <option value="">All owners</option>
          <option value="me">Me</option>
          <option value="wife">Wife</option>
          <option value="joint">Joint</option>
        </select>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto space-y-3 mb-4">
        {messages.length === 0 && (
          <div className="flex flex-col items-center justify-center h-full gap-5 text-center">
            <div>
              <Sparkles size={28} className="text-neon-blue mx-auto mb-2 opacity-60" />
              <p className="text-sm text-txt-secondary font-medium">Ask about your finances</p>
              <p className="text-xs text-txt-muted mt-1">{MONTHS[month - 1]} {year}</p>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 w-full max-w-lg">
              {SUGGESTIONS.map((s, i) => (
                <button
                  key={i}
                  onClick={() => send(s)}
                  className="text-left text-xs px-3 py-2 rounded border border-bg-border text-txt-secondary hover:border-neon-blue/50 hover:text-txt-primary hover:bg-bg-hover transition-colors"
                >
                  {s}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((msg, i) => (
          <div key={i} className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}>
            <div
              className={`max-w-[80%] rounded-lg px-3 py-2 text-xs leading-relaxed ${
                msg.role === "user"
                  ? "bg-neon-green/10 border border-neon-green/20 text-txt-primary"
                  : "bg-bg-card border border-bg-border text-txt-secondary"
              }`}
            >
              {msg.role === "assistant" && (
                <div className="flex items-center gap-1 text-neon-blue mb-1">
                  <Sparkles size={10} />
                  <span className="text-[10px] uppercase tracking-wider font-medium">AI</span>
                </div>
              )}
              <p className="whitespace-pre-wrap">{msg.content}</p>
            </div>
          </div>
        ))}

        {loading && (
          <div className="flex justify-start">
            <div className="bg-bg-card border border-bg-border rounded-lg px-3 py-2">
              <Loader size={13} className="animate-spin text-neon-blue" />
            </div>
          </div>
        )}

        <div ref={bottomRef} />
      </div>

      {/* Input */}
      <div className="shrink-0 flex gap-2">
        <textarea
          value={input}
          onChange={e => setInput(e.target.value)}
          onKeyDown={handleKey}
          placeholder="Ask anything about your finances…"
          rows={1}
          className="flex-1 resize-none bg-bg-card border border-bg-border rounded-lg px-3 py-2 text-xs text-txt-primary placeholder-txt-muted focus:outline-none focus:border-neon-green transition-colors"
          style={{ minHeight: "36px", maxHeight: "120px" }}
        />
        <button
          onClick={() => send(input)}
          disabled={!input.trim() || loading}
          className="px-3 py-2 rounded-lg bg-neon-green text-bg-base text-xs font-bold hover:opacity-90 disabled:opacity-30 transition-opacity shrink-0"
        >
          <Send size={13} />
        </button>
      </div>
    </div>
  );
}
