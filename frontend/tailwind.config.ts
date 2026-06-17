import type { Config } from "tailwindcss"
const config: Config = {
  content: ["./src/**/*.{js,ts,jsx,tsx,mdx}"],
  theme: {
    extend: {
      colors: {
        brand: {
          50: "#ede9ff",
          100: "#c4b8ff",
          500: "#6c47ff",
          600: "#5538e0",
          700: "#3d27b0",
        },
      },
    },
  },
  plugins: [],
}
export default config
