"use client"

import { useEffect, useState } from "react"
import { useRouter, useSearchParams } from "next/navigation"
import { CheckCircle, Facebook, ArrowRight } from "lucide-react"

export default function OAuthSuccessPage() {
  const router = useRouter()
  const searchParams = useSearchParams()
  const [status, setStatus] = useState<"pending" | "success" | "error">("pending")
  const [message, setMessage] = useState("")

  useEffect(() => {
    const token = searchParams.get("token")
    if (token) {
      localStorage.setItem("fb_intel_token", token)
      setStatus("success")
      setMessage("Facebook account connected successfully!")
      setTimeout(() => {
        router.push("/")
      }, 1500)
    } else {
      setStatus("error")
      setMessage("No token received from Facebook.")
    }
  }, [searchParams, router])

  return (
    <div className="min-h-screen bg-gray-50 flex items-center justify-center pt-16">
      <div className="w-full max-w-md">
        <div className="bg-white p-8 rounded-xl shadow-sm border border-gray-100 text-center">
          <div className={`flex items-center justify-center gap-2 mb-6 p-3 rounded-full ${
            status === "success" ? "bg-green-100 text-green-600" : "bg-red-100 text-red-600"
          }`}>
            {status === "success" ? <CheckCircle size={24} /> : <Facebook size={24} />}
          </div>
          <h2 className="text-xl font-bold text-gray-900 mb-2">
            {status === "success" ? "Connected!" : "Connection Failed"}
          </h2>
          <p className="text-gray-600 text-sm mb-6">{message}</p>

          {status === "success" ? (
            <div className="flex justify-center">
              <button
                onClick={() => router.push("/")}
                className="px-6 py-2.5 bg-fb-blue text-white rounded-lg font-medium hover:bg-blue-700 flex items-center gap-2"
              >
                Go to Dashboard <ArrowRight size={16} />
              </button>
            </div>
          ) : (
            <div className="flex justify-center">
              <button
                onClick={() => router.push("/login")}
                className="px-6 py-2.5 bg-white text-gray-700 border border-gray-300 rounded-lg font-medium hover:bg-gray-50 flex items-center gap-2"
              >
                Try Again
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}