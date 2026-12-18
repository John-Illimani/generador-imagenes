import base64
import os
import re
from pathlib import Path
import requests
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, Response
from pydantic import BaseModel

ENV_PATH = Path(__file__).resolve().parent / ".env"

STYLE_SUFFIXES = {
    "auto": "highly detailed, balanced composition, cohesive lighting, sharp focus, 8k aesthetic",
    "anime": "masterpiece anime key visual, vibrant cel shading, expressive lighting, clean lineart, rich background",
    "photo": "RAW editorial photograph, 85mm lens, f/1.8, natural textures, volumetric lighting",
    "cyberpunk": "neon cyberpunk scene, wet reflections, cyan and magenta rim lights, atmospheric depth, crisp detail",
    "fantasy": "epic digital concept art, dramatic god rays, intricate environment, vivid color grading",
}

CLEAN_PREFIX_RE = re.compile(
    r"^\s*(por favor\s+)?(genera(me)?|crea(me)?|dibuja(me)?|haz(me)?|quiero|necesito)\s+"
    r"(una?\s+)?(imagen|foto|ilustraci[oó]n|dibujo)?\s*(de|del|en)?\s*",
    re.IGNORECASE,
)


def load_dotenv_file(path: Path = ENV_PATH) -> None:
    if not path.exists():
        return
    text = path.read_text(encoding="utf-8-sig")
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        if key.startswith("$env:"):
            key = key[5:].strip()
        val = val.strip().strip('"').strip("'")
        if key in {"CF_ACCOUNT_ID", "CF_API_TOKEN", "CF_IMAGE_MODEL"}:
            os.environ[key] = val


def get_cf_config() -> tuple[str, str, str]:
    load_dotenv_file(ENV_PATH)
    account_id = os.getenv("CF_ACCOUNT_ID", "").strip()
    api_token = os.getenv("CF_API_TOKEN", "").strip()
    model = os.getenv("CF_IMAGE_MODEL", "@cf/black-forest-labs/flux-1-schnell").strip()
    return account_id, api_token, model


def enhance_prompt(raw_prompt: str, style: str = "auto") -> str:
    cleaned = CLEAN_PREFIX_RE.sub("", raw_prompt).strip() or raw_prompt.strip()
    suffix = STYLE_SUFFIXES.get(style, STYLE_SUFFIXES["auto"])
    return f"{cleaned}, {suffix}"


app = FastAPI(title="Illimani AI Studio - John Limber Illimani Choqueta")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class GenerateRequest(BaseModel):
    prompt: str
    steps: int = 4
    style: str = "auto"
    improve: bool = True


