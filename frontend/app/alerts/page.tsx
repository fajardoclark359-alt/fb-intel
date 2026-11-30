"use client"

import { useEffect, useState } from "react"
import Navbar from "@/components/navbar"
import { api } from "@/lib/api"
import { useRouter } from "next/navigation"
import { Bell, Search, RefreshCw } from "lucide.react"

export default function AlertsPage() {
  const router = useRouter()
  const [alerts, setAlerts] = useState<any[]>([])
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    const token = localStorage.getItem("fb_intel_token")
    if (!token) {
      router.push("/login")
      return
    }
    loadAlerts()
  }, [router])

  const loadAlerts = async () => {
    try {
      const res = await api.alerts.list()
      if (res.ok) setAlerts(await res.json())
    } catch (err) {
      console.error(err)
    }
  }

  const handleCheck = async () => {
    setLoading(true)
    try {
      const res = await api.alerts.check()
      const data = await res.json()
      alert(`Checked: ${data.alerts_triggered} new alert(s) triggered`)
      loadAlerts()
    } catch (err) {
      alert("Alert check failed")
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-gray-50 pt-16">
      <Navbar />
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
        <div className="mb-6">
          <h1 className="text-2xl font-bold text-gray-900">Alerts</h1>
          <p className="text-gray-600">
            Monitor saved searches and get notified when new matching posts appear.
          </p>
        </div>

        <div className="bg-white p-6 rounded-xl shadow-sm border border-gray-100 mb-6 flex items-center gap-4">
          <button
            onClick={handleCheck}
            disabled={loading}
            className="px-6 py-2.5 bg-fb-blue text-white rounded-lg font-medium hover:bg-blue-700 disabled:opacity-60 flex items-center gap-2"
          >
            <RefreshCw size={16} className={loading ? "animate-spin" : ""} />
            {loading ? "Checking..." : "Check for New Alerts"}
          </button>
          <p className="text-sm text-gray-500 ml-auto">
            Alerts are triggered when new posts match your saved search queries.
          </p>
        </div>

        <div className="bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden">
          <div className="p-4 border-b border-gray-100 flex justify-between items-center">
            <h2 className="text-sm font-semibold text-gray-900">Recent Alerts</h2>
            <span className="text-xs font-medium text-gray-500">
              {alerts.length} alert(s)
            </span>
          </div>

          {alerts.length === 0 ? (
            <div className="p-8 text-center text-gray-400">
              <Bell size={32} className="mx-auto mb-3 opacity-50" />
              <p>No alerts yet.</p>
              <p className="text-xs mt-2">
                Create a saved search first, then new matching posts will appear here.
              </p>
            </div>
          ) : (
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="bg-gray-50 border-b border-gray-200">
                  <th className="px-6 py-3 text-xs font-semibold text-gray-500 uppercase">Search</th>
                  <th className="px-6 py-3 text-xs font-semibold text-gray-500 uppercase">Post ID</th>
                  <th className="px-6 py-3 text-xs font-semibold text-gray-500 uppercase">Message</th>
                  <th className="px-6 py-3 text-xs font-semibold text-gray-500 uppercase">Sent At</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {alerts.map((a) => (
                  <tr key={a.id}>
                    <td className="px-6 py-4 text-sm font-medium text-gray-900">
                      {a.saved_search_name || "Unknown Search"}
                    </td>
                    <td className="px-6 py-4 text-sm text-gray-600 font-mono text-xs">
                      {a.fb_post_id}
                    </td>
                    <td className="px-6 py-4 text-sm text-gray-600 truncate max-w-xs">
                      {a.post_message || ""}
                    </td>
                    <td className="px-6 py-4 text-sm text-gray-500">
                      {a.sent_at ? new Date(a.sent_at).toLocaleString() : "—"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>
    </div>
  )
}