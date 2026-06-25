import { useEffect } from 'react'
import axios from 'axios'
import { onAuthStateChanged } from 'firebase/auth'
import { auth } from './firebase'
import BrokerSetup from './components/BrokerSetup'
import Dashboard from './components/Dashboard'
import LoginPage from './components/LoginPage'
import { useStore } from './store'

function App() {
  const { isAuthenticated, setUser, brokerConnected, setBrokerConnected, updateFromSocket } = useStore()

  useEffect(() => {
    // Sync Firebase Auth state with our store
    const unsubscribe = onAuthStateChanged(auth, (user) => {
      setUser(user)
    })

    // Check if backend is already connected to broker on page refresh
    const checkState = async () => {
      try {
        const res = await axios.get('http://localhost:8000/api/bot/state')
        if (res.data.broker_connected) {
          setBrokerConnected(true)
          updateFromSocket(res.data)
        }
      } catch (e) {
        console.error("Back-end not reachable")
      }
    }
    checkState()

    return () => unsubscribe()
  }, [])

  if (!isAuthenticated) {
    return <LoginPage />
  }

  return (
    <div className="text-textMain min-h-screen bg-background bg-[radial-gradient(ellipse_at_top,_var(--tw-gradient-stops))] from-surface via-background to-background">
      {brokerConnected ? <Dashboard /> : <BrokerSetup />}
    </div>
  )
}

export default App
