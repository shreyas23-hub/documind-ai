
import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{js,ts,jsx,tsx,mdx}"],
  theme: {
    extend: {
      colors: {
        ink: "#102A43",
        navy: "#123B5D",
        teal: "#0F8B8D",
        mist: "#F2F8FA",
        line: "#DCE7EC",
      },
      boxShadow: { soft: "0 18px 50px rgba(16,42,67,0.08)" },
    },
  },
  plugins: [],
};
export default config;
