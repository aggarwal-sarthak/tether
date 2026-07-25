import nextConfig from "eslint-config-next";

const eslintConfig = [
  ...nextConfig,
  {
    rules: {
      // ponytail: this app is a static export (no SSR) that reads browser-only
      // state (localStorage session, Date(), matchMedia) after mount to avoid
      // hydration mismatches. That requires setState inside an effect by
      // design, which is exactly what this rule flags. Downgrade instead of
      // restructuring correct code around an overly strict check.
      "react-hooks/set-state-in-effect": "off",
    },
  },
];

export default eslintConfig;
