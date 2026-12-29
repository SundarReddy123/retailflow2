import { useEffect, useState } from 'react'
import './App.css'

const money = n => '₹' + Number(n).toLocaleString('en-IN', { minimumFractionDigits: 2 })

async function api(path, body) {
  const token = sessionStorage.getItem('access')
  const res = await fetch('/api/' + path, {
    method: body ? 'POST' : 'GET',
    headers: { 'Content-Type': 'application/json', ...(token && { Authorization: 'Bearer ' + token }) },
    body: body && JSON.stringify(body),
  })
  if (res.status === 401 && token) { sessionStorage.clear(); location.reload() }
  const data = await res.json().catch(() => ({}))
  if (!res.ok) throw new Error(Object.values(data).flat().join(' ') || 'Request failed (' + res.status + ')')
  return data
}
const signOut = () => { sessionStorage.clear(); location.reload() }

function Login({ done }) {
  const [error, setError] = useState('')
  async function submit(e) {
    e.preventDefault()
    try {
      const t = await api('token/', Object.fromEntries(new FormData(e.target)))
      sessionStorage.setItem('access', t.access)
      done()
    } catch (err) { setError(err.message) }
  }
  return (
    <form className="login" onSubmit={submit}>
      <h1>RetailFlow</h1>
      <input name="username" placeholder="Username" required />
      <input name="password" type="password" placeholder="Password" required />
      <button>Sign in</button>
      <p className="error">{error}</p>
    </form>
  )
}

function Table({ head, rows }) {
  if (!rows.length) return <p>Nothing here yet.</p>
  return (
    <div className="scroll"><table>
      <thead><tr>{head.map(h => <th key={h}>{h}</th>)}</tr></thead>
      <tbody>{rows.map((r, i) => <tr key={i}>{r.map((c, j) => <td key={j}>{c}</td>)}</tr>)}</tbody>
    </table></div>
  )
}

function Billing({ branch, products, stock, refresh }) {
  const [cart, setCart] = useState({})
  const [code, setCode] = useState('')
  const [pay, setPay] = useState('cash')
  const [msg, setMsg] = useState('')
  const [busy, setBusy] = useState(false)
  const lines = products.filter(p => cart[p.id])
  const total = lines.reduce((s, p) => s + p.price * cart[p.id], 0)
  const set = (id, q) => setCart(c => ({ ...c, [id]: Math.max(0, q) }))

  function scan(e) {
    e.preventDefault()
    const p = products.find(p => p.barcode === code.trim())
    if (p) set(p.id, (cart[p.id] || 0) + 1)
    setMsg(p ? '' : 'No product with barcode ' + code)
    setCode('')
  }
  async function checkout() {
    setBusy(true)
    try {
      const sale = await api('sales/sales/', { branch, payment_method: pay,
        items: lines.map(p => ({ product: p.id, quantity: cart[p.id] })) })
      setCart({}); setMsg(`Bill #${sale.id} saved: ${money(sale.total_amount)}`); refresh()
    } catch (err) { setMsg(err.message) }
    setBusy(false)
  }
  return (
    <>
      <div className="till"><span>Total</span><strong>{money(total)}</strong></div>
      <form onSubmit={scan}><input autoFocus value={code} onChange={e => setCode(e.target.value)} placeholder="Scan or type a barcode, then Enter" /></form>
      <Table head={['Item', 'Price', 'Quantity', 'Amount']} rows={lines.map(p => [p.name, money(p.price),
        <input type="number" min="0" value={cart[p.id]} onChange={e => set(p.id, +e.target.value)} />, money(p.price * cart[p.id])])} />
      <select value={pay} onChange={e => setPay(e.target.value)}>
        <option value="cash">Cash</option><option value="card">Card</option><option value="upi">UPI</option>
      </select>{' '}
      <button onClick={checkout} disabled={!lines.length || busy}>Save bill</button>
      <p role="status">{msg}</p>
      <h2>Products</h2>
      <Table head={['Product', 'In stock', '']} rows={products.map(p => [p.name,
        stock.find(s => s.product === p.id)?.quantity ?? 0,
        <button onClick={() => set(p.id, (cart[p.id] || 0) + 1)}>Add</button>])} />
    </>
  )
}

function Shop({ me }) {
  const [branchId, setBranch] = useState(me.branches[0]?.id)
  const [tab, setTab] = useState('')
  const [data, setData] = useState({ products: [], stock: [], sales: [] })
  const [error, setError] = useState('')
  const [tick, setTick] = useState(0)
  useEffect(() => {
    Promise.all(['inventory/products/', 'inventory/stock/', 'sales/sales/'].map(p => api(p)))
      .then(([products, stock, sales]) => setData({ products, stock, sales }))
      .catch(e => setError(e.message))
  }, [tick])
  const branch = me.branches.find(b => b.id === branchId)
  if (!branch) return <main><p>Your account has no branch yet. Add a role in Django admin.</p><button onClick={signOut}>Sign out</button></main>
  const canBill = branch.roles.some(r => r === 'manager' || r === 'cashier')
  const tabs = [...(canBill ? ['Billing'] : []), 'Stock', 'Sales']
  const view = tabs.includes(tab) ? tab : tabs[0]
  const products = data.products.filter(p => p.chain === branch.chain)
  const stock = data.stock.filter(s => s.branch === branch.id)
  const sales = data.sales.filter(s => s.branch === branch.id)
  return (
    <>
      <header>
        <b>RetailFlow</b>
        <select value={branch.id} onChange={e => setBranch(+e.target.value)}>
          {me.branches.map(b => <option key={b.id} value={b.id}>{b.name}</option>)}
        </select>
        <nav>{tabs.map(t => <button key={t} aria-current={t === view} onClick={() => setTab(t)}>{t}</button>)}</nav>
        <button onClick={signOut}>Sign out</button>
      </header>
      <main>
        <p className="error">{error}</p>
        {view === 'Billing' && <Billing key={branch.id} branch={branch.id} products={products} stock={stock} refresh={() => setTick(tick + 1)} />}
        {view === 'Stock' && <Table head={['Product', 'Barcode', 'Quantity', 'Status']} rows={stock.map(s => {
          const p = products.find(p => p.id === s.product)
          return [p?.name, p?.barcode, s.quantity, s.quantity <= s.low_stock_threshold ? <span className="error">Low</span> : 'OK']
        })} />}
        {view === 'Sales' && <>
          <h2>{sales.length} bills, {money(sales.reduce((t, s) => t + +s.total_amount, 0))}</h2>
          <Table head={['Bill', 'Date', 'Paid by', 'Total']} rows={sales.map(s => [s.id, new Date(s.created_at).toLocaleString('en-IN'), s.payment_method, money(s.total_amount)])} />
        </>}
      </main>
    </>
  )
}

export default function App() {
  const [me, setMe] = useState(null)
  const load = () => api('accounts/me/').then(setMe).catch(() => {})
  useEffect(() => { if (sessionStorage.getItem('access')) load() }, [])
  return me ? <Shop me={me} /> : <Login done={load} />
}
