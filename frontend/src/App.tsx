import { useEffect, useRef, useState } from "react";
import { sendChat, type ChatResponse } from "./api";
import "./App.css";

type Msg =
  | { role: "user"; content: string }
  | { role: "bot"; content: string; intent?: ChatResponse["intent"]; payload?: any };

const quickQuestions = [
  "홍대입구역 다음 열차 언제 와?",
  "강남역 화장실 어디 있어?",
  "서울역 막차 몇 시야?",
  "사당역 화장실 어디 있어?",
];

export default function App() {
  const [messages, setMessages] = useState<Msg[]>([
    {
      role: "bot",
      content: "안녕하세요! 🚇 서울지하철 AI 챗봇입니다.\n역 이름을 포함해 질문해 주세요.",
    },
  ]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);

  const chatRef = useRef<HTMLDivElement | null>(null);

  // 새 메시지 오면 채팅 영역 맨 아래로 스크롤
  useEffect(() => {
    const el = chatRef.current;
    if (!el) return;
    el.scrollTop = el.scrollHeight;
  }, [messages, loading]);

  async function handleSend(text?: string) {
    const q = (text ?? input).trim();
    if (!q || loading) return;

    setMessages((prev) => [...prev, { role: "user", content: q }]);
    setInput("");
    setLoading(true);

    try {
      const res = await sendChat(q);
      setMessages((prev) => [
        ...prev,
        {
          role: "bot",
          content: res.answer,
          intent: res.intent,
          payload: res.data,
        },
      ]);
    } catch (e: any) {
      setMessages((prev) => [
        ...prev,
        { role: "bot", content: "❌ 오류가 발생했어요.\n" + (e?.message ?? "") },
      ]);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="page">
      {/* 1) 타이틀 */}
      <div className="header">
        <h2 className="title">🚇 서울지하철 AI 챗봇</h2>
        <div className="sub">실시간 도착 · 편의시설 · 시간표</div>
      </div>

      {/* 2) 채팅기록 */}
      <div className="chat" ref={chatRef}>
        {messages.map((m, i) => (
          <div key={i} className={`row ${m.role}`}>
            <div className={`bubble ${m.role}`}>{m.content}</div>
          </div>
        ))}
        {loading && <div className="loading">답변 생성 중...</div>}
      </div>

      {/* 3) 자주 묻는 질문 + 4) 입력창을 같은 박스 안에 */}
      <div className="bottomBox">
        <div className="quick">
          {quickQuestions.map((q) => (
            <button
              key={q}
              className="chip"
              onClick={() => handleSend(q)}
              disabled={loading}
            >
              {q}
            </button>
          ))}
        </div>

        <div className="inputBar">
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && handleSend()}
            placeholder="예) 강남역 화장실 어디 있어?"
          />
          <button onClick={() => handleSend()} disabled={loading}>
            전송
          </button>
        </div>
      </div>
    </div>
  );
}
