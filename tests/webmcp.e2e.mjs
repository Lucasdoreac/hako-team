// E2E no Chrome instalado, headless, perfil temporário e CDP por pipe (sem porta aberta).
// Uso: node tests/webmcp.e2e.mjs [URL_BASE]   (sem URL, serve docs/ em 127.0.0.1)
import { spawn } from "node:child_process";
import { createServer } from "node:http";
import { mkdtempSync, rmSync, readFileSync, statSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, extname, normalize } from "node:path";
import assert from "node:assert/strict";

const CHROME = process.env.CHROME ?? "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const TIPOS = { ".html": "text/html; charset=utf-8", ".js": "text/javascript", ".css": "text/css", ".json": "application/json", ".svg": "image/svg+xml" };
let base = process.argv[2], servidor;
if (!base) {
  servidor = createServer((q, r) => {
    let c = join(process.cwd(), "docs", normalize(decodeURIComponent(new URL(q.url, "http://x").pathname)));
    try { if (statSync(c).isDirectory()) c = join(c, "index.html"); r.writeHead(200, { "content-type": TIPOS[extname(c)] ?? "application/octet-stream" }).end(readFileSync(c)); }
    catch { r.writeHead(404).end(); }
  });
  await new Promise((ok) => servidor.listen(0, "127.0.0.1", ok));
  base = `http://127.0.0.1:${servidor.address().port}/`;
}

async function navegador(flags, usar) {
  const perfil = mkdtempSync(join(tmpdir(), "webmcp-e2e-"));
  const p = spawn(CHROME, ["--headless=new", "--remote-debugging-pipe", `--user-data-dir=${perfil}`, "--no-first-run", ...flags], { stdio: ["ignore", "ignore", "ignore", "pipe", "pipe"] });
  const espera = new Map(); let id = 0, resto = "";
  p.stdio[4].on("data", (d) => {
    const partes = (resto + d).split("\0"); resto = partes.pop();
    for (const t of partes) { const m = JSON.parse(t); espera.get(m.id)?.(m); espera.delete(m.id); }
  });
  const cdp = (method, params = {}, sessionId) => new Promise((ok, erro) => {
    const n = ++id, prazo = setTimeout(() => erro(new Error(`sem resposta: ${method}`)), 20000);
    espera.set(n, (m) => { clearTimeout(prazo); m.error ? erro(new Error(m.error.message)) : ok(m.result); });
    p.stdio[3].write(JSON.stringify({ id: n, method, params, sessionId }) + "\0");
  });
  try {
    const abrir = async (url) => {
      const { targetId } = await cdp("Target.createTarget", { url });
      const { sessionId } = await cdp("Target.attachToTarget", { targetId, flatten: true });
      await new Promise((ok) => setTimeout(ok, 2500));
      return async (expression) => {
        const r = await cdp("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true }, sessionId);
        if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description);
        return r.result.value;
      };
    };
    await usar(abrir);
  } finally {
    p.kill();
    await new Promise((ok) => (p.exitCode === null ? p.once("exit", ok) : ok()));
    rmSync(perfil, { recursive: true, force: true, maxRetries: 5 });
  }
}

const usar = `(async () => {
  const c = document.modelContext, t = await c.getTools();
  const chamar = async (nome, entrada) => {
    const f = t.find((x) => x.name === nome);
    return JSON.parse(await c.executeTool(f, entrada).catch(() => c.executeTool(f, JSON.stringify(entrada))));
  };
  const d = await chamar("list_downloads", { mod: "Marreta" });
  const principal = d.downloads.find((x) => x.atual);
  if (principal.url !== "https://lucasdoreac.itch.io/marreta-java" || principal.versao !== "0.1.3") throw Error("Marreta Java");
  const atual = d.downloads.find((x) => x.sha256 && x.versao === "0.1.2");
  const bytes = await (await fetch(new URL(atual.url.split("/").pop(), new URL("./", location.href.replace(/guardiao\\/$/, ""))))).arrayBuffer();
  const hash = [...new Uint8Array(await crypto.subtle.digest("SHA-256", bytes))].map((b) => b.toString(16).padStart(2, "0")).join("");
  return { nomes: t.map((x) => x.name).sort(), versao: principal.versao, hashConfere: hash === atual.sha256 };
})()`;

try {
  await navegador(["--enable-features=WebMCPTesting,WebMCP", "--enable-blink-features=WebMCP,WebMCPTesting"], async (abrir) => {
    for (const [pagina, nomes] of [["", ["get_install_steps", "list_downloads"]], ["guardiao/", ["list_downloads"]]]) {
      const r = await (await abrir(base + pagina))(usar);
      assert.deepEqual(r.nomes, nomes);
      assert.ok(r.hashConfere, "SHA-256 do arquivo servido difere do catálogo");
      console.log(`ok com WebMCP: /${pagina}`, JSON.stringify(r));
    }
  });
  await navegador([], async (abrir) => {
    const js = await abrir(base);
    const r = await js(`({ suporte: 'modelContext' in document, botoes: document.querySelectorAll('a.botao[download]').length, versoes: performance.getEntriesByName(new URL('versoes.json', location).href).length })`);
    assert.deepEqual(r, { suporte: false, botoes: 1, versoes: 0 });
    console.log("ok sem WebMCP:", JSON.stringify(r));
  });
} finally {
  servidor?.close();
}
