
import { useState, useEffect, useRef, type SubmitEvent } from 'react'
import { askQuestion, type ChatReply } from '../api'

type Message =
  | { role: 'user'; text: string }
  | { role: 'bot'; reply: ChatReply }
  | { role: 'error'; text: string }

export function Chat() {
  const [messages, setMessages] = useState<Message[]>([])
  const [question, setQuestion] = useState('')
  const [busy, setBusy] = useState(false)

  const chatRef = useRef<HTMLDivElement>(null)

  // Scroll to the latest question instead of the end of the answer
  useEffect(() => {
    const chat = chatRef.current

    if (!chat) return

    const userMessages = chat.querySelectorAll('[data-role="user"]')
    const latestQuestion = userMessages[userMessages.length - 1]

    if (!latestQuestion) return

    const top =
      chat.scrollTop +
      latestQuestion.getBoundingClientRect().top -
      chat.getBoundingClientRect().top -
      chat.clientTop

    chat.scrollTo({
      top,
      behavior: 'smooth',
    })
  }, [messages, busy])

  async function send(e: SubmitEvent<HTMLFormElement>) {
    e.preventDefault()

    const q = question.trim()

    if (!q || busy) return

    setQuestion('')
    setMessages((m) => [...m, { role: 'user', text: q }])
    setBusy(true)

    try {
      const reply = await askQuestion(q)

      setMessages((m) => [...m, { role: 'bot', reply }])
    } catch (err) {
      setMessages((m) => [
        ...m,
        {
          role: 'error',
          text: err instanceof Error ? err.message : String(err),
        },
      ])
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className="flex h-full min-h-0 flex-col gap-3 rounded-xl border bg-card p-4">
      <h2 className="shrink-0 font-semibold">Chat</h2>

      {/* Scrollable messages area */}
      <div
        ref={chatRef}
        className="custom-scrollbar flex min-h-0 flex-1 flex-col gap-2 overflow-y-auto pr-5"
      >
        {messages.length === 0 && (
          <p className="text-sm text-muted">
            Ask something about your documents.
          </p>
        )}

        {messages.map((m, i) =>
          m.role === 'bot' ? (
            <Answer key={i} reply={m.reply} />
          ) : m.role === 'user' ? (
            <p
              key={i}
              data-role="user"
              className="max-w-[90%] shrink-0 self-end break-words rounded-xl bg-primary px-3 py-2 text-white"
            >
              {m.text}
            </p>
          ) : (
            <p key={i} className="shrink-0 text-sm text-red-600">
              {m.text}
            </p>
          ),
        )}

        {busy && (
          <p className="shrink-0 text-sm text-muted">
            Thinking…
          </p>
        )}
      </div>

      {/* Message input */}
      <form className="flex shrink-0 gap-2" onSubmit={send}>
        <input
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="Ask something..."
          className="min-w-0 flex-1 rounded-lg border bg-soft px-3 py-2 outline-none transition-colors focus:border-primary"
        />

        <button
          type="submit"
          disabled={busy || !question.trim()}
          className="cursor-pointer rounded-lg bg-primary px-4 py-2 text-white transition-colors hover:bg-primary-hover disabled:cursor-not-allowed disabled:opacity-50"
        >
          Send
        </button>
      </form>
    </section>
  )
}

// Turns citation markers into clickable source chips
function Answer({ reply }: { reply: ChatReply }) {
  const [open, setOpen] = useState<number | null>(null)

  const parts = reply.answer.split(/(\[\d+\])/)
  const source = open === null ? null : reply.sources[open - 1]

  return (
    <div className="max-w-[90%] shrink-0 self-start break-words rounded-xl border bg-soft px-3 py-2">
      <p className="whitespace-pre-wrap">
        {parts.map((part, i) => {
          const n = part.match(/^\[(\d+)\]$/)?.[1]

          if (!n || !reply.sources[Number(n) - 1]) {
            return part
          }

          const active = open === Number(n)

          return (
            <button
              key={i}
              type="button"
              onClick={() => setOpen(active ? null : Number(n))}
              className={`mx-0.5 cursor-pointer rounded-full px-2 text-xs transition-colors ${
                active
                  ? 'bg-primary text-white'
                  : 'bg-chip text-chip-ink'
              }`}
            >
              {n}
            </button>
          )
        })}
      </p>

      {source && (
        <blockquote className="mt-2 border-l-4 border-primary pl-3 text-sm">
          <strong>
            [{open}] {source.title}
          </strong>

          <p className="mt-1 whitespace-pre-wrap text-muted">
            {source.content}
          </p>
        </blockquote>
      )}
    </div>
  )
}
