"use client"

import { useEffect, useState } from "react"
import Navbar from "@/components/navbar"
import StatsCards from "@/components/stats-cards"
import { VolumeChart, SentimentChart, TopPagesChart } from "@/components/charts"
import PostsTable from "@/components/posts-table"
import SearchForm from "@/components/search-form"
import { api } from "@/lib/api"
import { useRouter } from "next/navigation"
import { RefreshCw, Plus } from "lucide-react"

export default function Dashboard() {
  const router = useRouter()
  const [stats, setStats] = useState<any>(null)
  const [volume, setVolume] = useState<any[]>([])
  const [posts, setPosts] = useState<any[]>([])
  const [loading, setLoading] = useState(true)
  const [pages, setPages] = useState<any[]>([])

  useEffect(() => {
    const token = localStorage.getItem("fb_intel_token")
    if (!token) {
      router.push("/login")
      return
    }
    loadData()
  }, [router])

  const loadData = async () => {
    try {
      const [sRes, vRes, pRes] = await Promise.all([api.stats(), api.volume(30), api.pages.list()])
      const sData = await sRes.json()
      const vData = await vRes.json()
      const pData = await pRes.json()
      setStats(sData)
      setVolume(vData)
      setPages(pData)

      // load posts for dashboard
      const searchRes = await api.search(new URLSearchParams({ limit: "20" }))
      const searchData = await searchRes.json()
      setPosts(searchData.results)
    } catch (err) {
      console.error(err)
    } finally {
      setLoading(false)
    }
  }

  const handleCollect = async (pageId: number) => {
    try {
      const res = await api.collect.one(pageId)
      const data = await res.json()
      alert(data.message || "Collection complete")
      loadData()
    } catch (err) {
      alert("Collection failed")
    }
  }

  const handleCollectAll = async () => {
    try {
      const res = await api.collect.all()
      const data = await res.json()
      alert(`Collected ${data.total_collected} new posts total`)
      loadData()
    } catch (err) {
      alert("Bulk collection failed")
    }
  }

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-fb-blue"></div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-gray-50 pt-16">
      <Navbar />
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
        <div className="flex justify-between items-end mb-6">
          <div>
            <h1 className="text-2xl font-bold text-gray-900">Dashboard</h1>
            <p className="text-gray-600">Facebook intelligence overview</p>
          </div>
          <div className="flex gap-3">
            <button
              onClick={handleCollectAll}
              className="px-4 py-2 bg-fb-blue text-white rounded-lg font-medium hover:bg-blue-700 flex items-center gap-2"
            >
              <RefreshCw size={16} /> Collect All
            </button>
            <button onClick={() => router.push("/pages")} className="px-4 py-2 bg-white text-gray-700 border border-gray-300 rounded-lg font-medium hover:bg-gray-50">
              <Plus size={16} /> Add Page
            </button>
          </div>
        </div>

        <StatsCards stats={stats} />

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-6">
          <div className="lg:col-span-2">
            <VolumeChart data={volume} />
          </div>
          <div>
            <SentimentChart breakdown={stats?.sentiment_breakdown} />
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-6">
          <TopPagesChart pages={stats?.top_pages} />
        </div>

        <div className="bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden">
          <div className="p-6 border-b border-gray-100 flex justify-between items-center">
            <h2 className="text-sm font-semibold text-gray-900">Recent Posts</h2>
            <p className="text-xs text-gray-500">Latest collected content from monitored Pages</p>
          </div>
          <PostsTable posts={posts} />
        </div>
      </div>
    </div>
  )
}