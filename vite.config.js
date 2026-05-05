import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import fs from "node:fs";
import path from "node:path";

function serveDataDirectory() {
  return {
    name: "serve-data-directory",
    configureServer(server) {
      server.middlewares.use("/data", (request, response, next) => {
        const requestUrl = new URL(request.url || "", "http://127.0.0.1");
        const relativePath = decodeURIComponent(requestUrl.pathname).replace(/^\/+/, "");
        const filePath = path.resolve(process.cwd(), "data", relativePath);
        const dataRoot = path.resolve(process.cwd(), "data");
        if (!filePath.startsWith(dataRoot) || !fs.existsSync(filePath) || !fs.statSync(filePath).isFile()) {
          next();
          return;
        }
        response.setHeader("Content-Type", contentType(filePath));
        fs.createReadStream(filePath).pipe(response);
      });
    },
  };
}

function contentType(filePath) {
  if (filePath.endsWith(".json")) return "application/json; charset=utf-8";
  if (filePath.endsWith(".png")) return "image/png";
  if (filePath.endsWith(".jpg") || filePath.endsWith(".jpeg")) return "image/jpeg";
  if (filePath.endsWith(".gif")) return "image/gif";
  return "application/octet-stream";
}

export default defineConfig({
  plugins: [react(), serveDataDirectory()],
  build: {
    outDir: "web-dist",
    emptyOutDir: true,
  },
  server: {
    fs: {
      allow: ["."],
    },
  },
});
