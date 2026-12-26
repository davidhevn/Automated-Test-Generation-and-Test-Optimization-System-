import { bindings, defineConfig, defineContainer, defineWorker, exports } from "cf/config";
import * as entrypoint from "./src/worker.ts" with { type: "cf-worker" };

const autotestoptContainer = defineContainer({
  name: "autotestopt-container",
  image: {
    dockerfile: "./Dockerfile.cloudflare",
  },
  instanceType: "basic",
  maxInstances: 2,
});

const worker = defineWorker({
  name: "autotestopt-system",
  compatibilityDate: "2026-12-26",
  entrypoint,
  domains: ["autotestopt.ap.vn", "www.autotestopt.ap.vn"],
  env: {
    AUTOTESTOPT_CONTAINER: bindings.durableObject({
      worker: "autotestopt-system",
      exportName: "AutoTestOptContainer",
    }),
    APP_ENV: bindings.text("production"),
    LLM_PROVIDER: bindings.text("gemini"),
    GEMINI_MODEL: bindings.text("gemini-2.5-flash"),
    DATABASE_URL: bindings.text("sqlite:////app/data/autotestopt.db"),
  },
  exports: {
    AutoTestOptContainer: exports.durableObject({
      storage: "sqlite",
      container: autotestoptContainer,
    }),
  },
});

export default defineConfig({
  worker,
  containers: [autotestoptContainer],
});
