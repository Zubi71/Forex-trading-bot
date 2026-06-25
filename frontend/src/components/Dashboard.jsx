import { useEffect, useState, useRef, memo } from 'react'
import axios from 'axios'
import { Activity, DollarSign, Power, PowerOff, AlertTriangle, CheckCircle, LogOut } from 'lucide-react'
import { auth } from '../firebase'
import { signOut } from 'firebase/auth'
import { useStore } from '../store'

const TradingViewWidget = memo(({ symbol }) => {
  const container = useRef();
  
  useEffect(() => {
    if (!container.current) return;

    // Clear previous widget content
    container.current.innerHTML = '';
    
    const widgetContainer = document.createElement('div');
    widgetContainer.className = 'tradingview-widget-container__widget';
    widgetContainer.style.height = '100%';
    widgetContainer.style.width = '100%';
    container.current.appendChild(widgetContainer);

    // Map internal symbol to TradingView symbol
    const tvSymbol = symbol === 'BTCUSD' ? 'BINANCE:BTCUSDT' : 'FX_IDC:XAUUSD';

    const script = document.createElement("script");
    script.src = "https://s.tradingview.com/external-embedding/embed-widget-advanced-chart.js";
    script.type = "text/javascript";
    script.async = true;
    script.innerHTML = JSON.stringify({
      "autosize": true,
      "symbol": tvSymbol,
      "interval": "1",
      "timezone": "Etc/UTC",
      "theme": "dark",
      "style": "1",
      "locale": "en",
      "backgroundColor": "rgba(10, 10, 15, 1)", 
      "gridColor": "rgba(255, 215, 0, 0.05)",
      "allow_symbol_change": true,
      "calendar": false,
      "support_host": "https://www.tradingview.com"
    });
    
    container.current.appendChild(script);
    
    return () => {
        if (container.current) container.current.innerHTML = '';
    };
  }, [symbol]);

  return (
    <div className="tradingview-widget-container" ref={container} style={{ height: "100%", width: "100%" }}>
      <div className="tradingview-widget-container__widget"></div>
    </div>
  );
});

