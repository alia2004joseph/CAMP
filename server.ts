import http from "node:http";
import fs from "node:fs";
import path from "node:path";

const PORT = Number(process.env.PREVIEW_PORT) || 3000;
const HOST = "0.0.0.0";
const ROOT_DIR = process.cwd();

const MIME_TYPES: Record<string, string> = {
  ".css": "text/css; charset=utf-8",
  ".html": "text/html; charset=utf-8",
  ".jpeg": "image/jpeg",
  ".jpg": "image/jpeg",
  ".png": "image/png",
  ".svg": "image/svg+xml",
  ".webp": "image/webp",
  ".json": "application/json; charset=utf-8",
};

const PREVIEW_HTML = `<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>STEM Academy | Bootcamp 2027</title>
    <meta name="description" content="Registration portal for the STEM Academy Bootcamp 2027 in Kitovu and Nagalama." />
    <link rel="stylesheet" href="/styles/styles.css" />
    <style>
      body { margin: 0; background: #f8fafc; color: #0f172a; font-family: "DM Sans", "Segoe UI", Roboto, Arial, sans-serif; }
      .preview-shell { max-width: 1120px; margin: 0 auto; padding: 1.5rem 1.25rem 3rem; }
      .preview-top { display: flex; align-items: center; justify-content: space-between; gap: 1rem; padding-bottom: 0.75rem; margin-bottom: 1rem; border-bottom: 1px solid #e2e8f0; }
      .preview-hero { display: grid; grid-template-columns: 1.15fr 0.85fr; gap: 1.5rem; align-items: center; padding: 1.5rem; border-radius: 24px; background: linear-gradient(145deg, #0b152b 0%, #132347 100%); color: #ffffff; box-shadow: 0 20px 48px rgba(11, 21, 43, 0.18); }
      .preview-hero img { width: 100%; border-radius: 16px; display: block; }
      .preview-note { margin-top: 1.25rem; padding: 0.95rem 1.15rem; border-radius: 14px; border: 1px solid #fed7aa; background: #fff7ed; color: #7c2d12; font-size: 0.92rem; }
      @media (max-width: 768px) { .preview-hero { grid-template-columns: 1fr; } }
    </style>
  </head>
  <body>
    <main class="preview-shell">
      <div class="preview-top">
        <div class="stem-brand">
          <div class="stem-mark" aria-hidden="true">✦</div>
          <div>STEM ACADEMY<small>DISCOVER · CREATE · CONNECT · INNOVATE</small></div>
        </div>
        <div class="stem-topline-meta">STEM Bootcamp · January 2027</div>
      </div>

      <section class="preview-hero">
        <div class="stem-hero-copy">
          <div class="stem-kicker">STEM Academy · January 2027 · Uganda</div>
          <h1>STEM BOOTCAMP <span class="stem-highlight">2027</span></h1>
          <p class="stem-hero-lead">
            Discover, create, connect, and innovate through a five-day hands-on technology and innovation camp—combining robotics, coding, AI, mentorship, and 20+ camp games.
          </p>
          <div class="stem-hero-fee-row">
            <span class="stem-hero-fee">UGX 150,000</span>
            <span class="stem-hero-fee-note">Full 5-day bootcamp · Virtual &amp; Physical sessions</span>
          </div>
          <div class="stem-hero-venues">
            <div class="stem-hero-venue">
              <strong>St Henry's College, Kitovu</strong>
              <span>4–8 January 2027</span>
            </div>
            <div class="stem-hero-venue">
              <strong>St Joseph's SS, Nagalama</strong>
              <span>11–15 January 2027</span>
            </div>
          </div>
        </div>
        <div>
          <img src="/assets/images/bootcamp-registration-flyer.jpeg" alt="Official STEM Bootcamp 2027 Registration Flyer" />
        </div>
      </section>

      <div class="preview-note">
        <strong>Streamlit Application Preview Notice:</strong> This portal is built in Python &amp; Streamlit (<code>app.py</code>) for Streamlit Cloud deployment with Google Sheets integration and Admin PDF reports. Run <code>streamlit run app.py</code> in a Python environment with <code>requirements.txt</code> installed for the full interactive registration &amp; Admin Dashboard experience.
      </div>
    </main>
  </body>
</html>`;

function resolveSafePath(urlPath: string): string | null {
  let decoded = "";
  try {
    decoded = decodeURIComponent(urlPath.split("?")[0]);
  } catch {
    return null;
  }
  const cleanPath = decoded.replace(/^\/+/, "");
  if (!cleanPath) return null;
  const resolved = path.resolve(ROOT_DIR, cleanPath);
  if (!resolved.startsWith(ROOT_DIR + path.sep)) return null;
  return resolved;
}

const server = http.createServer((req, res) => {
  const reqUrl = req.url || "/";
  const pathname = reqUrl.split("?")[0];

  if (pathname === "/health") {
    res.writeHead(200, { "Content-Type": MIME_TYPES[".json"] });
    res.end(JSON.stringify({ status: "ok", app: "stem-academy-bootcamp-2027" }));
    return;
  }

  if (pathname === "/" || pathname === "/index.html") {
    res.writeHead(200, { "Content-Type": MIME_TYPES[".html"] });
    res.end(PREVIEW_HTML);
    return;
  }

  if (pathname.startsWith("/assets/") || pathname.startsWith("/styles/")) {
    const target = resolveSafePath(pathname);
    if (target && fs.existsSync(target) && fs.statSync(target).isFile()) {
      const ext = path.extname(target).toLowerCase();
      res.writeHead(200, { "Content-Type": MIME_TYPES[ext] || "application/octet-stream" });
      fs.createReadStream(target).pipe(res);
      return;
    }
  }

  res.writeHead(404, { "Content-Type": "text/plain; charset=utf-8" });
  res.end("Not found");
});

server.listen(PORT, HOST, () => {
  console.log(`Preview server listening on http://${HOST}:${PORT}`);
});
