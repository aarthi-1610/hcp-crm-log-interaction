import React, { useState, useRef, useEffect } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import { sendChatMessage, addUserChatMessage } from '../store/interactionsSlice'

export default function ChatInteractionPanel() {
  const dispatch = useDispatch()
  const { chatHistory, chatLoading } = useSelector((s) => s.interactions)
  const [input, setInput] = useState('')
  const bottomRef = useRef(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [chatHistory])

  const handleSend = () => {
    if (!input.trim()) return
    dispatch(addUserChatMessage(input))
    dispatch(sendChatMessage({ message: input, rep_name: 'Field Rep' }))
    setInput('')
  }

  return (
    <div className="card">
      <h2 style={{ marginTop: 0, fontSize: 17 }}>Log Interaction (Chat with AI Agent)</h2>
      <div className="chat-window">
        {chatHistory.length === 0 && (
          <div style={{ color: '#999', fontSize: 14 }}>
            Try: "Met Dr. Kumar, cardiologist, discussed CardioPlus dosage, gave 2 samples, positive response, follow up next Tuesday"
          </div>
        )}
        {chatHistory.map((m, i) => (
          <div key={i} className={`chat-bubble ${m.role}`}>{m.text}</div>
        ))}
        {chatLoading && <div className="chat-bubble agent">Thinking...</div>}
        <div ref={bottomRef} />
      </div>
      <div className="chat-input-row">
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && handleSend()}
          placeholder="Describe your HCP interaction..."
        />
        <button className="submit-btn" onClick={handleSend}>Send</button>
      </div>
    </div>
  )
}
