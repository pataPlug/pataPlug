const http = require("node:http");
const fs = require("node:fs");
const fsp = require("node:fs/promises");
const path = require("node:path");
const { Readable } = require("node:stream");
const { pipeline } = require("node:stream/promises");

const PORT = Number(process.env.PORT || 3000);
const HOST = "0.0.0.0";
const PUBLIC_DIR = path.join(__dirname, "public");
// Render serves the file from its own domain. The release is fetched once into
// the instance's temporary cache, then served locally with byte-range support.
const CACHE_DIR = process.env.PATAPLUG_DOWNLOAD_CACHE || "/tmp/pataplug-downloads";
const RELEASE_BASE = "https://github.com/pataPlug/pataPlug/releases/download/nightly/";
const assets = {
  windows: "PataPlug-Setup-x64.exe",
  android: "PataPlug-Android.apk"
};
const downloadsInProgress = new Map();

const MIME = {
  ".html": "text/html; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
  ".svg": "image/svg+xml",
  ".png": "image/png",
  ".ico": "image/x-icon"
};

async function ensureCached(assetName) {
  const finalPath = path.join(CACHE_DIR, assetName);
  try {
    const stat = await fsp.stat(finalPath);
    if (stat.isFile() && stat.size > 0) return finalPath;
  } catch {}

  if (downloadsInProgress.has(assetName)) return downloadsInProgress.get(assetName);

  const task = (async () => {
    await fsp.mkdir(CACHE_DIR, { recursive: true });
    const tempPath = finalPath + ".part";
    await fsp.rm(tempPath, { force: true });
    const response = await fetch(RELEASE_BASE + encodeURIComponent(assetName), {
      headers: { "User-Agent": "PataPlug-Render-Download" },
      signal: AbortSignal.timeout(900000)
    });
    if (!response.ok || !response.body) {
      throw new Error("GitHub release asset unavailable: HTTP " + response.status);
    }
    await pipeline(Readable.fromWeb(response.body), fs.createWriteStream(tempPath));
    const stat = await fsp.stat(tempPath);
    if (!stat.size) throw new Error("Downloaded release asset is empty");
    await fsp.rename(tempPath, finalPath);
    console.log("Cached PataPlug release asset", assetName, stat.size, "bytes");
    return finalPath;
  })();

  downloadsInProgress.set(assetName, task);
  try { return await task; }
  finally { downloadsInProgress.delete(assetName); }
}

async function serveDownload(assetName, req, res) {
  try {
    const filePath = await ensureCached(assetName);
    const stat = await fsp.stat(filePath);
    const size = stat.size;
    const headers = {
      "content-type": "application/octet-stream",
      "content-disposition": 'attachment; filename="' + assetName + '"',
      "content-length": size,
      "accept-ranges": "bytes",
      "cache-control": "public, max-age=300",
      "x-content-type-options": "nosniff"
    };

    let start = 0;
    let end = size - 1;
    if (req.headers.range) {
      const match = /^bytes=(\d*)-(\d*)$/.exec(req.headers.range);
      if (!match || (!match[1] && !match[2])) {
        res.writeHead(416, { "content-range": "bytes */" + size });
        res.end();
        return;
      }
      if (!match[1]) {
        const suffix = Number(match[2]);
        start = Math.max(0, size - suffix);
      } else {
        start = Number(match[1]);
        if (match[2]) end = Math.min(size - 1, Number(match[2]));
      }
      if (start >= size || end < start) {
        res.writeHead(416, { "content-range": "bytes */" + size });
        res.end();
        return;
      }
      headers["content-length"] = end - start + 1;
      headers["content-range"] = "bytes " + start + "-" + end + "/" + size;
      res.writeHead(206, headers);
    } else {
      res.writeHead(200, headers);
    }

    if (req.method === "HEAD") { res.end(); return; }
    const stream = fs.createReadStream(filePath, { start, end });
    stream.on("error", error => {
      console.error("PataPlug local download stream failed:", error);
      if (!res.headersSent) res.writeHead(500);
      res.destroy(error);
    });
    stream.pipe(res);
  } catch (error) {
    console.error("PataPlug download cache error:", error);
    if (!res.headersSent) {
      res.writeHead(503, { "content-type": "text/plain; charset=utf-8", "cache-control": "no-store" });
      res.end("PataPlug download is temporarily preparing. Please try again shortly.");
    } else {
      res.destroy(error);
    }
  }
}

const { handleBilling } = require("./billing");

const server = http.createServer(async (req, res) => {
  const url = new URL(req.url || "/", "http://localhost");

  if (await handleBilling(req, res, url)) return;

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

  if (url.pathname === "/download" || url.pathname === "/download/windows" || url.pathname === "/downloads/windows") return serveDownload(assets.windows, req, res);
  if (url.pathname === "/downloads/android") return serveDownload(assets.android, req, res);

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
