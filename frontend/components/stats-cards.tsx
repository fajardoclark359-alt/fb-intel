"use client"

import { ArrowUp, TrendingUp, Users, MessageCircle } from "lucide-react"

interface StatCardProps {
  title: string
  value: string | number
  change: string
  icon: JSX.Element
  color: string
}

export default function StatsCards({ stats }: { stats: any }) {
  const cards: StatCardProps[] = [
    {
      title: "Total Posts",
      value: stats?.total_posts ?? 0,
      change: "+12% vs last week",
      icon: <ArrowUp size={20} />,
      color: "bg-blue-50 text-blue-600",
    },
    {
      title: "Pages Monitored",
      value: stats?.total_pages ?? 0,
      change: "Active connections",
      icon: <Users size={20} />,
      color: "bg-indigo-50 text-indigo-600",
    },
    {
      title: "Avg Engagement",
      value: stats?.avg_engagement ?? 0,
      change: "per post",
      icon: <TrendingUp size={20} />,
      color: "bg-green-50 text-green-600",
    },
    {
      title: "Posts Today",
      value: stats?.posts_today ?? 0,
      change: "Last 24 hours",
      icon: <MessageCircle size={20} />,
      color: "bg-purple-50 text-purple-600",
    },
  ]

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
      {cards.map((card, i) => (
        <div key={i} className="bg-white p-6 rounded-xl shadow-sm border border-gray-100">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-gray-500">{card.title}</p>
              <p className="text-2xl font-bold text-gray-900">{card.value}</p>
              <p className="text-xs text-gray-400 mt-1">{card.change}</p>
            </div>
            <div className={`w-10 h-10 rounded-lg flex items-center justify-center ${card.color}`}>
              {card.icon}
            </div>
          </div>
        </div>
      ))}
    </div>
  )
}