HTML_PAGE = """<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Illimani AI Studio · Vibe Coding</title>
  <style>
    :root {
      --bg: #070913;
      --surface: rgba(17, 24, 39, 0.78);
      --surface-2: rgba(9, 13, 24, 0.92);
      --border: rgba(148, 163, 184, 0.2);
      --text: #f8fafc;
      --muted: #94a3b8;
      --cyan: #22d3ee;
      --pink: #f43f5e;
      --violet: #a855f7;
      --ok: #34d399;
      --err: #fb7185;
    }

    * { box-sizing: border-box; }

    body {
      margin: 0;
      min-height: 100vh;
      font-family: "Segoe UI", system-ui, -apple-system, sans-serif;
      color: var(--text);
      background:
        radial-gradient(circle at 10% 10%, rgba(34, 211, 238, 0.22), transparent 38%),
        radial-gradient(circle at 88% 14%, rgba(244, 63, 94, 0.22), transparent 40%),
        radial-gradient(circle at 55% 90%, rgba(168, 85, 247, 0.22), transparent 45%),
        var(--bg);
      padding: 20px 16px 40px;
    }

    .shell {
      width: 100%;
      max-width: 1180px;
      margin: 0 auto;
      display: flex;
      flex-direction: column;
      gap: 18px;
    }

    .topbar {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      padding: 16px 22px;
      border-radius: 18px;
      background: var(--surface);
      backdrop-filter: blur(14px);
      border: 1px solid var(--border);
      box-shadow: 0 12px 36px rgba(0, 0, 0, 0.35);
    }

    .brand-title {
      margin: 0;
      font-size: clamp(1.3rem, 2.6vw, 1.85rem);
      font-weight: 800;
      letter-spacing: -0.02em;
      background: linear-gradient(90deg, var(--cyan), var(--violet), var(--pink));
      -webkit-background-clip: text;
      background-clip: text;
      color: transparent;
    }

    .brand-sub {
      margin: 3px 0 0;
      font-size: 0.88rem;
      color: var(--muted);
    }

    .vibe-badge {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      padding: 8px 14px;
      border-radius: 999px;
      font-size: 0.82rem;
      font-weight: 700;
      color: #fff;
      background: linear-gradient(120deg, rgba(34, 211, 238, 0.22), rgba(168, 85, 247, 0.28), rgba(244, 63, 94, 0.24));
      border: 1px solid rgba(255, 255, 255, 0.22);
      box-shadow: 0 0 24px rgba(168, 85, 247, 0.25);
    }

    .pulse-dot {
      width: 8px;
      height: 8px;
      border-radius: 50%;
      background: var(--cyan);
      box-shadow: 0 0 10px var(--cyan);
      animation: pulse 1.6s ease-in-out infinite;
    }

    @keyframes pulse {
      0%, 100% { transform: scale(1); opacity: 1; }
      50% { transform: scale(1.35); opacity: 0.65; }
    }

    .grid {
      display: grid;
      grid-template-columns: minmax(320px, 430px) minmax(0, 1fr);
      gap: 18px;
      align-items: stretch;
    }

    .panel {
      background: var(--surface);
      backdrop-filter: blur(14px);
      border: 1px solid var(--border);
      border-radius: 18px;
      padding: 20px;
      box-shadow: 0 14px 40px rgba(0, 0, 0, 0.35);
      display: flex;
      flex-direction: column;
      gap: 14px;
      min-width: 0;
    }

    .panel-title {
      margin: 0;
      font-size: 1rem;
      font-weight: 700;
      color: #e2e8f0;
    }

    label {
      display: block;
      font-size: 0.85rem;
      color: var(--muted);
      margin-bottom: 6px;
    }

    textarea, select {
      width: 100%;
      border-radius: 12px;
      border: 1px solid var(--border);
      background: var(--surface-2);
      color: var(--text);
      font-family: inherit;
      font-size: 0.96rem;
      outline: none;
      transition: border-color 0.2s, box-shadow 0.2s;
    }

    textarea {
      min-height: 120px;
      padding: 12px 14px;
      resize: vertical;
    }

    select { padding: 10px 12px; }

    textarea:focus, select:focus {
      border-color: var(--cyan);
      box-shadow: 0 0 0 3px rgba(34, 211, 238, 0.16);
    }

    .controls-row {
      display: grid;
      grid-template-columns: 1fr auto;
      gap: 10px;
      align-items: center;
    }

    .toggle-chip {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      padding: 10px 12px;
      border-radius: 12px;
      background: var(--surface-2);
      border: 1px solid var(--border);
      font-size: 0.86rem;
      cursor: pointer;
      user-select: none;
      white-space: nowrap;
    }

    .toggle-chip input { accent-color: var(--pink); }

    .btn-generate {
      width: 100%;
      padding: 13px 18px;
      border: none;
      border-radius: 13px;
      font-size: 1rem;
      font-weight: 700;
      color: #fff;
      cursor: pointer;
      background: linear-gradient(90deg, #06b6d4, #8b5cf6, #ec4899);
      background-size: 200% 100%;
      transition: transform 0.12s ease, background-position 0.35s ease, opacity 0.2s;
    }

    .btn-generate:hover:not(:disabled) {
      background-position: 100% 0;
      transform: translateY(-1px);
    }

    .btn-generate:disabled { opacity: 0.6; cursor: not-allowed; }

    .status {
      display: flex;
      align-items: center;
      gap: 8px;
      font-size: 0.9rem;
      color: var(--muted);
      min-height: 22px;
    }

    .status.ok { color: var(--ok); }
    .status.err { color: var(--err); }

    .spinner {
      width: 15px;
      height: 15px;
      border: 2px solid rgba(255, 255, 255, 0.22);
      border-top-color: var(--cyan);
      border-radius: 50%;
      animation: spin 0.75s linear infinite;
      display: none;
      flex-shrink: 0;
    }

    .loading .spinner { display: inline-block; }
    @keyframes spin { to { transform: rotate(360deg); } }

    .stage-header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
    }

    .stage-box {
      position: relative;
      width: 100%;
      aspect-ratio: 4 / 3;
      max-height: 62vh;
      border-radius: 14px;
      background: var(--surface-2);
      border: 1px solid var(--border);
      display: flex;
      align-items: center;
      justify-content: center;
      overflow: hidden;
      padding: 10px;
    }

    .placeholder {
      color: var(--muted);
      text-align: center;
      font-size: 0.95rem;
      max-width: 300px;
    }

    #result-img {
      width: 100%;
      height: 100%;
      object-fit: contain;
      border-radius: 10px;
      display: none;
    }

    .btn-download {
      display: none;
      padding: 8px 14px;
      border-radius: 10px;
      font-size: 0.86rem;
      font-weight: 600;
      color: #fff;
      text-decoration: none;
      background: rgba(34, 211, 238, 0.16);
      border: 1px solid rgba(34, 211, 238, 0.45);
      white-space: nowrap;
    }

    .btn-download:hover { background: rgba(34, 211, 238, 0.28); }

    @media (max-width: 900px) {
      .grid { grid-template-columns: 1fr; }
      .stage-box { aspect-ratio: 1 / 1; max-height: 55vh; }
    }

    @media (max-width: 540px) {
      .controls-row { grid-template-columns: 1fr; }
    }
  </style>
</head>
<body>
  <div class="shell">
    <header class="topbar">
      <div>
        <h1 class="brand-title">Generador de Imágenes Illimani</h1>
        <p class="brand-sub">Creado por John Limber Illimani Choqueta · Cloudflare Workers AI</p>
      </div>
      <div class="vibe-badge">
        <span class="pulse-dot"></span>
        <span>Hecho con Vibe Coding</span>
      </div>
    </header>

    <main class="grid">
      <section class="panel">
        <h2 class="panel-title">Prompt y mejora</h2>

        <div>
          <label for="prompt">Describe tu escena</label>
          <textarea
            id="prompt"
            placeholder="Ej. un niño jugando balón en un campo iluminado"
            required
          ></textarea>
        </div>

        <div class="controls-row">
          <div>
            <label for="style">Estilo visual</label>
            <select id="style">
              <option value="auto" selected>Automático (equilibrado)</option>
              <option value="anime">Anime vibrante</option>
              <option value="photo">Foto realista</option>
              <option value="cyberpunk">Cyberpunk neón</option>
              <option value="fantasy">Fantasía épica</option>
            </select>
          </div>
          <label class="toggle-chip" style="margin-top: 20px;">
            <input id="improve" type="checkbox" checked />
            Mejorar prompt
          </label>
        </div>

        <button id="generate-btn" class="btn-generate" type="button">Generar imagen</button>

        <div id="status" class="status">
          <span class="spinner"></span>
          <span id="status-text">Listo para crear.</span>
        </div>
      </section>

      <section class="panel">
        <div class="stage-header">
          <h2 class="panel-title">Salida nivelada</h2>
          <a id="download-link" class="btn-download" href="#" download="illimani_ia.jpg">Descargar</a>
        </div>

        <div class="stage-box">
          <div id="placeholder" class="placeholder">
            La imagen generada aparecerá aquí encuadrada sin desbordarse.
          </div>
          <img id="result-img" alt="Imagen generada por Illimani AI" />
        </div>
      </section>
    </main>
  </div>

  <script>
    const promptInput = document.getElementById("prompt");
    const styleSelect = document.getElementById("style");
    const improveCheck = document.getElementById("improve");
    const btn = document.getElementById("generate-btn");
    const statusEl = document.getElementById("status");
    const statusText = document.getElementById("status-text");
    const placeholder = document.getElementById("placeholder");
    const resultImg = document.getElementById("result-img");
    const downloadLink = document.getElementById("download-link");

    let currentUrl = null;

    function setStatus(msg, mode = "normal") {
      statusEl.className = "status" + (mode === "loading" ? " loading" : mode === "ok" ? " ok" : mode === "err" ? " err" : "");
      statusText.textContent = msg;
    }

    async function generate() {
      const prompt = promptInput.value.trim();
      if (!prompt) {
        promptInput.focus();
        return;
      }

      btn.disabled = true;
      setStatus("Generando imagen...", "loading");

      try {
        const res = await fetch("/api/generate", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            prompt,
            steps: 4,
            style: styleSelect.value,
            improve: improveCheck.checked
          })
        });

        if (!res.ok) {
          throw new Error((await res.text()) || `HTTP ${res.status}`);
        }

        const blob = await res.blob();
        if (currentUrl) URL.revokeObjectURL(currentUrl);
        currentUrl = URL.createObjectURL(blob);

        resultImg.src = currentUrl;
        resultImg.style.display = "block";
        placeholder.style.display = "none";

        downloadLink.href = currentUrl;
        downloadLink.style.display = "inline-block";

        setStatus("Imagen generada correctamente.", "ok");
      } catch (err) {
        setStatus("Error: " + err.message, "err");
      } finally {
        btn.disabled = false;
      }
    }

    btn.addEventListener("click", generate);
    promptInput.addEventListener("keydown", (e) => {
      if (e.key === "Enter" && !e.shiftKey) {
        e.preventDefault();
        generate();
      }
    });
  </script>
</body>
</html>
"""


