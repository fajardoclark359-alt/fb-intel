"use client"

import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, BarChart, Bar, PieChart, Pie, Cell } from "recharts"

const COLORS = ["#1877F2", "#42a5f5", "#66bb6a", "#ffa726", "#ff7043"]

export function VolumeChart({ data }: { data: any[] }) {
  if (!data || data.length === 0) {
    return <div className="h-64 bg-white rounded-xl border border-gray-200 flex items-center justify-center text-gray-400">No data</div>
  }
  return (
    <div className="bg-white p-6 rounded-xl shadow-sm border border-gray-100">
      <h3 className="text-sm font-semibold text-gray-700 mb-4">Post Volume Over Time</h3>
      <div className="h-64">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={data}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
            <XAxis dataKey="day" stroke="#9ca3af" tickFontSize={11} />
            <YAxis stroke="#9ca3af" tickFontSize={11} />
            <Tooltip />
            <Line type="monotone" dataKey="count" stroke="#1877F2" strokeWidth={2} dot={false} />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  )
}

export function SentimentChart({ breakdown }: { breakdown: any }) {
  const items = breakdown
    ? Object.entries(breakdown).map(([name, value]) => ({ name, value: Number(value) }))
    : [{ name: "No data", value: 0 }]

  return (
    <div className="bg-white p-6 rounded-xl shadow-sm border border-gray-100">
      <h3 className="text-sm font-semibold text-gray-700 mb-4">Sentiment Breakdown</h3>
      <div className="h-64">
        <ResponsiveContainer width="100%" height="100%">
          <PieChart>
            <Pie
              data={items}
              dataKey="value"
              nameKey="name"
              cx="50%"
              cy="50%"
              innerRadius={60}
              outerRadius={80}
              fill="#8884d8"
              label
            >
              {items.map((entry, index) => (
                <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
              ))}
            </Pie>
            <Tooltip />
          </PieChart>
        </ResponsiveContainer>
      </div>
    </div>
  )
}

export function TopPagesChart({ pages }: { pages: any[] }) {
  const data = pages?.slice(0, 5) || []
  if (data.length === 0) {
    return <div className="bg-white p-6 rounded-xl shadow-sm border border-gray-100 h-64 flex items-center justify-center text-gray-400">No data</div>
  }
  return (
    <div className="bg-white p-6 rounded-xl shadow-sm border border-gray-100">
      <h3 className="text-sm font-semibold text-gray-700 mb-4">Top Pages by Volume</h3>
      <div className="h-64">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={data}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
            <XAxis dataKey="page_name" stroke="#9ca3af" tickFontSize={11} angle={-45} />
            <YAxis stroke="#9ca3af" tickFontSize={11} />
            <Tooltip />
            <Bar dataKey="post_count" fill="#1877F2" radius={[4, 4, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  )
}