// SPDX-License-Identifier: AGPL-3.0-or-later
import { readApprovals } from "./approval-status.mjs";
import { readStatus } from "./queue-status.mjs";
import { livePath, readLive } from "./live-status.mjs";
import { createServer } from "node:http";
import { existsSync, readFileSync, realpathSync, statSync } from "node:fs";
import { resolve, relative, extname, dirname } from "node:path";
import { fileURLToPath } from "node:url";
const HERE = dirname(fileURLToPath(import.meta.url));
export function createExplorerServer({
  queueDB = null,
  liveDB = null,
  directory = existsSync(resolve(HERE, "dist"))
    ? resolve(HERE, "dist")
    : resolve(HERE, "node_modules/.simurgh-explorer-dist"),
} = {}) {
  const base = realpathSync(directory);
  return createServer((req, res) => {
    res.setHeader("X-Content-Type-Options", "nosniff");
    res.setHeader("Cache-Control", "no-store");
    res.setHeader(
      "Content-Security-Policy",
      "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self' data:; base-uri 'none'; frame-ancestors 'none'; form-action 'none'"
    );
    const hosts = new Set([
      `127.0.0.1:${req.socket.localPort}`,
      `localhost:${req.socket.localPort}`,
    ]);
    if (!hosts.has(req.headers.host)) {
      res.writeHead(403);
      res.end("Invalid host");
      return;
    }
    if (!["GET", "HEAD"].includes(req.method)) {
      res.writeHead(405);
      res.end("Read only");
      return;
    }
    if (
      req.headers.origin &&
      ![
        `http://127.0.0.1:${req.socket.localPort}`,
        `http://localhost:${req.socket.localPort}`,
      ].includes(req.headers.origin)
    ) {
      res.writeHead(403);
      res.end("Cross-origin request refused");
      return;
    }
    try {
      const pathname = decodeURIComponent(new URL(req.url, "http://localhost").pathname);
      if (pathname.includes("\0") || pathname.split("/").includes("..")) throw new Error("path");
      if (pathname === "/approval-status.json" && req.url !== pathname) {
        res.writeHead(400).end();
        return;
      }
      const reader = {
        "/approval-status.json": readApprovals,
        "/queue-status.json": queueDB && (() => readStatus(queueDB)),
        "/live-status.json": liveDB && (() => readLive(liveDB)),
      };
      if (Object.hasOwn(reader, pathname)) {
        if (req.headers["sec-fetch-site"] && req.headers["sec-fetch-site"] !== "same-origin") {
          res.writeHead(403).end();
          return;
        }
        res.setHeader("Content-Type", "application/json; charset=utf-8");
        res.setHeader("Cross-Origin-Resource-Policy", "same-origin");
        let data = null;
        if (reader[pathname]) {
          try {
            data = reader[pathname]();
          } catch {
            data = { unavailable: true };
          }
        }
        res.writeHead(200);
        res.end(req.method === "HEAD" ? undefined : JSON.stringify(data));
        return;
      }
      const path = realpathSync(resolve(base, "." + (pathname === "/" ? "/index.html" : pathname)));
      if (relative(base, path).startsWith("..") || !statSync(path).isFile())
        throw new Error("path");
      const type = {
        ".html": "text/html; charset=utf-8",
        ".js": "text/javascript; charset=utf-8",
        ".css": "text/css; charset=utf-8",
        ".json": "application/json; charset=utf-8",
        ".svg": "image/svg+xml",
        ".png": "image/png",
        ".zip": "application/zip",
        // Served as the bytes it is. Naming an encoding would make the browser unpack it, and a
        // sealed file's root is the hash of the packed bytes.
        ".gz": "application/gzip",
      }[extname(path)];
      if (!type) throw new Error("type");
      res.setHeader("Content-Type", type);
      res.writeHead(200);
      res.end(req.method === "HEAD" ? undefined : readFileSync(path));
    } catch {
      res.writeHead(404);
      res.end("Not found");
    }
  });
}
// Main-module guard. `import.meta.url` is the loader's REAL, percent-encoded path; `process.argv[1]`
// is whatever the shell passed. Compared as text, a verifier launched through a symlinked
// directory (`/tmp` on macOS) or a path containing a space never runs and exits 0 printing
// nothing (audit C-1, 31 October 2026). Both sides are resolved to the physical path here.
function isMainModule(moduleUrl) {
  try {
    return Boolean(process.argv[1]) && realpathSync(process.argv[1]) === fileURLToPath(moduleUrl);
  } catch {
    return false;
  }
}

if (isMainModule(import.meta.url)) {
  // A person started this from a shell: a reason it cannot start is one line, not a trace.
  const stop = (line) => {
    console.error(line);
    process.exit(1);
  };
  const port = Number(process.env.SIMURGH_EXPLORER_PORT || 4173);
  if (!Number.isInteger(port) || port < 1024 || port > 65535)
    stop("Invalid SIMURGH_EXPLORER_PORT: use a whole number from 1024 to 65535.");
  let server;
  try {
    server = createExplorerServer({ queueDB: process.env.SIMURGH_QUEUE_DB, liveDB: livePath() });
  } catch (error) {
    if (error.code !== "ENOENT") throw error;
    stop("The explorer is not built yet: run `npm run build` in tools/simurgh-explorer first.");
  }
  server.on("error", (error) => {
    if (error.code !== "EADDRINUSE") throw error;
    stop(
      `Port ${port} on 127.0.0.1 is already in use: stop what holds it, or set SIMURGH_EXPLORER_PORT to another port.`
    );
  });
  server.listen(port, "127.0.0.1", () => console.log(`Simurgh explorer: http://127.0.0.1:${port}`));
}
