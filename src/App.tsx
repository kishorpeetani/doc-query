
import { useState } from 'react'
import { Documents } from './components/Documents'
import { Chat } from './components/Chat'

export default function App() {
  const [showDocuments, setShowDocuments] = useState(false)

  return (
    <div className="h-dvh overflow-hidden bg-page text-ink">
      <div className="mx-auto flex h-[95%] max-w-7xl flex-col p-3 md:h-[85%] md:p-4">

        <h1 className="mb-3 shrink-0 text-xl font-bold">
          DocQuery
        </h1>

        <main className="flex min-h-0 flex-1 flex-col gap-3 md:grid md:grid-cols-3 md:grid-rows-[minmax(0,1fr)] md:gap-4">

          {/* Mobile documents toggle */}
          <button
            type="button"
            aria-expanded={showDocuments}
            aria-controls="documents-panel"
            onClick={() => setShowDocuments(!showDocuments)}
            className="flex shrink-0 cursor-pointer items-center justify-between rounded-xl border bg-card px-4 py-3 transition-colors hover:border-primary md:hidden"
          >
            <span className="font-medium">Documents</span>

            <span className="text-sm text-primary">
              {showDocuments ? 'Hide ▲' : 'Show ▼'}
            </span>
          </button>

          {/* Documents panel */}
          <div
            id="documents-panel"
            className={`custom-scrollbar max-h-[30dvh] shrink-0 overflow-y-auto md:block md:max-h-full ${
              showDocuments ? 'block' : 'hidden'
            }`}
          >
            <Documents />
          </div>

          {/* Chat panel */}
          <div className="min-h-0 min-w-0 flex-1 md:col-span-2">
            <Chat />
          </div>

        </main>
      </div>
    </div>
  )
}
