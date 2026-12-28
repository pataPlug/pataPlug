const http = require("node:http");
const fs = require("node:fs");
const path = require("node:path");

const PORT = Number(process.env.PORT || 3000);
const HOST = "0.0.0.0";
const PUBLIC_DIR = path.join(__dirname, "public");
const RELEASE_API = "https://api.github.com/repos/pataPlug/pataPlug/releases/tags/nightly";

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
    const releaseResponse = await fetch(RELEASE_API, {
      headers: { "Accept": "application/vnd.github+json", "User-Agent": "PataPlug-Download-Service", "X-GitHub-Api-Version": "2022-11-28" },
      signal: AbortSignal.timeout(15000)
    });
    if (!releaseResponse.ok) {
      res.writeHead(503, { "content-type": "text/plain; charset=utf-8", "cache-control": "no-store" });
      res.end("This PataPlug download is not published yet. Please try again shortly.");
      return;
    }
    const release = await releaseResponse.json();
    const asset = (release.assets || []).find(item => item.name === assetName);
    if (!asset) {
      res.writeHead(503, { "content-type": "text/plain; charset=utf-8", "cache-control": "no-store" });
      res.end("This PataPlug download is being prepared and is not available yet.");
      return;
    }
    const fileResponse = await fetch(asset.browser_download_url, {
      headers: { "User-Agent": "PataPlug-Download-Service", "Accept": "application/octet-stream" },
      signal: AbortSignal.timeout(120000)
    });
    if (!fileResponse.ok || !fileResponse.body) {
      res.writeHead(502, { "content-type": "text/plain; charset=utf-8", "cache-control": "no-store" });
      res.end("The download server could not retrieve this file. Please try again.");
      return;
    }
    res.writeHead(200, {
      "content-type": asset.content_type || "application/octet-stream",
      "content-disposition": 'attachment; filename="' + assetName + '"',
      "content-length": String(asset.size),
      "cache-control": "public, max-age=300",
      "x-content-type-options": "nosniff"
    });
    if (req.method === "HEAD") { res.end(); return; }
    const reader = fileResponse.body.getReader();
    req.on("close", () => { try { reader.cancel(); } catch {} });
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      if (!res.write(Buffer.from(value))) await new Promise(resolve => res.once("drain", resolve));
    }
    res.end();
  } catch (error) {
    if (!res.headersSent) {
      res.writeHead(502, { "content-type": "text/plain; charset=utf-8", "cache-control": "no-store" });
      res.end("PataPlug download is temporarily unavailable. Please try again.");
    } else res.destroy(error);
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

  const relative = pathname === "/" ? "index.html" : pathname.replace(/^\/+/, "");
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
      res.writeHead(404, { "content-type": "text/plain; charset=utf-8" }); res.end("Not found"); return;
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
