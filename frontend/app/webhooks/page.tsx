"use client"

import { useEffect, useState } from "react"
import Navbar from "@/components/navbar"
import { api } from "@/lib/api"
import { useRouter } from "next/navigation"
import { Link, Plus, Trash2, Monitor } from "lucide.react"

export default function WebhooksPage() {
  const router = useRouter()
  const [webhooks, setWebhooks] = useState<any[]>([])
  const [url, setUrl] = useState("")
  const [secret, setSecret] = useState("")
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    const token = localStorage.getItem("fb_intel_token")
    if (!token) {
      router.push("/login")
      return
    }
    loadWebhooks()
  }, [router])

  const loadWebhooks = async () => {
    try {
      const res = await api.webhooks.list()
      if (res.ok) setWebhooks(await res.json())
    } catch (err) {
      console.error(err)
    }
  }

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault()
    setLoading(true)
    try {
      const res = await api.webhooks.add({ url, secret: secret || undefined })
      if (res.ok) {
        setUrl("")
        setSecret("")
        loadWebhooks()
      }
    } catch (err) {
      alert("Failed to add webhook")
    } finally {
      setLoading(false)
    }
  }

  const handleRemove = async (id: number) => {
    if (!confirm("Delete this webhook endpoint?")) return
    await api.webhooks.remove(id)
    loadWebhooks()
  }

  return (
    <div className="min-h-screen bg-gray-50 pt-16">
      <Navbar />
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
        <div className="mb-6">
          <h1 className="text-2xl font-bold text-gray-900">Webhook Endpoints</h1>
          <p className="text-gray-600">
            Receive HTTP POST alerts when new posts match your saved searches.
          </p>
        </div>

        <form onSubmit={handleAdd} className="bg-white p-6 rounded-xl shadow-sm border border-gray-100 mb-6 grid grid-cols-1 md:grid-cols-4 gap-4 items-end">
          <div className="md:col-span-2">
            <label className="block text-xs font-medium text-gray-500 mb-1">Webhook URL</label>
            <input
              className="w-full pl-3 py-2.5 border border-gray-300 rounded-lg focus:ring-2 focus:ring-fb-blue focus:border-fb-blue outline-none"
              placeholder="https://your-server.com/webhook/fb-intel"
              value={url}
              onChange={(e) => setUrl(e.target.value)}
            />
          </div>
          <div className="md:col-span-2">
            <label className="block text-xs font-medium text-gray-500 mb-1">Signing Secret (optional)</label>
            <input
              className="w-full pl-3 py-2.5 border border-gray-300 rounded-lg focus:ring-2 focus:ring-fb-blue focus:border-fb-blue outline-none font-mono text-xs"
              placeholder="Your secret for HMAC verification"
              value={secret}
              onChange={(e) => setSecret(e.target.value)}
            />
          </div>
          <button
            type="submit"
            disabled={loading}
            className="px-6 py-2.5 bg-fb-blue text-white rounded-lg font-medium hover:bg-blue-700 disabled:opacity-60 flex items-center gap-2"
          >
            <Plus size={16} /> Add Webhook
          </button>
        </form>

        <div className="bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden">
          <div className="p-4 border-b border-gray-100 flex justify-between items-center">
            <h2 className="text-sm font-semibold text-gray-900">Endpoints</h2>
            <span className="text-xs font-medium text-gray-500">
              {webhooks.length} endpoint(s)
            </span>
          </div>

          {webhooks.length === 0 ? (
            <div className="p-8 text-center text-gray-400">
              <Monitor size={32} className="mx-auto mb-3 opacity-50" />
              <p>No webhooks configured.</p>
            </div>
          ) : (
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="bg-gray-50 border-b border-gray-200">
                  <th className="px-6 py-3 text-xs font-semibold text-gray-500 uppercase">URL</th>
                  <th className="px-6 py-3 text-xs font-semibold text-gray-500 uppercase">Status</th>
                  <th className="px-6 py-3 text-xs font-semibold text-gray-500 uppercase text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {webhooks.map((w) => (
                  <tr key={w.id}>
                    <td className="px-6 py-4 text-sm text-gray-600 font-mono text-xs truncate max-w-xs">
                      {w.url}
                    </td>
                    <td className="px-6 py-4">
                      <span className="flex items-center gap-1.5">
                        <span className="w-2 h-2 rounded-full bg-green-500"></span>
                        <span className="text-xs font-medium text-gray-700">
                          {w.is_active ? "Active" : "Inactive"}
                        </span>
                      </span>
                    </td>
                    <td className="px-6 py-4 text-right">
                      <button
                        onClick={() => handleRemove(w.id)}
                        className="text-red-500 hover:text-red-700 text-sm"
                      >
                        <Trash2 size={16} />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>

        <div className="mt-6 bg-blue-50 border border-blue-200 rounded-lg p-4">
          <h3 className="text-sm font-semibold text-blue-900 mb-2">Webhook Payload</h3>
          <p className="text-sm text-blue-800 mb-2">
            When an alert fires, your webhook receives a POST with this JSON:
          </p>
          <pre className="bg-gray-900 text-green-400 text-xs p-3 rounded overflow-x-auto font-mono">{`{
  "alert_id": 123,
  "saved_search": {
    "id": 1,
    "name": "Brand mentions",
    "query": "brand OR product"
  },
  "post": {
    "fb_post_id": "1234567890_987654321",
    "message": "Exciting news about our new product launch!",
    "created_time": "2024-01-15T10:30:00",
    "sentiment": "positive",
    "like_count": 150,
    "share_count": 25,
    "comment_count": 40,
    "post_url": "https://facebook.com/..."
  },
  "sent_at": "2024-01-15T10:30:05"
}`}</pre>
          <p className="text-xs text-blue-600 mt-3">
            A SHA-256 HMAC signature is sent in the <code className="bg-blue-100 px-1 py-0.5 rounded text-xs">X-FBIntel-Signature</code>
            header if you configured a signing secret.
          </p>
        </div>
      </div>
    </div>
  )
}