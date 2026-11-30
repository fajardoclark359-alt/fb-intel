"use client"

import { useEffect, useState } from "react"
import Navbar from "@/components/navbar"
import { api } from "@/lib/api"
import { useRouter } from "next/navigation"
import { ShieldAlert, Mail, Lock, LogOut, Info } from "lucide-react"

export default function SettingsPage() {
  const router = useRouter()
  const [user, setUser] = useState<{ email: string; role: string; id: number } | null>(null)
  const [loading, setLoading] = useState(false)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState("")
  const [success, setSuccess] = useState("")

  const [currentPassword, setCurrentPassword] = useState("")
  const [newPassword, setNewPassword] = useState("")
  const [confirmPassword, setConfirmPassword] = useState("")

  useEffect(() => {
    const token = localStorage.getItem("fb_intel_token")
    if (!token) {
      router.push("/login")
      return
    }
    loadUser()
  }, [router])

  const loadUser = async () => {
    try {
      const res = await api.auth.me()
      if (res.ok) setUser(await res.json())
    } catch (err) {
      console.error(err)
    }
  }

  const handleChangePassword = async (e: React.FormEvent) => {
    e.preventDefault()
    setError("")
    setSuccess("")
    setSaving(true)
    if (newPassword !== confirmPassword) {
      setError("New password and confirmation do not match")
      setSaving(false)
      return
    }
    if (newPassword.length < 6) {
      setError("New password must be at least 6 characters")
      setSaving(false)
      return
    }
    try {
      const res = await api.auth.changePassword(currentPassword, newPassword)
      if (res.ok) {
        setSuccess("Password updated successfully.")
        setCurrentPassword("")
        setNewPassword("")
        setConfirmPassword("")
      } else {
        const err = await res.json()
        setError(err.detail || "Failed to change password")
      }
    } catch (err) {
      setError("Change password failed. Is the backend running?")
    } finally {
      setSaving(false)
    }
  }

  const logout = () => {
    localStorage.removeItem("fb_intel_token")
    router.push("/login")
  }

  return (
    <div className="min-h-screen bg-gray-50 flex items-center justify-center pt-16">
      <div className="w-full max-w-md">
        <div className="bg-white p-8 rounded-xl shadow-sm border border-gray-100">
          <div className="flex items-center gap-2 mb-6">
            <ShieldAlert className="w-6 h-6 text-fb-blue" />
            <h2 className="text-xl font-bold text-gray-900">Settings</h2>
          </div>

          {user && (
            <>
              <div className="mb-6">
                <h3 className="text-sm font-semibold text-gray-900 mb-2">Account</h3>
                <table className="w-full text-left text-sm">
                  <tbody>
                    <tr>
                      <td className="px-2 py-2 text-gray-500 font-medium">Email</td>
                      <td className="px-2 py-2 text-gray-900">{user.email}</td>
                    </tr>
                    <tr>
                      <td className="px-2 py-2 text-gray-500 font-medium">Role</td>
                      <td className="px-2 py-2 text-gray-900 capitalize">{user.role}</td>
                    </tr>
                  </tbody>
                </table>
              </div>

              <form onSubmit={handleChangePassword} className="space-y-4 mb-6">
                <h3 className="text-sm font-semibold text-gray-900">Change Password</h3>
                <div>
                  <label className="block text-xs font-medium text-gray-500 mb-1">Current password</label>
                  <input
                    type="password"
                    className="pl-3 pr-3 py-2.5 w-full border border-gray-300 rounded-lg focus:ring-2 focus:ring-fb-blue focus:border-fb-blue outline-none"
                    value={currentPassword}
                    onChange={(e) => setCurrentPassword(e.target.value)}
                    required
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-gray-500 mb-1">New password</label>
                  <input
                    type="password"
                    className="pl-3 pr-3 py-2.5 w-full border border-gray-300 rounded-lg focus:ring-2 focus:ring-fb-blue focus:border-fb-blue outline-none"
                    value={newPassword}
                    onChange={(e) => setNewPassword(e.target.value)}
                    required
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-gray-500 mb-1">Confirm new password</label>
                  <input
                    type="password"
                    className="pl-3 pr-3 py-2.5 w-full border border-gray-300 rounded-lg focus:ring-2 focus:ring-fb-blue focus:border-fb-blue outline-none"
                    value={confirmPassword}
                    onChange={(e) => setConfirmPassword(e.target.value)}
                    required
                  />
                </div>
                <button
                  type="submit"
                  disabled={saving}
                  className="w-full py-2.5 bg-fb-blue text-white rounded-lg font-medium hover:bg-blue-700 disabled:opacity-60 flex items-center justify-center gap-2"
                >
                  {saving ? (
                    <span className="flex items-center gap-2">Saving...</span>
                  ) : (
                    <>
                      Update password <Info size={16} />
                    </>
                  )}
                </button>
              </form>

              {error && (
                <div className="mb-4 p-3 rounded-lg bg-red-50 border border-red-200 text-red-700 text-sm">
                  {error}
                </div>
              )}
              {success && (
                <div className="mb-4 p-3 rounded-lg bg-green-50 border border-green-200 text-green-700 text-sm">
                  {success}
                </div>
              )}

              <button
                onClick={logout}
                className="w-full py-2.5 text-gray-700 border border-gray-300 rounded-lg font-medium hover:bg-gray-50 flex items-center justify-center gap-2"
              >
                <LogOut size={16} /> Sign out
              </button>
            </>
          )}

          <p className="mt-6 text-center text-xs text-gray-400">
            FB-Intel v1.0.0 &bull; Facebook OSINT Dashboard
          </p>
        </div>
      </div>
    </div>
  )
}
