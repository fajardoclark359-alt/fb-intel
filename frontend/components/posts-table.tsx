"use client"

import { useState } from "react"
import { MoreHorizontal, ThumbsUp, Share2, MessageCircle, Clock } from "lucide-react"

const sentimentColor: Record<string, string> = {
  positive: "bg-green-100 text-green-700",
  negative: "bg-red-100 text-red-700",
  neutral: "bg-gray-100 text-gray-700",
}

export default function PostsTable({ posts }: { posts: any[] }) {
  const [expanded, setExpanded] = useState<Set<string>>(new Set())

  if (!posts || posts.length === 0) {
    return (
      <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-8 text-center">
        <p className="text-gray-500">No posts found. Try collecting data from a connected Page first.</p>
      </div>
    )
  }

  return (
    <div className="bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden">
      <table className="w-full text-left border-collapse">
        <thead>
          <tr className="bg-gray-50 border-b border-gray-200">
            <th className="px-6 py-3 text-xs font-semibold text-gray-500 uppercase">Post</th>
            <th className="px-6 py-3 text-xs font-semibold text-gray-500 uppercase">Page</th>
            <th className="px-6 py-3 text-xs font-semibold text-gray-500 uppercase">Time</th>
            <th className="px-6 py-3 text-xs font-semibold text-gray-500 uppercase text-right">Engagement</th>
            <th className="px-6 py-3 text-xs font-semibold text-gray-500 uppercase">Sentiment</th>
            <th className="px-6 py-3 text-xs font-semibold text-gray-500 uppercase">Actions</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-gray-100">
          {posts.map((post) => {
            const eng = (post.like_count || 0) + (post.share_count || 0) + (post.comment_count || 0)
            const isOpen = expanded.has(post.fb_post_id)
            return (
              <tr key={post.fb_post_id} className="hover:bg-gray-50 transition border-b border-gray-50/50 last:border-0">
                <td className="px-6 py-4">
                  <div className="flex items-start gap-3">
                    <div className="flex-shrink-0 h-8 w-8 rounded-full bg-gray-100 flex items-center justify-center text-xs font-medium text-gray-600">
                      {post.page_name?.charAt(0) || "?"}
                    </div>
                    <div>
                      <p className="text-sm text-gray-900 font-medium">{truncate(post.message || "", 120)}</p>
                      <p className="text-xs text-gray-500 mt-1">{post.post_url || ""}</p>
                    </div>
                  </div>
                </td>
                <td className="px-6 py-4 text-sm text-gray-900">{post.page_name}</td>
                <td className="px-6 py-4 text-sm text-gray-500">
                  <Clock size={14} className="mr-1.5" />
                  {formatTime(post.created_time)}
                </td>
                <td className="px-6 py-4 text-right">
                  <div className="flex items-center justify-end gap-2">
                    <span className="text-xs text-gray-400">{post.like_count || 0}</span>
                    <ThumbsUp size={12} className="text-gray-400" />
                    <span className="text-xs text-gray-400">{post.share_count || 0}</span>
                    <Share2 size={12} className="text-gray-400" />
                    <span className="text-xs text-gray-400">{post.comment_count || 0}</span>
                    <MessageCircle size={12} className="text-gray-400" />
                  </div>
                  <div className="text-xs font-medium text-gray-900 mt-1">{eng} total</div>
                </td>
                <td className="px-6 py-4">
                  <span className={`px-2 py-1 rounded text-xs font-medium ${sentimentColor[post.sentiment] || sentimentColor.neutral}`}>
                    {post.sentiment}
                  </span>
                </td>
                <td className="px-6 py-4 text-right">
                  <button
                    onClick={() => (isOpen ? expanded.delete(post.fb_post_id) : expanded.add(post.fb_post_id))}
                    className="text-gray-400 hover:text-gray-600"
                  >
                    <MoreHorizontal size={16} />
                  </button>
                </td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}

function truncate(str: string, n: number) {
  return str.length > n ? str.slice(0, n) + "..." : str
}

function formatTime(iso: string | undefined) {
  if (!iso) return "—"
  return new Date(iso).toLocaleString()
}