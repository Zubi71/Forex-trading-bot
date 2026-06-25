import { useState } from 'react'
import axios from 'axios'
import { Server, User, Key, CheckCircle } from 'lucide-react'
import { useStore } from '../store'

export default function BrokerSetup() {
  const [broker, setBroker] = useState('MT5')
  const [accountId, setAccountId] = useState('')
  const [password, setPassword] = useState('')
  const [server, setServer] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [success, setSuccess] = useState(false)

  const setBrokerConnected = useStore(state => state.setBrokerConnected)

  const handleConnect = async (e) => {
    e.preventDefault()
    setLoading(true)
    setError(null)
    setSuccess(false)
    try {
      await axios.post('http://localhost:8000/api/broker/connect', {
        broker_type: broker,
        account_id: accountId || 'simulated',
        password: password || 'simulated',
        server: server || null
      })
      setSuccess(true)
      // Brief pause so user sees the success message, then switch to Dashboard
      setTimeout(() => setBrokerConnected(true), 1200)
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to connect')
    }
    setLoading(false)
  }

  return (
    <div className="flex flex-col items-center justify-center min-h-screen bg-background">
      <div className="glassmorphism p-8 rounded-2xl w-full max-w-md shadow-2xl">
        <h2 className="text-3xl font-bold text-center mb-2 text-primary">Broker Setup</h2>
        <p className="text-textMuted text-center mb-8">Connect your broker to start trading</p>
        
        {error && <div className="bg-danger/20 text-danger p-3 rounded mb-4 text-sm text-center">{error}</div>}
        {success && (
          <div className="bg-success/20 text-success p-3 rounded mb-4 text-sm text-center flex items-center justify-center gap-2">
            <CheckCircle size={16} /> Connected! Loading dashboard...
          </div>
        )}

        <div className="flex gap-2 mb-6">
          {['MT5', 'MT4', 'QUOTEX'].map(b => (
            <button
              key={b}
              type="button"
              onClick={() => setBroker(b)}
              className={`flex-1 py-2 rounded-lg text-sm font-semibold transition-colors ${broker === b ? 'bg-primary text-background' : 'bg-surface text-textMuted hover:bg-surface/80'}`}
            >
              {b}
            </button>
          ))}
        </div>

        <form onSubmit={handleConnect} className="space-y-4">
          <div className="flex bg-surface rounded-lg items-center px-3 border border-white/5 focus-within:border-primary/50 transition-colors">
            <User className="w-5 h-5 text-textMuted" />
            <input 
              type="text" 
              value={accountId}
              onChange={(e) => setAccountId(e.target.value)}
              placeholder="Account ID (or simulated)" 
              className="w-full bg-transparent p-3 outline-none text-textMain"
              required
            />
          </div>

          <div className="flex bg-surface rounded-lg items-center px-3 border border-white/5 focus-within:border-primary/50 transition-colors">
            <Key className="w-5 h-5 text-textMuted" />
            <input 
              type="password" 
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Password (or simulated)" 
              className="w-full bg-transparent p-3 outline-none text-textMain"
              required
            />
          </div>

          {broker === 'MT5' && (
             <div className="flex bg-surface rounded-lg items-center px-3 border border-white/5 focus-within:border-primary/50 transition-colors">
              <Server className="w-5 h-5 text-textMuted" />
              <input 
                type="text" 
                value={server}
                onChange={(e) => setServer(e.target.value)}
                placeholder="Server (Optional)" 
                className="w-full bg-transparent p-3 outline-none text-textMain"
              />
            </div>
          )}

          <button 
            type="submit" 
            disabled={loading}
            className="w-full bg-primary text-background font-bold py-3 rounded-lg mt-4 hover:bg-primary/90 transition-colors"
          >
            {loading ? 'Connecting...' : 'Connect Broker'}
          </button>
        </form>
      </div>
    </div>
  )
}
