# Merged Official Documentation

## 1. Exa Search API - 100 Results

Official: https://docs.exa.ai/reference/search

Endpoint: POST https://api.exa.ai/search
Headers: x-api-key: EXA_API_KEY, Content-Type: application/json
Body:
{
  "query": "string",
  "numResults": 100,
  "type": "auto",
  "contents": {"text": true}
}
Optional: includeDomains, excludeDomains, category, livecrawl
Response: { "results": [{ "url": "...", "title": "...", "text": "...", "score": 0.9, "publishedDate": "..." }], "requestId": "..." }
Notes: numResults maximum is 100 per call. For more results use multiple queries with varied wording and deduplicate by canonical URL.

## 2. Exa Contents API

Official: https://docs.exa.ai/reference/contents

Endpoint: POST https://api.exa.ai/contents
Headers: x-api-key: EXA_API_KEY
Body:
{
  "urls": ["https://example.com"],
  "text": true,
  "highlights": true,
  "summary": true,
  "livecrawl": "preferred"
}
Response: { "results": [{ "url": "...", "title": "...", "text": "...", "highlights": ["..."], "summary": "..." }] }
Supports: JavaScript-rendered pages, PDFs, livecrawl fallback.
Usage: Call with up to 100 URLs per request for inexpensive pre-screening before browser automation.

## 3. InstaVM Sandboxes

Official: https://instavm.io/docs/concepts/sandboxes

Sandboxes are isolated Firecracker microVMs with dedicated kernel, filesystem, memory, CPU, network stack.
Boot time <200ms, warm reuse <10ms, snapshot restore <500ms.
Lifecycle: Boot -> Active -> Terminated. State persists between execute() calls within same session.
Defaults: vCPU 2 (1-8), Memory 512 MB (256-8192 MB)
Security: No shared filesystem/memory, deny-by-default egress, root in VM does not grant host access.
Base images include Python 3.11+, Node.js 18+, curl, wget, git, ffmpeg, imagemagick.
Environment variables injected at creation via env parameter.

## 4. InstaVM Browser Automation

Official: https://instavm.io/docs/sdks/python/browser-automation

Python SDK:
from instavm import InstaVM
client = InstaVM('your_api_key')
session = client.browser.create_session(viewport_width=1920, viewport_height=1080)
session.navigate("https://example.com", wait_timeout=30000)
session.click("button.submit", force=False, timeout=30000)
session.fill("input[name='email']", "user@example.com")
session.type("input#search", "search query", delay=100)
session.scroll(selector="div.content")
session.scroll(x=0, y=500)
session.wait_for("load", timeout=30000)
session.wait_for("visible", selector="div.content", timeout=5000)
screenshot_base64 = session.screenshot(full_page=True)
screenshot_base64 = session.screenshot(full_page=False, clip={"x": 0, "y": 0, "width": 800, "height": 600})
elements = session.extract_elements(selector="a", attributes=["href", "text"])
session.close()
Context manager:
with client.browser.create_session() as session:
    session.navigate("https://example.com")
List sessions: client.list_browser_sessions()

## 5. InstaVM Snapshots

Official: https://instavm.io/docs/concepts/snapshots

Two creation modes:
1. From running VM: POST /v1/vms/{vm_id}/snapshot
   CLI: instavm snapshot create <vm_id> --name python-ml-environment
   Python: client.vms.snapshot(vm_id=vm["vm_id"], wait=True, name="python-ml-environment")
2. From OCI image: POST /v1/snapshots
   Required: oci_image (e.g., docker.io/library/python:3.11-slim)
   Optional: name, vcpu_count (1-8), memory_mb (128-8192), type (user/system), build_args
   build_args fields: extra_apt_packages, extra_pip_packages, extra_npm_packages, git_clone_url, git_clone_branch, disk_size_gb (1-3), envs, post_build_cmd
   Example build: instavm snapshot build docker.io/library/python:3.11-slim --name python-3.11-data-stack --extra-apt-packages "git ffmpeg" --extra-pip-packages "numpy pandas"
   Async build: poll client.snapshots.get(snapshot_id) until status ready or failed.

## 6. InstaVM NixOS nix-dev

Official: https://instavm.io/blog/nixos-reproducible-dev-environments-on-instavm