@app.get("/", response_class=HTMLResponse)
def home():
    return HTML_PAGE


@app.post("/api/generate")
def generate_image(req: GenerateRequest):
    account_id, api_token, model = get_cf_config()
    if not account_id or not api_token:
        raise HTTPException(
            status_code=500,
            detail="Faltan CF_ACCOUNT_ID o CF_API_TOKEN en el archivo .env o variables de entorno.",
        )

    raw_prompt = req.prompt.strip()
    if not raw_prompt:
        raise HTTPException(status_code=400, detail="El prompt no puede estar vacío.")

    final_prompt = enhance_prompt(raw_prompt, req.style) if req.improve else raw_prompt

    url = f"https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/run/{model}"
    headers = {"Authorization": f"Bearer {api_token}"}
    payload = {
        "prompt": final_prompt,
        "steps": max(1, min(req.steps, 8)),
    }

    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=90)
        if not resp.ok:
            raise HTTPException(status_code=resp.status_code, detail=resp.text)

        data = resp.json()
        img_b64 = data.get("result", {}).get("image")
        if not img_b64:
            raise HTTPException(status_code=502, detail="Cloudflare no devolvió ninguna imagen.")

        img_bytes = base64.b64decode(img_b64)
        return Response(content=img_bytes, media_type="image/jpeg")
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc