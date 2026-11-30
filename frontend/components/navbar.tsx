"use client"

import { useState } from "react"
import Link from "next/link"
import { useRouter } from "next/navigation"
import { LogOut, ShieldAlert, Users, Search, BarChart3, Settings, Plus, Bell, Monitor } from "lucide-react"
import { api } from "@/lib/api"

export default function Navbar() {
  const router = useRouter()
  const [user, setUser] = useState<{ email: string; role: string } | null>(null)

  const logout = () => {
    localStorage.removeItem("fb_intel_token")
    router.push("/login")
  }

  return (
    <nav className="fixed top-0 w-full bg-white border-b border-gray-200 z-50">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex justify-between h-16 items-center">
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 bg-fb-blue rounded-lg flex items-center justify-center text-white font-bold">
              F
            </div>
            <Link href="/" className="font-bold text-xl tracking-tight text-gray-900">
              FB-Intel
            </Link>
          </div>

          <div className="hidden md:flex items-center gap-6">
            <nav-link href="/" icon={<BarChart3 size={18} />} label="Dashboard" />
            <nav-link href="/search" icon={<Search size={18} />} label="Search" />
            <nav-link href="/saved-searches" icon={<Users size={18} />} label="Saved Searches" />
            <nav-link href="/pages" icon={<ShieldAlert size={18} />} label="Pages" />
            <nav-link href="/alerts" icon={<Bell size={18} />} label="Alerts" />
            <nav-link href="/webhooks" icon={<Monitor size={18} />} label="Webhooks" />
            <nav-link href="/settings" icon={<Settings size={18} />} label="Settings" />
          </div>

          <div className="flex items-center gap-4">
            {user ? (
              <div className="flex items-center gap-3 px-3 py-1 bg-gray-100 rounded-full">
                <span className="text-sm text-gray-600">{user.email}</span>
                <button onClick={logout} className="text-gray-500 hover:text-gray-900">
                  <LogOut size={16} />
                </button>
              </div>
            ) : (
              <div className="flex items-center gap-3">
                <button
                  onClick={() => router.push("/login")}
                  className="px-4 py-2 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-md hover:bg-gray-50"
                >
                  Sign in
                </button>
                <button
                  onClick={() => router.push("/register")}
                  className="px-4 py-2 text-sm font-medium text-white bg-fb-blue rounded-md hover:bg-blue-700"
                >
                  Get Started
                </button>
              </div>
            )}
          </div>
        </div>
      </div>
    </nav>
  )
}

function navLink({ href, icon, label }: { href: string; icon: JSX.Element; label: string }) {
  return (
    <Link href={href} className="flex items-center gap-2 px-3 py-2 rounded-md text-sm font-medium text-gray-600 hover:bg-gray-100 hover:text-gray-900 transition">
      {icon}
      {label}
    </Link>
  )
}