Image variant: nix-dev provides real NixOS guest with full Nix flakes.
Usage:
from instavm import InstaVM
vm = client.vms.create(image_variant="nix-dev")
client.execute("nix --version", language="bash")
client.execute("nix --extra-experimental-features 'nix-command flakes' profile add nixpkgs#cowsay", language="bash")
client.execute("export PATH=$HOME/.nix-profile/bin:$PATH && cowsay 'reproducible!'", language="bash")
Snapshot preserves Nix profile: client.vms.snapshot(vm["vm_id"], name="cowsay-ready")
Restore: client.vms.create(snapshot_id=snapshot_id)
Flake reproducible: pin via flake.lock exact hashes, rollback-able, auditable.

## 7. GeneralCompute minimax-m2.7

Official: https://docs.generalcompute.com/quickstart, https://docs.generalcompute.com/models

Install: pip install generalcompute
API: OpenAI-compatible Python SDK
Model: minimax-m2.7, context window 192k, streaming 2000-4000 tokens/s, sota for agentic work
Max output tokens configurable up to 128000
Usage streaming:
from generalcompute import GeneralCompute
client = GeneralCompute()
stream = client.chat.completions.create(
    model="minimax-m2.7",
    messages=[
        {"role": "system", "content": "You are a browser investigator..."},
        {"role": "user", "content": "task json..."}
    ],
    stream=True,
    max_tokens=128000,
    temperature=0.2
)
for chunk in stream:
    content = chunk.choices[0].delta.content
    if content:
        print(content, end="", flush=True)
Endpoint: POST /v1/chat/completions supports streaming, tool calling, JSON mode
Non-streaming: client.chat.completions.create(model="minimax-m2.7", messages=[...], max_tokens=128000)

## 8. Lightpanda Headless Browser

Official: https://lightpanda.io/docs/quickstart/installation-and-setup

Install: curl -fsSL https://pkg.lightpanda.io/install.sh | bash
NPM: npm install --save @lightpanda/browser
NPM alternative: pnpm add @lightpanda/browser
Start server:
import { lightpanda } from '@lightpanda/browser';
const lpdopts = { host: '127.0.0.1', port: 9222 };
const proc = await lightpanda.serve(lpdopts);
Connect via CDP:
Puppeteer:
import puppeteer from 'puppeteer-core';
const browser = await puppeteer.connect({ browserWSEndpoint: 'ws://127.0.0.1:9222' });
const context = await browser.createBrowserContext();
const page = await context.newPage();
await page.goto("https://en.wikipedia.org/wiki/Web_browser");
const reflist = await page.evaluate(() => Array.from(document.querySelectorAll('.references a.external')).map(row => row.getAttribute('href')));
Playwright:
import { chromium } from 'playwright-core';
const browser = await chromium.connectOverCDP({ endpointURL: 'ws://127.0.0.1:9222' });
const context = await browser.newContext({});
const page = await context.newPage();
Performance: 9x faster, 16x less memory than Chrome headless, Zig-based, no graphical rendering, JavaScript execution, query selectors, CDP support, puppeteer/playwright compatible.
Stop: proc.stdout.destroy(); proc.stderr.destroy(); proc.kill();
Integration inside InstaVM: install lightpanda in nix-dev VM, serve on 127.0.0.1:9222, connect via playwright-core chromium.connect_over_cdp.
Lightpanda Agent: new feature to drive browser with one LLM call via PandaScript.

## 9. Server-Sent Events

Official: https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events

Backend: StreamingResponse with media_type text/event-stream, headers Cache-Control no-cache, Connection keep-alive, X-Accel-Buffering no
Format: event: candidate_completed\ndata: {"candidate_id": "...", "status": "verified"}\n\n
Frontend: new EventSource("/api/searches/{id}/events"), addEventListener, onmessage, onerror, close on completed/failed.

## 10. FastAPI + SQLite Persistence

Official: https://fastapi.tiangolo.com/, https://sqlite.org/docs.html

FastAPI app with CORS allow_origins *, BackgroundTasks for async jobs, StreamingResponse for SSE.
SQLite tables: searches, candidates, investigations, evidence, actions, screenshots with indexes on search_id and candidate_id.
Concurrency: asyncio.Semaphore for investigations, threading.Lock for DB writes.
