import { createSlice, createAsyncThunk } from '@reduxjs/toolkit'
import axios from 'axios'

const API_BASE = import.meta.env.VITE_API_BASE || 'http://localhost:8000'

export const fetchInteractions = createAsyncThunk('interactions/fetchAll', async () => {
  const res = await axios.get(`${API_BASE}/interactions`)
  return res.data
})

export const createInteraction = createAsyncThunk('interactions/create', async (payload) => {
  const res = await axios.post(`${API_BASE}/interactions`, payload)
  return res.data
})

export const sendChatMessage = createAsyncThunk('interactions/chat', async ({ message, rep_name }, { dispatch }) => {
  const res = await axios.post(`${API_BASE}/chat`, { message, rep_name })
  // Refresh the interaction list so anything the AI just logged/edited shows up immediately
  dispatch(fetchInteractions())
  return res.data
})

const interactionsSlice = createSlice({
  name: 'interactions',
  initialState: {
    list: [],
    status: 'idle',
    chatHistory: [],
    chatLoading: false,
  },
  reducers: {
    addUserChatMessage(state, action) {
      state.chatHistory.push({ role: 'user', text: action.payload })
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(fetchInteractions.pending, (state) => {
        state.status = 'loading'
      })
      .addCase(fetchInteractions.fulfilled, (state, action) => {
        state.status = 'succeeded'
        state.list = action.payload
      })
      .addCase(createInteraction.fulfilled, (state, action) => {
        state.list.unshift(action.payload)
      })
      .addCase(sendChatMessage.pending, (state) => {
        state.chatLoading = true
      })
      .addCase(sendChatMessage.fulfilled, (state, action) => {
        state.chatLoading = false
        state.chatHistory.push({ role: 'agent', text: action.payload.reply })
      })
      .addCase(sendChatMessage.rejected, (state) => {
        state.chatLoading = false
        state.chatHistory.push({ role: 'agent', text: 'Sorry, something went wrong.' })
      })
  },
})

export const { addUserChatMessage } = interactionsSlice.actions
export default interactionsSlice.reducer
