import { ImageResponse } from "next/og";

// Social share card (1200x630), generated at build time.
export const alt = "StrategyEngine — AI Decision Simulator";
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

export default function OpengraphImage() {
  return new ImageResponse(
    (
      <div
        style={{
          width: "100%", height: "100%", display: "flex", flexDirection: "column",
          justifyContent: "center", padding: 80, color: "white",
          background: "radial-gradient(circle at 80% 20%, #4f46e5 0%, #05060f 55%)",
        }}
      >
        <div style={{ fontSize: 34, color: "#a5b4fc", letterSpacing: 4, display: "flex" }}>AI DECISION SIMULATOR</div>
        <div style={{ fontSize: 96, fontWeight: 800, marginTop: 20, display: "flex" }}>StrategyEngine</div>
        <div style={{ fontSize: 38, color: "#cbd5e1", marginTop: 24, maxWidth: 900, display: "flex" }}>
          Know the risk before you decide. Worst case, likely case, best case — in seconds.
        </div>
      </div>
    ),
    size,
  );
}
