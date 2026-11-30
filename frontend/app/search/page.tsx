"use client"

import { useEffect, useState } from "react"
import Navbar from "@/components/navbar"
import SearchForm from "@/components/search-form"
import PostsTable from "@/components/posts-table"
import { api } from "@/lib/api"
import { useRouter } from "next/navigation"
import { RefreshCw, Clock } from "lucide.react"

export default function SearchPage() {
  const router = useRouter()
  const [results, setResults] = useState<any>({ total: 0, results: [] })
  const [loading, setLoading] = useState(false)
  const [pages, setPages] = useState<any[]>([])
  const [taskStatus, setTaskStatus] = useState<Record<string, string>>({})

  useEffect(() => {
    const token = localStorage.getItem("fb_intel_token")
    if (!token) {
      router.push("/login")
      return
    }
    api.pages.list().then(async (res) => {
      if (res.ok) setPages(await res.json())
    })
  }, [router])

  const handleResults = (data: any) => {
    setResults(data)
  }

  const handleCollect = async (pageId: number) => {
    setLoading(true)
    try {
      const res = await api.collect.taskOne(pageId)
      const data = await res.json()
      const taskId = data.task_id
      // Poll task status
      const interval = setInterval(async () => {
        const statusRes = await api.collect.taskStatus(taskId)
        const statusData = await statusRes.json()
        setTaskStatus((prev) => ({ ...prev, [taskId]: statusData.status }))
        if (statusData.status === "SUCCESS" || statusData.status === "FAILURE") {
          clearInterval(interval)
          alert(statusData.result?.message || "Collection complete")
          window.location.reload()
        }
      }, 2000)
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
          <h1 className="text-2xl font-bold text-gray-900">Search</h1>
          <p className="text-gray-600">
            Search collected Facebook posts with keyword, boolean, date, and sentiment filters.
          </p>
        </div>

        <SearchForm onResults={handleResults} pages={pages} />

        <div className="bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden">
          <div className="p-6 border-b border-gray-100 flex justify-between items-center">
            <div>
              <h2 className="text-sm font-semibold text-gray-900">Results</h2>
              <p className="text-xs text-gray-500">{results.total} post(s) found</p>
            </div>
            <div className="flex gap-2">
              {pages.map((p) => (
                <button
                  key={p.id}
                  onClick={() => handleCollect(p.id)}
                  disabled={loading}
                  className="px-3 py-1.5 text-xs border border-gray-300 rounded-md text-gray-700 bg-white hover:bg-gray-50 disabled:opacity-60 flex items-center gap-1.5"
                >
                  {taskStatus[`task-${p.id}`] === "PENDING" && (
                    <Clock size={12} className="animate-spin" />
                  )}
                  <RefreshCw size={12} className="mr-1" />
                  {p.page_name}
                </button>
              ))}
            </div>
          </div>
          <PostsTable posts={results.results} />
        </div>
      </div>
    </div>
  )
}