import React, { useState } from 'react'
import LogInteractionForm from './components/LogInteractionForm'
import ChatInteractionPanel from './components/ChatInteractionPanel'
import InteractionList from './components/InteractionList'

export default function App() {
  const [mode, setMode] = useState('form') // 'form' | 'chat'

  return (
    <div className="app-shell">
      <div className="header">
        <h1>HCP Interaction — Log Interaction Screen</h1>
      </div>

      <div className="tabs">
        <button className={`tab-btn ${mode === 'form' ? 'active' : ''}`} onClick={() => setMode('form')}>
          Structured Form
        </button>
        <button className={`tab-btn ${mode === 'chat' ? 'active' : ''}`} onClick={() => setMode('chat')}>
          Chat with AI Agent
        </button>
      </div>

      {mode === 'form' ? <LogInteractionForm /> : <ChatInteractionPanel />}

      <InteractionList />
    </div>
  )
}
