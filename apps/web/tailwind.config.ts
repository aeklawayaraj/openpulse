import type { Config } from "tailwindcss";

const config: Config = {
  darkMode: ["class"],
  content: [
    "./app/**/*.{ts,tsx}",
    "./components/**/*.{ts,tsx}",
    "./lib/**/*.{ts,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        canvas: "#060911",
        surface: {
          DEFAULT: "#0b111d",
          elevated: "#111a2b",
          subtle: "#080d17",
        },
        line: {
          DEFAULT: "#1b2538",
          strong: "#293852",
        },
        ink: {
          DEFAULT: "#e8eef8",
          secondary: "#9fb0c7",
          muted: "#8496ad",
        },
        pulse: {
          DEFAULT: "#22c55e",
          strong: "#16a34a",
          muted: "rgba(34, 197, 94, 0.11)",
          border: "rgba(34, 197, 94, 0.28)",
        },
      },
      fontFamily: {
        sans: [
          "ui-sans-serif",
          "system-ui",
          "-apple-system",
          "BlinkMacSystemFont",
          '"Segoe UI"',
          "Roboto",
          '"Helvetica Neue"',
          "Arial",
          "sans-serif",
        ],
        mono: [
          "ui-monospace",
          "SFMono-Regular",
          "Menlo",
          "Monaco",
          "Consolas",
          '"Liberation Mono"',
          "monospace",
        ],
      },
      boxShadow: {
        panel: "inset 0 1px 0 0 rgba(255, 255, 255, 0.03), 0 1px 2px 0 rgba(0, 0, 0, 0.35)",
        control: "inset 0 1px 2px 0 rgba(0, 0, 0, 0.4)",
      },
    },
  },
  plugins: [],
};

export default config;
