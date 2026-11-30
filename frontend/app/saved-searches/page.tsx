"use client"

import { useEffect, useState } from "react"
import Navbar from "@/components/navbar"
import { api } from "@/lib/api"
import { useRouter } from "next/navigation"
import { Plus, Search, Clock, Trash2 } from "lucide-react"

export default function SavedSearchesPage() {
  const router = useRouter()
  const [searches, setSearches] = useState<any[]>([])
  const [name, setName] = useState("")
  const [query, setQuery] = useState("")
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
    const res = await api.saved.list()
    if (res.ok) setSearches(await res.json())
  }

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault()
    setLoading(true)
    try {
      const res = await api.saved.add({ name, query })
      if (res.ok) {
        setName("")
        setQuery("")
        load()
      }
    } catch (err) {
      alert("Failed to save search")
    } finally {
      setLoading(false)
    }
  }

  const handleRemove = async (id: number) => {
    if (!confirm("Delete this saved search?")) return
    await api.saved.remove(id)
    load()
  }

  return (
    <div className="min-h-screen bg-gray-50 pt-16">
      <Navbar />
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
        <div className="mb-6">
          <h1 className="text-2xl font-bold text-gray-900">Saved Searches</h1>
          <p className="text-gray-600">Monitor keywords and get alerted on new matching posts.</p>
        </div>

        <form onSubmit={handleAdd} className="bg-white p-6 rounded-xl shadow-sm border border-gray-100 mb-6 grid grid-cols-1 md:grid-cols-4 gap-4 items-end">
          <div className="md:col-span-2">
            <label className="block text-xs font-medium text-gray-500 mb-1">Search name</label>
            <input
              className="w-full pl-3 py-2.5 border border-gray-300 rounded-lg focus:ring-2 focus:ring-fb-blue focus:border-fb-blue outline-none"
              placeholder="e.g. Brand mentions"
              value={name}
              onChange={(e) => setName(e.target.value)}
            />
          </div>
          <div className="md:col-span-2">
            <label className="block text-xs font-medium text-gray-500 mb-1">Keyword query</label>
            <input
              className="w-full pl-3 py-2.5 border border-gray-300 rounded-lg focus:ring-2 focus:ring-fb-blue focus:border-fb-blue outline-none"
              placeholder="e.g. product launch OR discount"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
            />
          </div>
          <button
            type="submit"
            disabled={loading}
            className="px-6 py-2.5 bg-fb-blue text-white rounded-lg font-medium hover:bg-blue-700 disabled:opacity-60 flex items-center gap-2"
          >
            <Plus size={16} /> Save
          </button>
        </form>

        <div className="bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="bg-gray-50 border-b border-gray-200">
                <th className="px-6 py-3 text-xs font-semibold text-gray-500 uppercase">Name</th>
                <th className="px-6 py-3 text-xs font-semibold text-gray-500 uppercase">Query</th>
                <th className="px-6 py-3 text-xs font-semibold text-gray-500 uppercase">Created</th>
                <th className="px-6 py-3 text-xs font-semibold text-gray-500 uppercase text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {searches.map((s) => (
                <tr key={s.id}>
                  <td className="px-6 py-4 text-sm font-medium text-gray-900">{s.name}</td>
                  <td className="px-6 py-4 text-sm text-gray-600 truncate max-w-xs">{s.query || "—"}</td>
                  <td className="px-6 py-4 text-sm text-gray-500">
                    <Clock size={14} className="mr-1.5" /> {new Date(s.created_at).toLocaleDateString()}
                  </td>
                  <td className="px-6 py-4 text-right">
                    <button onClick={() => handleRemove(s.id)} className="text-red-500 hover:text-red-700 text-sm">
                      <Trash2 size={16} /> Delete
                    </button>
                  </td>
                </tr>
              ))}
              {searches.length === 0 && (
                <tr>
                  <td colSpan={4} className="px-6 py-8 text-center text-gray-400">
                    No saved searches yet. Create one above to monitor keywords.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}