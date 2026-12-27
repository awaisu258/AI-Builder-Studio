import { useEffect, useRef, useState } from 'react';
import ReactMarkdown from 'react-markdown';
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter';
import { vscDarkPlus } from 'react-syntax-highlighter/dist/esm/styles/prism';
import './App.css';

function CodeBlock({ language, code }) {
  const [copied, setCopied] = useState(false);

  const handleCopy = () => {
    navigator.clipboard.writeText(code);
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  };

  return (
    <div className="code-card">
      <div className="code-card-header">
        <span className="code-lang">{language || 'code'}</span>
        <button type="button" className="copy-btn" onClick={handleCopy}>
          {copied ? '✓ Copied' : 'Copy'}
        </button>
      </div>
      <SyntaxHighlighter
        language={language || 'python'}
        style={vscDarkPlus}
        customStyle={{
          margin: 0,
          padding: '14px 16px',
          background: '#191a1d',
          fontSize: '13.5px',
          lineHeight: '1.55',
        }}
      >
        {code}
      </SyntaxHighlighter>
    </div>
  );
}

function App() {
  const [displayText, setDisplayText] = useState("");
  const [thinking, setThinking] = useState("");
  const [isThinking, setIsThinking] = useState(false);
  const [isStreaming, setIsStreaming] = useState(false);
  const [isThinkingOpen, setIsThinkingOpen] = useState(true);
  const [thoughtSeconds, setThoughtSeconds] = useState(null);
  const [input, setInput] = useState("");

  const controller = useRef(null);
  const chatContainerRef = useRef(null);

  // Auto-scroll smoothly as new tokens stream in
  useEffect(() => {
    if (chatContainerRef.current) {
      chatContainerRef.current.scrollTop = chatContainerRef.current.scrollHeight;
    }
  }, [displayText, thinking]);

  const handleSubmit = async () => {
    const text = input.trim();
    if (!text || isStreaming) return;

    setThinking("");
    setDisplayText("");
    setIsThinking(false);
    setIsStreaming(true);
    setIsThinkingOpen(true);
    setThoughtSeconds(null);
    setInput("");

    if (controller.current) controller.current.abort();
    controller.current = new AbortController();

    let thinkingStart = null;
    let recordedSeconds = false;

    try {
      const response = await fetch("http://127.0.0.1:8000/api/generate", {
        method: "POST",
        body: JSON.stringify({ prompt: text }),
        headers: { "content-type": "application/json" },
        signal: controller.current.signal
      });

      if (!response.ok || !response.body) {
        throw new Error(`HTTP error: ${response.status}`);
      }

      const reader = response.body
        .pipeThrough(new TextDecoderStream())
        .getReader();

      let buffer = "";
      let reasoningText = "";
      let answerText = "";

      const processLine = (line) => {
        const trimmed = line.trim();
        if (!trimmed) return;

        const jsonStr = trimmed.startsWith("data:")
          ? trimmed.slice(5).trim()
          : trimmed;

        if (jsonStr === "[DONE]") return;

        try {
          const response_answer = JSON.parse(jsonStr);
          if (response_answer?.type === "thinking") {
            if (!thinkingStart) thinkingStart = Date.now();
            setIsThinking(true);
            reasoningText += response_answer.message;
            setThinking(reasoningText);
          } else if (response_answer?.message) {
            if (thinkingStart && !recordedSeconds) {
              const elapsed = Math.max(1, Math.round((Date.now() - thinkingStart) / 1000));
              setThoughtSeconds(elapsed);
              recordedSeconds = true;
            }
            setIsThinking(false);
            answerText += response_answer.message;
            setDisplayText(answerText);
          }
        } catch (err) {
          console.warn("Skipping malformed JSON chunk:", jsonStr);
        }
      };

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;

        buffer += value;
        const lines = buffer.split("\n");
        buffer = lines.pop() || "";

        for (const line of lines) {
          processLine(line);
        }
      }

      if (buffer.trim()) {
        processLine(buffer);
      }
    } catch (e) {
      if (e.name !== "AbortError") {
        console.error(e);
      }
    } finally {
      setIsThinking(false);
      setIsStreaming(false);
      controller.current = null;
    }
  };

  const handleStop = () => {
    if (controller.current) {
      controller.current.abort();
      controller.current = null;
    }
    setIsThinking(false);
    setIsStreaming(false);
  };

  return (
    <div className="App">
      <div className="chat-dialog">
        <div className="display-chat" ref={chatContainerRef}>
          {!thinking && !displayText && (
            <div className="empty-state">Ask Nvidia anything to start streaming...</div>
          )}

          {thinking && (
            <div className="thinking-accordion">
              <button
                type="button"
                className="thinking-header"
                onClick={() => setIsThinkingOpen((prev) => !prev)}
              >
                <span className={`thinking-chevron ${isThinkingOpen ? 'open' : ''}`}>
                  ▸
                </span>
                <span className={isThinking ? 'thinking-shimmer' : 'thinking-done'}>
                  {isThinking
                    ? 'Thinking...'
                    : thoughtSeconds
                      ? `Thought for ${thoughtSeconds}s`
                      : 'Thought'}
                </span>
              </button>

              {isThinkingOpen && (
                <div className="thinking-content">
                  {thinking}
                  {isThinking && <span className="thinking-cursor" />}
                </div>
              )}
            </div>
          )}

          {displayText && (
            <div className="answer-box markdown-body">
              <ReactMarkdown
                components={{
                  code({ inline, className, children, ...props }) {
                    const match = /language-(\w+)/.exec(className || '');
                    const codeString = String(children).replace(/\n$/, '');
                    return !inline && match ? (
                      <CodeBlock language={match[1]} code={codeString} />
                    ) : (
                      <code className="inline-code" {...props}>
                        {children}
                      </code>
                    );
                  },
                }}
              >
                {displayText}
              </ReactMarkdown>
            </div>
          )}
        </div>

        <div className="input-wrapper">
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && handleSubmit()}
            className="chat"
            type="text"
            placeholder="Ask Nvidia..."
            disabled={isStreaming}
          />
          {isStreaming ? (
            <button onClick={handleStop} className="action-btn stop-btn">
              ■ Stop
            </button>
          ) : (
            <button
              onClick={handleSubmit}
              className="action-btn send-btn"
              disabled={!input.trim()}
            >
              Send ↑
            </button>
          )}
        </div>
      </div>
    </div>
  );
}

export default App;
