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

function redirectToRelease(assetName, res) {
  // Let GitHub/CDN deliver large release assets directly. Render only redirects;
  // it does not proxy or buffer the executable, avoiding free-instance stream limits.
  res.writeHead(302, {
    "location": RELEASE_BASE + encodeURIComponent(assetName),
    "cache-control": "no-store"
  });
  res.end();
}

const server = http.createServer((req, res) => {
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

  if (url.pathname === "/downloads/windows") return redirectToRelease("PataPlug-Windows-x64.exe", res);
  if (url.pathname === "/downloads/android") return redirectToRelease("PataPlug-Android.apk", res);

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
