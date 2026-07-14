import React, { useState } from 'react'
import { useDispatch } from 'react-redux'
import { createInteraction } from '../store/interactionsSlice'

const initialState = {
  hcp_name: '',
  hcp_specialty: '',
  interaction_type: 'Visit',
  topic_discussed: '',
  products_discussed: '',
  samples_given: '',
  sentiment: 'Neutral',
  follow_up_action: '',
}

export default function LogInteractionForm() {
  const dispatch = useDispatch()
  const [form, setForm] = useState(initialState)
  const [submitting, setSubmitting] = useState(false)

  const handleChange = (e) => {
    setForm({ ...form, [e.target.name]: e.target.value })
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setSubmitting(true)
    try {
      await dispatch(createInteraction(form)).unwrap()
      setForm(initialState)
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="card">
      <h2 style={{ marginTop: 0, fontSize: 17 }}>Log Interaction (Structured Form)</h2>
      <form onSubmit={handleSubmit}>
        <div className="form-grid">
          <div className="form-field">
            <label>HCP Name *</label>
            <input name="hcp_name" value={form.hcp_name} onChange={handleChange} required />
          </div>
          <div className="form-field">
            <label>Specialty</label>
            <input name="hcp_specialty" value={form.hcp_specialty} onChange={handleChange} />
          </div>
          <div className="form-field">
            <label>Interaction Type</label>
            <select name="interaction_type" value={form.interaction_type} onChange={handleChange}>
              <option>Visit</option>
              <option>Call</option>
              <option>Email</option>
              <option>Conference</option>
            </select>
          </div>
          <div className="form-field">
            <label>Sentiment</label>
            <select name="sentiment" value={form.sentiment} onChange={handleChange}>
              <option>Positive</option>
              <option>Neutral</option>
              <option>Negative</option>
            </select>
          </div>
          <div className="form-field full">
            <label>Topic Discussed</label>
            <textarea name="topic_discussed" value={form.topic_discussed} onChange={handleChange} />
          </div>
          <div className="form-field">
            <label>Products Discussed</label>
            <input name="products_discussed" value={form.products_discussed} onChange={handleChange} />
          </div>
          <div className="form-field">
            <label>Samples Given</label>
            <input name="samples_given" value={form.samples_given} onChange={handleChange} />
          </div>
          <div className="form-field full">
            <label>Follow-up Action</label>
            <input name="follow_up_action" value={form.follow_up_action} onChange={handleChange} />
          </div>
        </div>
        <button className="submit-btn" type="submit" disabled={submitting}>
          {submitting ? 'Saving...' : 'Save Interaction'}
        </button>
      </form>
    </div>
  )
}
