import { useEffect, useState } from 'react'
import './App.css'

const money = n => '₹' + Number(n).toLocaleString('en-IN', { minimumFractionDigits: 2 })

async function api(path, body, method) {
  const token = sessionStorage.getItem('access')
  const res = await fetch('/api/' + path, {
    method: method || (body ? 'POST' : 'GET'),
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

async function downloadInvoice(id) {
  const res = await fetch(`/api/sales/sales/${id}/invoice/`, {
    headers: { Authorization: 'Bearer ' + sessionStorage.getItem('access') } })
  if (!res.ok) return alert('Could not download the invoice. Sign in again and retry.')
  const link = document.createElement('a')
  link.href = URL.createObjectURL(await res.blob())
  link.download = `invoice-${id}.pdf`
  link.click()
  URL.revokeObjectURL(link.href)
}

function Dashboard({ branch }) {
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  useEffect(() => {
    api('sales/sales/summary/?branch=' + branch).then(setData).catch(e => setError(e.message))
  }, [branch])
  if (!data) return <p>{error || 'Loading…'}</p>
  const most = Math.max(1, ...data.top_products.map(p => p.sold))
  return (
    <>
      <div className="till"><span>{data.bills} bills</span><strong>{money(data.revenue || 0)}</strong></div>
      <h2>Payments</h2>
      <Table head={['Method', 'Total']} rows={data.payments.map(p => [p.payment_method, money(p.total)])} />
      <h2>Top products</h2>
      <Table head={['Product', 'Units sold', '']} rows={data.top_products.map(p => [p.product__name, p.sold,
        <div className="bar" style={{ width: (p.sold / most) * 100 + '%' }} />])} />
    </>
  )
}

function Orders({ branch, products, refresh }) {
  const [orders, setOrders] = useState([])
  const [suppliers, setSuppliers] = useState([])
  const [msg, setMsg] = useState('')
  const canWrite = branch.roles.some(r => r === 'manager' || r === 'branch_admin')
  const canApprove = branch.roles.includes('branch_admin')
  const load = () => Promise.all([api('suppliers/purchase-orders/'), api('suppliers/suppliers/')])
    .then(([o, s]) => {
      setOrders(o.filter(x => x.branch === branch.id).reverse())
      setSuppliers(s.filter(x => x.chain === branch.chain))
    }).catch(e => setMsg(e.message))
  useEffect(() => { load() }, [])

  async function run(action) {
    setMsg('')
    try { await action(); await load() } catch (e) { setMsg(e.message) }
  }
  const addItem = (order, f) => api('suppliers/purchase-order-items/', {
    purchase_order: order, product: f.product, quantity_ordered: f.quantity, unit_price: f.price })
  function submit(e, action) {
    e.preventDefault()
    const form = e.target
    run(async () => { await action(Object.fromEntries(new FormData(form))); form.reset() })
  }
  const move = (o, status) => run(async () => {
    await api(`suppliers/purchase-orders/${o.id}/`, { status }, 'PATCH')
    if (status === 'received') refresh()
  })
  const name = (list, id) => list.find(x => x.id === id)?.name
  const lineFields = (
    <>
      <select name="product" required>{products.map(p => <option key={p.id} value={p.id}>{p.name}</option>)}</select>
      <input name="quantity" type="number" min="1" placeholder="Quantity" required />
      <input name="price" type="number" min="0" step="0.01" placeholder="Cost per unit" required />
    </>
  )
  return (
    <>
      <p className="error" role="status">{msg}</p>
      {canWrite && <>
        <h2>Add supplier</h2>
        <form className="row" onSubmit={e => submit(e, f => api('suppliers/suppliers/', { ...f, chain: branch.chain }))}>
          <input name="name" placeholder="Supplier name" required />
          <input name="phone" placeholder="Phone" />
          <button>Add</button>
        </form>
        <h2>New order</h2>
        <form className="row" onSubmit={e => submit(e, async f => {
          const order = await api('suppliers/purchase-orders/', { branch: branch.id, supplier: f.supplier })
          await addItem(order.id, f)
        })}>
          <select name="supplier" required>{suppliers.map(x => <option key={x.id} value={x.id}>{x.name}</option>)}</select>
          {lineFields}
          <button>Create order</button>
        </form>
      </>}
      <h2>Orders</h2>
      {!orders.length && <p>No orders yet.</p>}
      {orders.map(o => (
        <section key={o.id}>
          <b>Order #{o.id}, {name(suppliers, o.supplier)}: {o.status}</b>
          <Table head={['Product', 'Quantity', 'Cost']} rows={o.items.map(i =>
            [name(products, i.product), i.quantity_ordered, money(i.unit_price)])} />
          {canWrite && o.status === 'pending' && <form className="row" onSubmit={e => submit(e, f => addItem(o.id, f))}>
            {lineFields}<button>Add line</button>
          </form>}
          {canApprove && o.status === 'pending' && <button onClick={() => move(o, 'approved')}>Approve</button>}{' '}
          {canApprove && ['pending', 'approved'].includes(o.status) && <button onClick={() => move(o, 'cancelled')}>Cancel order</button>}{' '}
          {canWrite && o.status === 'approved' && <button onClick={() => move(o, 'received')}>Mark received</button>}
        </section>
      ))}
    </>
  )
}

function Alerts({ branch, canMark }) {
  const [list, setList] = useState([])
  const [error, setError] = useState('')
  const load = () => api('notifications/notifications/')
    .then(n => setList(n.filter(x => x.branch === branch && !x.is_read))).catch(e => setError(e.message))
  useEffect(() => { load() }, [])
  const mark = id => api(`notifications/notifications/${id}/`, { is_read: true }, 'PATCH')
    .then(load).catch(e => setError(e.message))
  return (
    <>
      <p className="error">{error}</p>
      <Table head={['Alert', '']} rows={list.map(n => [n.message,
        canMark && <button onClick={() => mark(n.id)}>Mark read</button>])} />
    </>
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
  const tabs = [...(canBill ? ['Billing'] : []), 'Stock', 'Sales', 'Dashboard',
    ...(branch.roles.some(r => r !== 'cashier') ? ['Orders', 'Alerts'] : [])]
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
        {view === 'Dashboard' && <Dashboard key={branch.id} branch={branch.id} />}
        {view === 'Orders' && <Orders key={branch.id} branch={branch} products={products} refresh={() => setTick(tick + 1)} />}
        {view === 'Alerts' && <Alerts key={branch.id} branch={branch.id}
          canMark={branch.roles.some(r => r === 'manager' || r === 'branch_admin')} />}
        {view === 'Stock' && <Table head={['Product', 'Barcode', 'Quantity', 'Status']} rows={stock.map(s => {
          const p = products.find(p => p.id === s.product)
          return [p?.name, p?.barcode, s.quantity, s.quantity <= s.low_stock_threshold ? <span className="error">Low</span> : 'OK']
        })} />}
        {view === 'Sales' && <>
          <h2>{sales.length} bills, {money(sales.reduce((t, s) => t + +s.total_amount, 0))}</h2>
          <Table head={['Bill', 'Date', 'Paid by', 'Total', 'Invoice']} rows={sales.map(s => [s.id, new Date(s.created_at).toLocaleString('en-IN'), s.payment_method, money(s.total_amount),
            <button onClick={() => downloadInvoice(s.id)}>PDF</button>])} />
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
