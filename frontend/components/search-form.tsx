"use client"

import { useState } from "react"
import { Search, Filter, Calendar, FileText, FileDownload, HelpCircle } from "lucide-react"
import { api } from "@/lib/api"

export default function SearchForm({ onResults, pages }: { onResults: (results: any) => void; pages?: any[] }) {
  const [query, setQuery] = useState("")
  const [pageId, setPageId] = useState("")
  const [sentiment, setSentiment] = useState("")
  const [dateFrom, setDateFrom] = useState("")
  const [dateTo, setDateTo] = useState("")
  const [booleanMode, setBooleanMode] = useState(false)
  const [loading, setLoading] = useState(false)

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault()
    setLoading(true)
    const params = new URLSearchParams()
    if (query) params.set("q", query)
    if (pageId) params.set("page_id", pageId)
    if (sentiment) params.set("sentiment", sentiment)
    if (dateFrom) params.set("date_from", dateFrom)
    if (dateTo) params.set("date_to", dateTo)
    params.set("limit", "50")

    try {
      const res = await api.search(params)
      const data = await res.json()
      onResults(data)
    } catch (err) {
      alert("Search failed. Are you logged in?")
    } finally {
      setLoading(false)
    }
  }

  const handleExport = async (format: "csv" | "pdf") => {
    const params = new URLSearchParams()
    if (query) params.set("q", query)
    if (pageId) params.set("page_id", pageId)
    if (sentiment) params.set("sentiment", sentiment)
    if (dateFrom) params.set("date_from", dateFrom)
    if (dateTo) params.set("date_to", dateTo)

    try {
      const res = format === "csv" ? await api.export.csv(params) : await api.export.pdf(params)
      const blob = await res.blob()
      const url = window.URL.createObjectURL(blob)
      const a = document.createElement("a")
      a.href = url
      a.download = `fb_posts_${new Date().toISOString().slice(0, 10)}.${format}`
      a.click()
    } catch (err) {
      alert(`Export to ${format.toUpperCase()} failed`)
    }
  }

  const handleExplain = async () => {
    if (!query) return
    try {
      const res = await api.searchExplain(query)
      const data = await res.json()
      alert(data.explanation || "Query parsed")
    } catch (err) {
      alert("Could not explain query")
    }
  }

  return (
    <div className="bg-white p-6 rounded-xl shadow-sm border border-gray-100 mb-6">
      <form onSubmit={handleSearch} className="grid grid-cols-1 md:grid-cols-4 gap-4 items-end">
        <div className="col-span-2 md:col-span-2">
          <div className="relative">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400 size={5}" />
            <input
              className="pl-9 pr-3 py-2.5 border border-gray-300 rounded-lg focus:ring-2 focus:ring-fb-blue focus:border-fb-blue outline-none w-full text-sm"
              placeholder={booleanMode ? "Boolean query (AND, OR, NOT, quotes)..." : "Keyword, hashtag, or post ID..."}
              value={query}
              onChange={(e) => setQuery(e.target.value)}
            />
            {booleanMode && (
              <button
                type="button"
                onClick={handleExplain}
                className="absolute right-2 top-1/2 -translate-y-1/2 text-gray-400 hover:text-fb-blue size={4}"
                title="Explain query"
              >
                <HelpCircle size={14} />
              </button>
            )}
          </div>
          <p className="text-xs text-gray-400 mt-1">
            {booleanMode
              ? "Supports: AND, OR, NOT, \"quoted phrases\", -term"
              : "Simple keyword search"}
          </p>
        </div>
        <div>
          <select
            className="pl-3 pr-3 py-2.5 border border-gray-300 rounded-lg focus:ring-2 focus:ring-fb-blue focus:border-fb-blue outline-none w-full text-sm"
            value={pageId}
            onChange={(e) => setPageId(e.target.value)}
          >
            <option value="">All Pages</option>
            {pages?.map((p: any) => (
              <option key={p.id} value={p.id}>
                {p.page_name}
              </option>
            ))}
          </select>
        </div>
        <div>
          <select
            className="pl-3 pr-3 py-2.5 border border-gray-300 rounded-lg focus:ring-2 focus:ring-fb-blue focus:border-fb-blue outline-none w-full text-sm"
            value={sentiment}
            onChange={(e) => setSentiment(e.target.value)}
          >
            <option value="">All Sentiment</option>
            <option value="positive">Positive</option>
            <option value="neutral">Neutral</option>
            <option value="negative">Negative</option>
          </select>
        </div>
        <div className="flex gap-2">
          <input
            type="date"
            className="pl-3 py-2.5 border border-gray-300 rounded-lg focus:ring-2 focus:ring-fb-blue focus:border-fb-blue outline-none w-full text-sm"
            value={dateFrom}
            onChange={(e) => setDateFrom(e.target.value)}
          />
          <input
            type="date"
            className="pl-3 py-2.5 border border-gray-300 rounded-lg focus:ring-2 focus:ring-fb-blue focus:border-fb-blue outline-none w-full text-sm"
            value={dateTo}
            onChange={(e) => setDateTo(e.target.value)}
          />
        </div>
        <div className="col-span-1 md:col-span-1 flex gap-2">
          <label className="flex items-center gap-2 text-sm text-gray-600 cursor-pointer">
            <input
              type="checkbox"
              checked={booleanMode}
              onChange={(e) => setBooleanMode(e.target.checked)}
              className="rounded border-gray-300 text-fb-blue focus:ring-fb-blue"
            />
            Boolean mode
          </label>
        </div>
        <div className="col-span-1 md:col-span-1 flex gap-2">
          <button
            type="submit"
            disabled={loading}
            className="px-6 py-2.5 bg-fb-blue text-white rounded-lg font-medium hover:bg-blue-700 disabled:opacity-60 flex items-center gap-2"
          >
            <Search size={18} /> Search
          </button>
          <div className="flex gap-1">
            <button
              onClick={() => handleExport("csv")}
              className="px-3 py-2.5 bg-gray-100 text-gray-700 rounded-lg font-medium hover:bg-gray-200 flex items-center gap-2"
            >
              <FileText size={16} /> CSV
            </button>
            <button
              onClick={() => handleExport("pdf")}
              className="px-3 py-2.5 bg-gray-100 text-gray-700 rounded-lg font-medium hover:bg-gray-200 flex items-center gap-2"
            >
              <FileDownload size={16} /> PDF
            </button>
          </div>
        </div>
      </form>
    </div>
  )
}