import path from "node:path";
import { defineConfig } from "vitest/config";

export default defineConfig({
  resolve: {
    alias: {
      "@": path.resolve("src"),
      "@generated": path.resolve("generated"),
      "server-only": path.resolve("src/lib/empty.ts"),
    },
  },
  test: { include: ["src/**/*.test.ts"] },
});
