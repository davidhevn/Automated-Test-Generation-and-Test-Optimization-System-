import { DurableObject } from "cloudflare:workers";

export interface Env {
  AUTOTESTOPT_CONTAINER: DurableObjectNamespace<AutoTestOptContainer>;
  APP_ENV?: string;
  LLM_PROVIDER?: string;
  GEMINI_MODEL?: string;
  GEMINI_API_KEY?: string;
  DATABASE_URL?: string;
}

const CONTAINER_PORT = 8000;

export class AutoTestOptContainer extends DurableObject<Env> {
  private ready = false;

  private async ensureRunning(): Promise<void> {
    const container = this.ctx.container;
    if (!container) {
      throw new Error("Container runtime is not bound to this Durable Object.");
    }

    if (!container.running) {
      this.ready = false;
      const containerEnv: Record<string, string> = {
        PORT: String(CONTAINER_PORT),
        APP_ENV: this.env.APP_ENV || "production",
        LLM_PROVIDER: this.env.LLM_PROVIDER || "gemini",
        GEMINI_MODEL: this.env.GEMINI_MODEL || "gemini-2.5-flash",
        DATABASE_URL: this.env.DATABASE_URL || "sqlite:////app/data/autotestopt.db",
      };
      if (this.env.GEMINI_API_KEY) {
        containerEnv.GEMINI_API_KEY = this.env.GEMINI_API_KEY;
      }
      container.start({
        enableInternet: true,
        env: containerEnv,
      });
    }

    if (this.ready) return;

    const port = container.getTcpPort(CONTAINER_PORT);
    for (let attempt = 0; attempt < 60; attempt++) {
      try {
        const res = await port.fetch("http://container/api/health", {
          signal: AbortSignal.timeout(1000),
        });
        if (res.ok) {
          this.ready = true;
          return;
        }
      } catch {
        // Container is still booting uvicorn
      }
      await new Promise((resolve) => setTimeout(resolve, 250));
    }

    throw new Error("AutoTestOpt container failed to become ready in time.");
  }

  async fetch(request: Request): Promise<Response> {
    await this.ensureRunning();
    const url = new URL(request.url);
    url.protocol = "http:";
    const forwardedRequest = new Request(url.toString(), request);
    return this.ctx.container!.getTcpPort(CONTAINER_PORT).fetch(forwardedRequest);
  }
}

export default {
  async fetch(request: Request, env: Env): Promise<Response> {
    const id = env.AUTOTESTOPT_CONTAINER.idFromName("main");
    const stub = env.AUTOTESTOPT_CONTAINER.get(id);
    return stub.fetch(request);
  },
};