export default function Dashboard() {
  const { 
    balance, equity, botRunning, currentSignal, currentSymbol, activeTrades, closedTrades,
    updateFromSocket, setBotRunning, setBrokerConnected, logout
  } = useStore()

  const [mode, setMode] = useState('safe')
  const [activeTab, setActiveTab] = useState('trades') // 'trades' or 'history'
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    const ws = new WebSocket('ws://localhost:8000/ws')
    ws.onmessage = (event) => {
      const data = JSON.parse(event.data)
      updateFromSocket(data)
    }
    return () => ws.close()
  }, [])

  const toggleBot = async () => {
    setLoading(true)
    try {
      if (botRunning) {
        await axios.post(`http://localhost:8000/api/bot/stop`)
      } else {
        await axios.post(`http://localhost:8000/api/bot/start`, { mode: mode })
      }
      setBotRunning(!botRunning)
    } catch (e) {
      console.error(e)
      alert(e.response?.data?.detail || "Failed to start bot. Check connection.")
    }
    setLoading(false)
  }

  const handleDisconnect = async () => {
    try {
      await axios.post('http://localhost:8000/api/broker/disconnect')
      setBrokerConnected(false)
    } catch(e) {
      console.error(e)
    }
  }

  const handleLogout = async () => {
    if (confirm('Are you sure you want to logout?')) {
      try {
        await signOut(auth)
      } catch (err) {
        console.error("Logout failed", err)
      }
    }
  }

  const getSignalColor = () => {
    if (currentSignal === 'BUY') return 'text-success'
    if (currentSignal === 'SELL') return 'text-danger'
    return 'text-textMuted'
  }

  // Derived calculations
  const floatingPL = equity - balance;
  const isProfit = floatingPL >= 0;

  // History calculations
  const today = new Date().toLocaleDateString();
  const todayTrades = (closedTrades || []).filter(t => {
      if (!t.time_close) return false;
      return new Date(t.time_close).toLocaleDateString() === today;
  });
  const todayPL = todayTrades.reduce((acc, t) => acc + t.profit, 0);

  return (
    <div className="min-h-screen p-6 text-textMain bg-background">
      {/* Header */}
      <header className="flex flex-col md:flex-row justify-between items-center mb-6 glassmorphism p-5 rounded-xl border border-primary/20 shadow-[0_0_30px_rgba(255,215,0,0.1)]">
        <div className="flex items-center gap-4 mb-4 md:mb-0">
          <div className="w-12 h-12 rounded-full bg-primary/20 border border-primary flex items-center justify-center shadow-[0_0_15px_rgba(255,215,0,0.3)]">
            <Activity className="text-primary font-bold w-6 h-6" />
          </div>
          <div>
             <h1 className="text-2xl font-bold tracking-wider m-0 text-white">
               {currentSymbol} <span className="text-primary">{currentSymbol === 'BTCUSD' ? 'CRYPTO TITAN' : 'GOLD HUNTER'}</span>
             </h1>
             <p className="text-xs text-textMuted flex items-center gap-1 mt-1">
               <span className={`w-2 h-2 rounded-full ${currentSymbol === 'BTCUSD' ? 'bg-primary' : 'bg-success'} animate-pulse`}></span>
               {currentSymbol === 'BTCUSD' ? 'Weekend Crypto Engine Active' : 'Multi-Timeframe Engine Active (M1, M5, M15)'}
             </p>
          </div>
        </div>
        
        <div className="flex items-center gap-4">
          <select 
             value={mode} 
             onChange={(e) => setMode(e.target.value)} 
             disabled={botRunning}
             className="bg-surface border border-white/10 rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-primary/50 transition-colors disabled:opacity-50"
          >
             <option value="safe">Safe Mode</option>
             <option value="aggressive">Aggressive Mode</option>
          </select>
          <button 
            onClick={toggleBot}
            disabled={loading}
            className={`flex items-center gap-2 px-6 py-2 rounded-lg font-bold transition-all shadow-lg hover:scale-105 active:scale-95 disabled:opacity-70 disabled:hover:scale-100 ${botRunning ? 'bg-danger text-white shadow-danger/20' : 'bg-success text-white shadow-success/20'}`}
          >
            {loading ? <Activity className="animate-spin w-5 h-5" /> : (botRunning ? <PowerOff size={18} /> : <Power size={18} />)}
            {botRunning ? 'STOP BOT' : 'START BOT'}
          </button>
          
          <button onClick={handleDisconnect} className="bg-surface/50 border border-white/10 px-4 py-2 rounded-lg text-textMuted hover:text-white hover:bg-surface transition-colors">
            Disconnect
          </button>

          <button 
            onClick={handleLogout}
            className="w-10 h-10 flex items-center justify-center rounded-lg bg-surface/50 border border-white/10 text-textMuted hover:text-danger hover:border-danger/30 transition-all"
            title="Logout from Terminal"
          >
            <LogOut size={20} />
          </button>
        </div>
      </header>

      {/* Main Content Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
        
        {/* Left Stats Column (1 col) */}
        <div className="space-y-6 lg:col-span-1 flex flex-col">
          {/* Account Card */}
          <div className="glassmorphism p-6 rounded-xl relative overflow-hidden border border-primary/20 shadow-[0_0_20px_rgba(255,215,0,0.1)] group flex-1">
             <div className="absolute -top-4 -right-4 p-4 opacity-5 group-hover:opacity-10 transition-opacity">
               <DollarSign size={120} className="text-primary" />
             </div>
             
             <div className="mb-6 relative z-10">
               <p className="text-textMuted text-xs uppercase tracking-wider font-semibold mb-1">Account Balance</p>
               <h2 className="text-4xl font-bold font-mono tracking-tight text-white">
                 <span className="text-primary">$</span>{(balance || 0).toLocaleString(undefined, {minimumFractionDigits: 2, maximumFractionDigits: 2})}
               </h2>
             </div>
             
             <div className="relative z-10 pt-4 border-t border-white/5">
               <p className="text-textMuted text-xs uppercase tracking-wider font-semibold mb-1">Current Equity</p>
               <div className="flex items-baseline gap-3">
                  <h3 className="text-2xl font-bold font-mono tracking-tight text-white">${(equity || 0).toLocaleString(undefined, {minimumFractionDigits: 2, maximumFractionDigits: 2})}</h3>
                  {(activeTrades || []).length > 0 && (
                     <span className={`text-sm font-bold font-mono ${isProfit ? 'text-success' : 'text-danger'} flex items-center gap-1 bg-black/20 px-2 py-0.5 rounded`}>
                       {isProfit ? '+' : ''}{floatingPL.toFixed(2)}
                     </span>
                  )}
               </div>
             </div>
          </div>

          {/* AI Signal Card */}
          <div className="glassmorphism p-6 rounded-xl border border-primary/20 shadow-[0_0_20px_rgba(255,215,0,0.05)] flex flex-col justify-center items-center flex-1 min-h-[160px] relative overflow-hidden">
             <div className="absolute top-0 left-0 w-full h-1 bg-gradient-to-r from-transparent via-primary/30 to-transparent"></div>
             <p className="text-textMuted text-xs uppercase tracking-wider font-semibold mb-2">Market Sentiment</p>
             <h2 className={`text-4xl font-black tracking-widest ${getSignalColor()} drop-shadow-[0_0_10px_rgba(var(--signal-glow),0.5)] transition-all duration-500`}>
               {currentSignal}
             </h2>
             <div className="mt-4 flex gap-2 h-1.5 w-full max-w-[120px] bg-white/5 rounded-full overflow-hidden">
                 {currentSignal === 'BUY' && <div className="h-full bg-success animate-pulse w-full"></div>}
                 {currentSignal === 'SELL' && <div className="h-full bg-danger animate-pulse w-full"></div>}
                 {currentSignal === 'NO TRADE' && <div className="h-full bg-white/10 w-1/2 mx-auto"></div>}
             </div>
          </div>
        </div>

        {/* Center Chart Area (3 cols) */}
        <div className="lg:col-span-3 glassmorphism rounded-xl flex flex-col h-[500px] border border-white/5 shadow-lg overflow-hidden">
          <div className="p-4 border-b border-white/5 flex justify-between items-center bg-surface/30">
             <h3 className="font-semibold flex items-center gap-2">
                <Activity size={18} className="text-primary"/>
                Live {currentSymbol} Chart
             </h3>
             <span className="text-xs px-2 py-1 bg-surface rounded-md border border-white/10 text-textMuted">TradingView Integration</span>
          </div>
          <div className="flex-1 bg-[#131722] relative">
             <TradingViewWidget symbol={currentSymbol} />
          </div>
        </div>

        {/* Bottom Trades/History Area (Full Width) */}
        <div className="lg:col-span-4 glassmorphism rounded-xl border border-white/5 shadow-lg overflow-hidden flex flex-col min-h-[400px]">
           {/* Tabs Header */}
           <div className="flex border-b border-white/5 bg-surface/30">
              <button 
                 onClick={() => setActiveTab('trades')}
                 className={`px-8 py-4 font-semibold text-sm transition-all relative ${activeTab === 'trades' ? 'text-white' : 'text-textMuted hover:text-white/80'}`}
              >
                 Active Trades
                 <span className="ml-2 bg-white/10 px-2 py-0.5 rounded-full text-xs">{(activeTrades || []).length}</span>
                 {activeTab === 'trades' && <div className="absolute bottom-0 left-0 w-full h-0.5 bg-primary shadow-[0_0_8px_rgba(var(--color-primary),0.8)]"></div>}
              </button>
              <button 
                 onClick={() => setActiveTab('history')}
                 className={`px-8 py-4 font-semibold text-sm transition-all relative ${activeTab === 'history' ? 'text-white' : 'text-textMuted hover:text-white/80'}`}
              >
                 Trade History
                 {activeTab === 'history' && <div className="absolute bottom-0 left-0 w-full h-0.5 bg-primary shadow-[0_0_8px_rgba(var(--color-primary),0.8)]"></div>}
              </button>
           </div>
           
           {/* Tab Content */}
           <div className="flex-1 overflow-x-auto relative flex flex-col">
             {activeTab === 'trades' && (
                <div className="flex flex-col flex-1 animate-in fade-in duration-300">
                  <div className="flex-1">
                     <table className="w-full text-left whitespace-nowrap">
                       <thead className="sticky top-0 bg-surface/80 backdrop-blur-md z-10">
                         <tr className="border-b border-white/5 text-textMuted text-xs uppercase tracking-wider">
                           <th className="px-6 py-4 font-medium">Symbol</th>
                           <th className="px-6 py-4 font-medium">Type</th>
                           <th className="px-6 py-4 font-medium">Volume</th>
                           <th className="px-6 py-4 font-medium">Entry Price</th>
                           <th className="px-6 py-4 font-medium">SL / TP</th>
                           <th className="px-6 py-4 font-medium text-right">Floating P/L</th>
                         </tr>
                       </thead>
                       <tbody>
                         {(!activeTrades || activeTrades.length === 0) ? (
                           <tr>
                             <td colSpan="6" className="py-16 text-center text-textMuted">
                                <div className="flex flex-col items-center justify-center opacity-50">
                                   <Activity className="w-12 h-12 mb-3" />
                                   <p>No active positions right now</p>
                                </div>
                             </td>
                           </tr>
                         ) : (
                           activeTrades.map((t, i) => (
                             <tr key={t.id || i} className="border-b border-white/5 hover:bg-white/[0.02] transition-colors">
                               <td className="px-6 py-4 font-bold text-white">{t.symbol}</td>
                               <td className="px-6 py-4">
                                 <span className={`px-2 py-1 rounded text-xs font-bold ${t.action === 'BUY' ? 'bg-success/20 text-success' : 'bg-danger/20 text-danger'}`}>
                                   {t.action}
                                 </span>
                               </td>
                               <td className="px-6 py-4 font-mono">{(t.lot_size || 0).toFixed(2)}</td>
                               <td className="px-6 py-4 font-mono">{(t.entry_price || 0).toFixed(3)}</td>
                               <td className="px-6 py-4 font-mono text-sm opacity-70">
                                 <span className="text-danger">{(t.sl || 0).toFixed(3)}</span> <span className="opacity-30 mx-1">/</span> <span className="text-success">{(t.tp || 0).toFixed(3)}</span>
                               </td>
                               <td className={`px-6 py-4 font-mono text-right font-bold ${t.profit >= 0 ? 'text-success' : 'text-danger'}`}>
                                 {t.profit >= 0 ? '+' : ''}${(t.profit || 0).toFixed(2)}
                               </td>
                             </tr>
                           ))
                         )}
                       </tbody>
                     </table>
                  </div>
                  {/* Summary Bar */}
                  <div className="bg-surface/50 border-t border-white/5 p-4 flex justify-between items-center text-sm sticky bottom-0 mt-auto">
                     <div className="flex gap-6">
                        <span className="text-textMuted">Total Positions: <span className="text-white font-mono">{(activeTrades || []).length}</span></span>
                        <span className="text-textMuted">Balance: <span className="text-white font-mono">${(balance || 0).toFixed(2)}</span></span>
                     </div>
                     <div className="flex gap-6 items-center">
                        <span className="text-textMuted">Equity: <span className="text-white font-mono">${(equity || 0).toFixed(2)}</span></span>
                        <div className={`px-4 py-1.5 rounded-lg font-bold font-mono flex items-center gap-2 ${isProfit ? 'bg-success/20 text-success' : 'bg-danger/20 text-danger'}`}>
                           Floating P/L: {isProfit ? '+' : ''}${floatingPL.toFixed(2)}
                        </div>
                     </div>
                  </div>
                </div>
             )}

             {activeTab === 'history' && (
                <div className="flex flex-col flex-1 animate-in fade-in duration-300">
                  <div className="flex-1 overflow-y-auto">
                     <table className="w-full text-left whitespace-nowrap">
                       <thead className="sticky top-0 bg-surface/80 backdrop-blur-md z-10">
                         <tr className="border-b border-white/5 text-textMuted text-xs uppercase tracking-wider">
                           <th className="px-6 py-4 font-medium">Time (Close)</th>
                           <th className="px-6 py-4 font-medium">Symbol</th>
                           <th className="px-6 py-4 font-medium">Type</th>
                           <th className="px-6 py-4 font-medium">Volume</th>
                           <th className="px-6 py-4 font-medium">Entry</th>
                           <th className="px-6 py-4 font-medium">Exit</th>
                           <th className="px-6 py-4 font-medium text-right">Profit</th>
                         </tr>
                       </thead>
                       <tbody>
                         {(!closedTrades || closedTrades.length === 0) ? (
                           <tr>
                             <td colSpan="7" className="py-16 text-center text-textMuted">
                                <div className="flex flex-col items-center justify-center opacity-50">
                                   <CheckCircle className="w-12 h-12 mb-3" />
                                   <p>No trading history available</p>
                                </div>
                             </td>
                           </tr>
                         ) : (
                           closedTrades.map((t, i) => (
                             <tr key={t.id || i} className="border-b border-white/5 hover:bg-white/[0.02] transition-colors">
                               <td className="px-6 py-4 font-mono text-sm opacity-80">{t.time_close ? t.time_close.split('.')[0] : '-'}</td>
                               <td className="px-6 py-4 font-bold text-white">{t.symbol}</td>
                               <td className="px-6 py-4">
                                 <span className={`px-2 py-1 rounded text-xs font-bold ${t.action === 'BUY' ? 'bg-success/20 text-success' : 'bg-danger/20 text-danger'}`}>
                                   {t.action}
                                 </span>
                               </td>
                               <td className="px-6 py-4 font-mono">{(t.lot_size || 0).toFixed(2)}</td>
                               <td className="px-6 py-4 font-mono">{(t.entry_price || 0) > 0 ? (t.entry_price || 0).toFixed(3) : '-'}</td>
                               <td className="px-6 py-4 font-mono">{(t.exit_price || 0).toFixed(3)}</td>
                               <td className={`px-6 py-4 font-mono text-right font-bold ${t.profit >= 0 ? 'text-success' : 'text-danger'}`}>
                                 {t.profit >= 0 ? '+' : ''}${(t.profit || 0).toFixed(2)}
                               </td>
                             </tr>
                           ))
                         )}
                       </tbody>
                     </table>
                  </div>
                  {/* History Summary Bar */}
                  <div className="bg-surface/50 border-t border-white/5 p-4 flex justify-between items-center text-sm sticky bottom-0 mt-auto">
                     <span className="text-textMuted">Total Trades Today: <span className="text-white font-mono">{todayTrades.length}</span></span>
                     <div className="flex gap-4 items-center">
                        <span className="text-textMuted">Today's P/L:</span>
                        <div className={`px-4 py-1.5 rounded-lg font-bold font-mono ${todayPL >= 0 ? 'bg-success/20 text-success' : 'bg-danger/20 text-danger'}`}>
                           {todayPL >= 0 ? '+' : ''}${todayPL.toFixed(2)}
                        </div>
                     </div>
                  </div>
                </div>
             )}
           </div>
        </div>

      </div>
    </div>
  )
}
