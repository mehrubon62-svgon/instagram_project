/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        bg: "#0a0a0a",
        surface: "#111111",
        card: "#1a1a1a",
        border: "#262626",
        muted: "#737373",
        text: "#fafafa",
        accent: "#3b82f6",
        danger: "#ef4444",
      },
      fontFamily: {
        sans: [
          "-apple-system",
          "BlinkMacSystemFont",
          "SF Pro Display",
          "SF Pro Text",
          "system-ui",
          "sans-serif",
        ],
      },
      maxWidth: {
        app: "430px",
      },
      animation: {
        "fade-up": "fadeUp 0.15s ease-out",
        "fade-in": "fadeIn 0.18s ease-out",
        "slide-up": "slideUp 0.28s cubic-bezier(0.34, 1.56, 0.64, 1)",
        "slide-down": "slideDown 0.2s cubic-bezier(0.4, 0, 1, 1)",
        "like-pop": "likePop 0.45s cubic-bezier(0.34, 1.56, 0.64, 1)",
        "heart-fly": "heartFly 0.85s cubic-bezier(0.18, 0.89, 0.32, 1.28) forwards",
        "double-tap": "doubleTap 0.85s cubic-bezier(0.18, 0.89, 0.32, 1.28) forwards",
        shimmer: "shimmer 1.4s linear infinite",
        "bump": "bump 0.35s cubic-bezier(0.34, 1.56, 0.64, 1)",
        "tab-pop": "tabPop 0.25s ease-out",
      },
      keyframes: {
        fadeUp: {
          "0%": { opacity: "0", transform: "translateY(8px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
        fadeIn: {
          "0%": { opacity: "0" },
          "100%": { opacity: "1" },
        },
        slideUp: {
          "0%": { transform: "translateY(100%)" },
          "100%": { transform: "translateY(0)" },
        },
        slideDown: {
          "0%": { transform: "translateY(0)" },
          "100%": { transform: "translateY(100%)" },
        },
        likePop: {
          "0%": { transform: "scale(1)" },
          "30%": { transform: "scale(1.35)" },
          "55%": { transform: "scale(0.85)" },
          "80%": { transform: "scale(1.08)" },
          "100%": { transform: "scale(1)" },
        },
        heartFly: {
          "0%": { opacity: "0", transform: "scale(0) rotate(-15deg)" },
          "15%": { opacity: "1", transform: "scale(1.2) rotate(0deg)" },
          "70%": { opacity: "1", transform: "scale(1) rotate(0deg)" },
          "100%": { opacity: "0", transform: "scale(0.6) translateY(-30px)" },
        },
        doubleTap: {
          "0%": { opacity: "0", transform: "translate(-50%, -50%) scale(0)" },
          "20%": { opacity: "1", transform: "translate(-50%, -50%) scale(1.4)" },
          "60%": { opacity: "1", transform: "translate(-50%, -50%) scale(1)" },
          "100%": { opacity: "0", transform: "translate(-50%, -50%) scale(0.8)" },
        },
        shimmer: {
          "0%": { backgroundPosition: "-400px 0" },
          "100%": { backgroundPosition: "400px 0" },
        },
        bump: {
          "0%": { transform: "scale(1)" },
          "50%": { transform: "scale(1.18)" },
          "100%": { transform: "scale(1)" },
        },
        tabPop: {
          "0%": { transform: "scale(1)" },
          "50%": { transform: "scale(1.18)" },
          "100%": { transform: "scale(1.08)" },
        },
      },
    },
  },
  plugins: [],
};
