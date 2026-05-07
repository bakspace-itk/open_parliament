import type { Metadata } from "next";

import { IdentityBanner } from "@/components/IdentityBanner";
import { IdentityProvider } from "@/lib/identity";
import "./globals.css";

export const metadata: Metadata = {
  title: "Open Parliament",
  description: "Demokratisk lovgivnings-wiki — gymnasiebekendtgørelsen",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="da">
      <body className="bg-stone-50 text-stone-900 antialiased">
        <IdentityProvider>
          <header className="border-b border-stone-200 bg-white">
            <div className="mx-auto max-w-4xl px-6 py-4">
              <a href="/" className="text-lg font-semibold">Open Parliament</a>
              <span className="ml-3 text-sm text-stone-500">Gymnasiebekendtgørelsen, demokratisk redigeret</span>
            </div>
          </header>
          <IdentityBanner />
          <main className="mx-auto max-w-4xl px-6 py-8">{children}</main>
          <footer className="mx-auto max-w-4xl px-6 py-12 text-xs text-stone-500">
            AI-output er rådgivende. Den rå lovtekst er altid den autoritative kilde. Se principper for AI-brug.
          </footer>
        </IdentityProvider>
      </body>
    </html>
  );
}
