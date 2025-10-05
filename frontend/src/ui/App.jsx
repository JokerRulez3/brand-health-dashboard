import React, { useEffect, useState } from 'react'
import { RadialBarChart, RadialBar, PolarAngleAxis } from 'recharts'

const API = window.__API__ || ''

function Gauge({ score=0 }) {
  const data = [{ name: 'score', value: score, fill: '#0ea5e9' }]
  return (
    <div className="w-full flex flex-col items-center">
      <RadialBarChart width={260} height={160} cx={130} cy={140} innerRadius="60%" outerRadius="100%" startAngle={180} endAngle={0} data={data}>
        <PolarAngleAxis type="number" domain={[0, 850]} tick={false} />
        <RadialBar dataKey="value" cornerRadius={8} />
      </RadialBarChart>
      <div className="text-3xl font-semibold -mt-8">{Math.round(score)}</div>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="md:col-span-2"><Heatmap data={heatmap} /></div>
        <div><ConsistencyTable assets={assets} /></div>
      </div>

      <div className="text-sm text-slate-500">Brand Health Score (0–850)</div>
    </div>
  )
}

function KpiTile({ label, value, suffix='' }) {
  return (
    <div className="rounded-2xl shadow-sm p-4 bg-white">
      <div className="text-slate-500 text-sm">{label}</div>
      <div className="text-2xl font-semibold mt-1">{value}{suffix}</div>
    </div>
  )
}

function TopAssets({ assets=[] }) {
  return (
    <div className="rounded-2xl shadow-sm p-4 bg-white">
      <div className="font-semibold mb-2">Top Assets</div>
      <div className="max-h-64 overflow-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="text-left text-slate-500">
              <th className="py-1">Title</th>
              <th className="py-1">Brand</th>
              <th className="py-1">Composite</th>
            </tr>
          </thead>
          <tbody>
            {assets.slice(0,10).map(a => (
              <tr key={a.id} className="border-t">
                <td className="py-1">{a.id}</td>
                <td className="py-1">{a.brand_family || '-'}</td>
                <td className="py-1">{Math.round(a.composite)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}


function Heatmap({ data }) {
  if (!data || !data.cols || !data.rows) return null
  const cols = data.cols
  const rows = data.rows
  return (
    <div className="rounded-2xl shadow-sm p-4 bg-white">
      <div className="font-semibold mb-2">Usage Heatmap (last {cols.length} weeks)</div>
      <div className="overflow-auto">
        <div className="grid" style={{ gridTemplateColumns: `140px repeat(${cols.length}, 20px)` }}>
          <div></div>
          {cols.map((c, idx) => (
            <div key={idx} className="text-[10px] text-slate-500 text-center">{c.label}</div>
          ))}
          {rows.map((r) => (
            <React.Fragment key={r.asset_id}>
              <div className="text-xs pr-2 py-1">{r.asset_id}</div>
              {r.norm.map((val, i) => (
                <div key={i} className="w-5 h-5 m-[1px] rounded"
                  title={`${r.values[i]} (norm ${val.toFixed(2)})`}
                  style={{ background: `rgba(14,165,233, ${0.1 + 0.9*val})`}}></div>
              ))}
            </React.Fragment>
          ))}
        </div>
      </div>
    </div>
  )
}

function ConsistencyTable({ assets=[] }) {
  return (
    <div className="rounded-2xl shadow-sm p-4 bg-white">
      <div className="font-semibold mb-2">Color Consistency (sample)</div>
      <table className="w-full text-sm">
        <thead>
          <tr className="text-left text-slate-500">
            <th className="py-1">Asset</th>
            <th className="py-1">Brand</th>
            <th className="py-1">Consistency</th>
          </tr>
        </thead>
        <tbody>
          {assets.slice(0,5).map(a => (
            <tr key={a.id} className="border-t">
              <td className="py-1">{a.id}</td>
              <td className="py-1">{a.brand_family || '-'}</td>
              <td className="py-1">{(a.color*100).toFixed(0)}%</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

export default function App() {
  const [overview, setOverview] = useState(null)
  const [heatmap, setHeatmap] = useState(null)
  const [loading, setLoading] = useState(true)
  const [weights, setWeights] = useState({ rights:0.25, expiry:0.20, usage:0.20, color:0.20, engagement:0.15 })

  const load = async () => {
    const hm = await fetch(`${API}/usage/heatmap?top=5&weeks=10`).then(r=>r.json());
    setHeatmap(hm);
    setLoading(true)
    const res = await fetch(`${API}/scores/overview`)
    const data = await res.json()
    setOverview(data)
    setLoading(false)
  }

  useEffect(() => { load() }, [])

  const updateWeights = async (w) => {
    setWeights(w)
    const res = await fetch(`${API}/scores/recompute`, {
      method:'POST',
      headers:{ 'Content-Type':'application/json' },
      body: JSON.stringify(w)
    })
    const data = await res.json()
    setOverview(data)
  }

  if (loading || !overview) return <div className="p-6">Loading…</div>

  const k = overview.kpis || {}
  const assets = overview.assets || []

  return (
    <div className="p-6 max-w-6xl mx-auto space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">Brand Health Dashboard</h1>
        <a className="text-sm underline" href="https://recharts.org" target="_blank" rel="noreferrer">Powered by Recharts</a>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="col-span-1 bg-white rounded-2xl shadow-sm p-4">
          <Gauge score={overview.overall_score} />
        </div>
        <div className="grid grid-cols-2 gap-4 col-span-1">
          <KpiTile label="% Missing Rights" value={k.missing_rights_pct} suffix="%" />
          <KpiTile label="% Missing License" value={k.missing_license_pct} suffix="%" />
          <KpiTile label="% Expiring Soon" value={k.expiring_soon_pct} suffix="%" />
          <div className="rounded-2xl shadow-sm p-4 bg-white">
            <div className="text-slate-500 text-sm">Weights</div>
            <div className="text-xs text-slate-500 mb-2">(Drag sliders)</div>
            {Object.entries(weights).map(([key, val]) => (
              <div key={key} className="flex items-center gap-2 py-1">
                <div className="w-28 text-sm capitalize">{key}</div>
                <input type="range" min={0} max={1} step={0.05} value={val}
                  onChange={(e)=> {
                    const v = parseFloat(e.target.value);
                    const sumOthers = Object.entries(weights).filter(([k])=>k!==key).reduce((acc, [k,v])=>acc+v,0);
                    // rebalance by scaling others to keep sum ~1
                    const remaining = Math.max(0.05, 1 - v)
                    const scale = (sumOthers>0) ? remaining/sumOthers : 1
                    const newW = Object.fromEntries(Object.entries(weights).map(([k,val2])=> k===key ? [k,v] : [k, Math.max(0, Math.min(1, parseFloat((val2*scale).toFixed(2))))]))
                    // tiny normalize
                    const s = Object.values(newW).reduce((a,b)=>a+b,0)
                    Object.keys(newW).forEach(k2 => newW[k2] = parseFloat((newW[k2]/s).toFixed(2)))
                    updateWeights(newW)
                  }}
                />
                <div className="w-12 text-right text-sm">{val.toFixed(2)}</div>
              </div>
            ))}
          </div>
        </div>
        <TopAssets assets={assets} />
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="md:col-span-2"><Heatmap data={heatmap} /></div>
        <div><ConsistencyTable assets={assets} /></div>
      </div>

      <div className="text-sm text-slate-500">
        Demo data loaded from the API • Try moving the sliders to see the score update live.
      </div>
    </div>
  )
}
