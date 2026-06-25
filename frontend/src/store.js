import { create } from 'zustand'

export const useStore = create((set) => ({
  brokerConnected: false,
  balance: 0.0,
  equity: 0.0,
  botRunning: false,
  currentSignal: 'NO TRADE',
  currentSymbol: 'XAUUSD',
  activeTrades: [],
  closedTrades: [],
  
  isAuthenticated: false,
  user: null,
  
  setBrokerConnected: (val) => set({ brokerConnected: val }),
  setBalance: (val) => set({ balance: val }),
  setEquity: (val) => set({ equity: val }),
  setBotRunning: (val) => set({ botRunning: val }),
  setCurrentSignal: (val) => set({ currentSignal: val }),
  setActiveTrades: (trades) => set({ activeTrades: trades }),
  setUser: (user) => set({ user: user, isAuthenticated: !!user }),
  login: () => set({ isAuthenticated: true }),
  logout: () => set({ isAuthenticated: false, user: null }),
  
  updateFromSocket: (data) => set({
    brokerConnected: data.broker_connected,
    balance: data.balance,
    equity: data.equity,
    botRunning: data.running,
    currentSignal: data.current_signal,
    currentSymbol: data.current_symbol || 'XAUUSD',
    activeTrades: data.active_trades || [],
    closedTrades: data.closed_trades || []
  })
}))
