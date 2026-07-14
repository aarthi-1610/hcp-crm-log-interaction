import React, { useEffect } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import { fetchInteractions } from '../store/interactionsSlice'

export default function InteractionList() {
  const dispatch = useDispatch()
  const { list, status } = useSelector((s) => s.interactions)

  useEffect(() => {
    dispatch(fetchInteractions())
  }, [dispatch])

  return (
    <div className="card interaction-list">
      <h2 style={{ marginTop: 0, fontSize: 17 }}>Recent Interactions</h2>
      {status === 'loading' && <p>Loading...</p>}
      {list.length === 0 && status !== 'loading' && <p style={{ color: '#999' }}>No interactions logged yet.</p>}
      {list.map((item) => (
        <div key={item.id} className="interaction-item">
          <strong>{item.hcp_name}</strong> — {item.interaction_type} — {item.sentiment}
          <div>{item.ai_summary || item.topic_discussed}</div>
          <div className="meta">#{item.id} · {new Date(item.interaction_date).toLocaleString()}</div>
        </div>
      ))}
    </div>
  )
}
