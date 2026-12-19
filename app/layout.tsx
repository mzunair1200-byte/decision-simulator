import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "StrategyEngine — AI Decision Simulator",
  description: "Simulate the risk and outcomes of any decision before you make it.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
