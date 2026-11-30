import "./globals.css"

export const metadata = {
  title: "FB-Intel | Facebook OSINT Dashboard",
  description: "Facebook-only social listening and intelligence platform",
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  )
}