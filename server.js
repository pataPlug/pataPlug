const http = require("node:http");
const fs = require("node:fs");
const path = require("node:path");

const PORT = Number(process.env.PORT || 3000);
const HOST = "0.0.0.0";
const PUBLIC_DIR = path.join(__dirname, "public");
const RELEASE_BASE = "https://github.com/pataPlug/pataPlug/releases/download/nightly/";

const MIME = {
  ".html": "text/html; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
  ".svg": "image/svg+xml",
  ".png": "image/png",
  ".ico": "image/x-icon"
};

async function downloadReleaseAsset(assetName, req, res) {
  try {
    const upstreamHeaders = {
      "User-Agent": "PataPlug-Download-Service",
      "Accept": "application/octet-stream"
    };
    if (req.headers.range) upstreamHeaders.Range = req.headers.range;
    if (req.headers["if-range"]) upstreamHeaders["If-Range"] = req.headers["if-range"];

    const fileResponse = await fetch(RELEASE_BASE + encodeURIComponent(assetName), {
      method: req.method === "HEAD" ? "HEAD" : "GET",
      headers: upstreamHeaders,
      signal: AbortSignal.timeout(600000)
    });

    if (!fileResponse.ok || (req.method !== "HEAD" && !fileResponse.body)) {
      const status = fileResponse.status === 404 ? 503 : (fileResponse.status === 416 ? 416 : 502);
      const headers = { "content-type": "text/plain; charset=utf-8", "cache-control": "no-store" };
      const contentRange = fileResponse.headers.get("content-range");
      if (contentRange) headers["content-range"] = contentRange;
      res.writeHead(status, headers);
      res.end(fileResponse.status === 404
        ? "This PataPlug download is being published. Please try again shortly."
        : "The PataPlug download server could not retrieve this file. Please try again.");
      return;
    }

    const headers = {
      "content-type": "application/octet-stream",
      "content-disposition": 'attachment; filename="' + assetName + '"',
      "cache-control": "public, max-age=300",
      "accept-ranges": fileResponse.headers.get("accept-ranges") || "bytes",
      "x-content-type-options": "nosniff"
    };
    for (const name of ["content-length", "content-range", "etag", "last-modified"]) {
      const value = fileResponse.headers.get(name);
      if (value) headers[name] = value;
    }

    res.writeHead(fileResponse.status, headers);
    if (req.method === "HEAD") { res.end(); return; }

    const reader = fileResponse.body.getReader();
    res.on("close", () => {
      if (!res.writableEnded) reader.cancel().catch(() => {});
    });

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      if (!res.write(Buffer.from(value))) {
        await new Promise((resolve, reject) => {
          res.once("drain", resolve);
          res.once("error", reject);
          res.once("close", resolve);
        });
        if (res.destroyed) {
          await reader.cancel().catch(() => {});
          return;
        }
      }
    }
    if (!res.destroyed) res.end();
  } catch (error) {
    console.error("PataPlug download proxy error:", error);
    if (!res.headersSent) {
      res.writeHead(502, { "content-type": "text/plain; charset=utf-8", "cache-control": "no-store" });
      res.end("PataPlug download is temporarily unavailable. Please try again.");
    } else if (!res.destroyed) {
      res.destroy(error);
    }
  }
}

const server = http.createServer(async (req, res) => {
  const url = new URL(req.url || "/", "http://localhost");

  if (url.pathname === "/health" || url.pathname === "/api/health") {
    res.writeHead(200, { "content-type": "application/json; charset=utf-8", "cache-control": "no-store" });
    res.end(JSON.stringify({ status: "ok", service: "PataPlug", timestamp: new Date().toISOString() }));
    return;
  }

  if (req.method !== "GET" && req.method !== "HEAD") {
    res.writeHead(405, { allow: "GET, HEAD", "content-type": "text/plain; charset=utf-8" });
    res.end("Method not allowed");
    return;
  }

  if (url.pathname === "/downloads/windows") return downloadReleaseAsset("PataPlug-Windows-x64.exe", req, res);
  if (url.pathname === "/downloads/android") return downloadReleaseAsset("PataPlug-Android.apk", req, res);

  let pathname;
  try { pathname = decodeURIComponent(url.pathname); }
  catch { res.writeHead(400); res.end("Bad request"); return; }

  const relative = pathname === "/" ? "index.html" : (pathname.startsWith("/") ? pathname.slice(1) : pathname);
  const filePath = path.resolve(PUBLIC_DIR, relative);
  if (!filePath.startsWith(PUBLIC_DIR + path.sep) && filePath !== path.join(PUBLIC_DIR, "index.html")) {
    res.writeHead(403); res.end("Forbidden"); return;
  }

  fs.readFile(filePath, (error, data) => {
    if (error) {
      const fallback = path.join(PUBLIC_DIR, "index.html");
      if (path.extname(relative) === "") {
        fs.readFile(fallback, (fallbackError, html) => {
          if (fallbackError) { res.writeHead(500); res.end("PataPlug website unavailable"); return; }
          res.writeHead(200, { "content-type": MIME[".html"], "cache-control": "no-cache" });
          res.end(req.method === "HEAD" ? undefined : html);
        });
        return;
      }
      res.writeHead(404, { "content-type": "text/plain; charset=utf-8" }); res.end("Not found");
      return;
    }
    res.writeHead(200, {
      "content-type": MIME[path.extname(filePath).toLowerCase()] || "application/octet-stream",
      "x-content-type-options": "nosniff",
      "referrer-policy": "strict-origin-when-cross-origin"
    });
    res.end(req.method === "HEAD" ? undefined : data);
  });
});

server.listen(PORT, HOST, () => console.log(`PataPlug web service listening on ${HOST}:${PORT}`));
process.on("SIGTERM", () => server.close(() => process.exit(0)));
process.on("SIGINT", () => server.close(() => process.exit(0)));
