import type { Metadata } from "next";
import { Inter } from "next/font/google";
import { Toaster } from "sonner";
import "./globals.css";

const inter = Inter({ subsets: ["latin"], variable: "--font-inter" });

export const metadata: Metadata = {
  title: "Meeting Summarizer",
  description: "Automatic transcription and intelligent meeting summaries",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className="dark" suppressHydrationWarning>
      <body className={`${inter.variable} font-sans antialiased`}>
        {/* Ambient background */}
        <div className="fixed inset-0 -z-10 bg-background" aria-hidden>
          <div
            className="absolute inset-0 opacity-100"
            style={{
              background:
                "radial-gradient(ellipse 90% 55% at 50% -5%, rgba(99,102,241,0.10) 0%, transparent 65%)",
            }}
          />
          <div
            className="absolute bottom-0 left-0 right-0 h-[50vh] opacity-60"
            style={{
              background:
                "radial-gradient(ellipse 60% 40% at 80% 110%, rgba(99,102,241,0.06) 0%, transparent 60%)",
            }}
          />
        </div>

        {/* Header */}
        <header className="fixed top-0 inset-x-0 z-50 h-14 glass border-b border-white/[0.06] inset-highlight">
          <div className="h-full max-w-5xl mx-auto px-6 flex items-center">
            <div className="flex items-center gap-2.5">
              <div className="w-7 h-7 rounded-lg bg-primary/10 border border-primary/20 flex items-center justify-center glow-primary-xs">
                <svg
                  xmlns="http://www.w3.org/2000/svg"
                  width="14"
                  height="14"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  className="text-primary"
                >
                  <path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3Z" />
                  <path d="M19 10v2a7 7 0 0 1-14 0v-2" />
                  <line x1="12" x2="12" y1="19" y2="22" />
                </svg>
              </div>
              <span className="text-sm font-semibold tracking-tight text-foreground/90">
                Meeting Summarizer
              </span>
            </div>
          </div>
        </header>

        {/* Main */}
        <main className="pt-14 min-h-screen">
          <div className="max-w-5xl mx-auto px-6 py-10">{children}</div>
        </main>

        <Toaster
          position="top-right"
          theme="dark"
          toastOptions={{
            classNames: {
              toast:
                "!glass-strong !border-white/[0.09] !text-foreground !shadow-elevated !rounded-xl",
              title: "!text-sm !font-medium",
              description: "!text-xs !text-muted-foreground",
              actionButton: "!bg-primary !text-primary-foreground",
              cancelButton: "!bg-secondary !text-secondary-foreground",
              success: "!border-emerald-500/20",
              error: "!border-red-500/20",
            },
          }}
        />
      </body>
    </html>
  );
}
