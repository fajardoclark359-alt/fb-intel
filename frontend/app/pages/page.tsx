"use client"

import { useEffect, useState } from "react"
import Navbar from "@/components/navbar"
import { api } from "@/lib/api"
import { useRouter } from "next/navigation"
import { ShieldAlert, Plus, RefreshCw, Trash2 } from "lucide-react"

export default function PagesPage() {
  const router = useRouter()
  const [pages, setPages] = useState<any[]>([])
  const [fbPageId, setFbPageId] = useState("")
  const [pageName, setPageName] = useState("")
  const [pageToken, setPageToken] = useState("")
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    const token = localStorage.getItem("fb_intel_token")
    if (!token) {
      router.push("/login")
      return
    }
    load()
  }, [router])

  const load = async () => {
    const res = await api.pages.list()
    if (res.ok) setPages(await res.json())
  }

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault()
    setLoading(true)
    try {
      const res = await api.pages.add({ fb_page_id: fbPageId, page_name: pageName, page_access_token: pageToken })
      if (res.ok) {
        setFbPageId("")
        setPageName("")
        setPageToken("")
        load()
      } else {
        alert("Failed to add page")
      }
    } catch (err) {
      alert("Error adding page")
    } finally {
      setLoading(false)
    }
  }

  const handleRemove = async (id: number) => {
    if (!confirm("Remove this Page?")) return
    await api.pages.remove(id)
    load()
  }

  const handleCollect = async (id: number) => {
    setLoading(true)
    try {
      const res = await api.collect.one(id)
      const data = await res.json()
      alert(data.message || "Collected")
      load()
    } catch (err) {
      alert("Collection failed")
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-gray-50 pt-16">
      <Navbar />
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
        <div className="mb-6">
          <h1 className="text-2xl font-bold text-gray-900">Connected Pages</h1>
          <p className="text-gray-600">Manage Facebook Pages authorized for monitoring.</p>
        </div>

        <form onSubmit={handleAdd} className="bg-white p-6 rounded-xl shadow-sm border border-gray-100 mb-6 grid grid-cols-1 md:grid-cols-4 gap-4 items-end">
          <div>
            <label className="block text-xs font-medium text-gray-500 mb-1">Page ID</label>
            <input
              className="w-full pl-3 py-2.5 border border-gray-300 rounded-lg focus:ring-2 focus:ring-fb-blue focus:border-fb-blue outline-none"
              placeholder="1234567890"
              value={fbPageId}
              onChange={(e) => setFbPageId(e.target.value)}
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-gray-500 mb-1">Page Name</label>
            <input
              className="w-full pl-3 py-2.5 border border-gray-300 rounded-lg focus:ring-2 focus:ring-fb-blue focus:border-fb-blue outline-none"
              placeholder="e.g. Nike"
              value={pageName}
              onChange={(e) => setPageName(e.target.value)}
            />
          </div>
          <div className="md:col-span-2">
            <label className="block text-xs font-medium text-gray-500 mb-1">Page Access Token</label>
            <input
              className="w-full pl-3 py-2.5 border border-gray-300 rounded-lg focus:ring-2 focus:ring-fb-blue focus:border-fb-blue outline-none font-mono text-xs"
              placeholder="EAAB..."
              value={pageToken}
              onChange={(e) => setPageToken(e.target.value)}
            />
          </div>
          <button
            type="submit"
            disabled={loading}
            className="px-6 py-2.5 bg-fb-blue text-white rounded-lg font-medium hover:bg-blue-700 disabled:opacity-60 flex items-center gap-2"
          >
            <Plus size={16} /> Connect Page
          </button>
        </form>

        <div className="bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="bg-gray-50 border-b border-gray-200">
                <th className="px-6 py-3 text-xs font-semibold text-gray-500 uppercase">Page</th>
                <th className="px-6 py-3 text-xs font-semibold text-gray-500 uppercase">Page ID</th>
                <th className="px-6 py-3 text-xs font-semibold text-gray-500 uppercase">Status</th>
                <th className="px-6 py-3 text-xs font-semibold text-gray-500 uppercase text-center">Last Collected</th>
                <th className="px-6 py-3 text-xs font-semibold text-gray-500 uppercase text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {pages.map((p) => (
                <tr key={p.id}>
                  <td className="px-6 py-4 text-sm font-medium text-gray-900">{p.page_name}</td>
                  <td className="px-6 py-4 text-sm text-gray-600 font-mono text-xs">{p.fb_page_id}</td>
                  <td className="px-6 py-4">
                    <span className="flex items-center gap-1.5">
                      <span className="w-2 h-2 rounded-full bg-green-500"></span>
                      <span className="text-xs font-medium text-gray-700">Active</span>
                    </span>
                  </td>
                  <td className="px-6 py-4 text-sm text-gray-500 text-center">
                    {p.last_collected_at ? new Date(p.last_collected_at).toLocaleString() : "Never"}
                  </td>
                  <td className="px-6 py-4 text-right">
                    <div className="flex items-center justify-end gap-2">
                      <button
                        onClick={() => handleCollect(p.id)}
                        disabled={loading}
                        className="px-3 py-1.5 text-xs border border-gray-300 rounded-md text-gray-700 bg-white hover:bg-gray-50 disabled:opacity-60 flex items-center gap-1.5"
                      >
                        <RefreshCw size={12} /> Collect
                      </button>
                      <button onClick={() => handleRemove(p.id)} className="text-red-500 hover:text-red-700 text-sm">
                        <Trash2 size={16} />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
              {pages.length === 0 && (
                <tr>
                  <td colSpan={5} className="px-6 py-8 text-center text-gray-400">
                    No Pages connected. Add a Page ID and access token above to begin collecting.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>

        <div className="mt-6 bg-blue-50 border border-blue-200 rounded-lg p-4">
          <h3 className="text-sm font-semibold text-blue-900 mb-2">How to get a Page Access Token</h3>
          <ol className="text-sm text-blue-800 space-y-2 list-disc list-inside">
            <li>Create a Facebook App at <a href="https://developers.facebook.com" className="underline">developers.facebook.com</a></li>
            <li>Complete Business Verification</li>
            <li>Request <code className="bg-blue-100 px-1 py-0.5 rounded text-xs">pages_read_engagement</code> permission</li>
            <li>Generate a Page access token via Graph API Explorer or your OAuth flow</li>
            <li>Paste the Page ID and token above to start collecting posts</li>
          </ol>
          <p className="text-xs text-blue-600 mt-3">
            Note: You can only collect from Pages that have authorized your app. Unauthorized scraping violates Facebook Platform Terms.
          </p>
        </div>
      </div>
    </div>
  )
}