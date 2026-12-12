import type { Metadata } from "next";
import { GeistSans } from "geist/font/sans";
import { GeistMono } from "geist/font/mono";
import Nav from "@/components/Nav";
import Footer from "@/components/Footer";
import "./globals.css";

export const metadata: Metadata = {
  title: { default: "PairsLab · ML-assisted ETF pairs arbitrage", template: "%s · PairsLab" },
  description:
    "Statistical arbitrage on 100 US ETFs: PCA and OPTICS pair selection, cointegration screening, an XGBoost trade filter and one honest out-of-sample test. NUS Fintech Society capstone.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className={`${GeistSans.variable} ${GeistMono.variable} antialiased`}>
      <body className="flex min-h-screen flex-col">
        <Nav />
        <main className="flex-1">{children}</main>
        <Footer />
      </body>
    </html>
  );
}
