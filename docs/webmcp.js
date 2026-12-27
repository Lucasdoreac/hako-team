// Ferramentas WebMCP somente leitura. versoes.json é gerado de catalogo.json (scripts/catalogo.py).
// Sem document.modelContext nada é registrado nem baixado. O formulário de missões fica de fora.
export function criarFerramentas(dados, passos) {
  const ferramentas = [{
    name: "list_downloads",
    title: "Downloads publicados dos mods Hako",
    description: "Lists the published downloads of the Marreta and Guardião Minecraft mods, with platform, version, release stage, link and SHA-256 when the file is hosted here.",
    inputSchema: {
      type: "object",
      properties: { mod: { type: "string", enum: ["Marreta", "Guardião", "Marreta Bedrock"], description: "Only this mod." } },
    },
    annotations: { readOnlyHint: true },
    execute({ mod } = {}) {
      return { downloads: dados.downloads.filter((d) => !mod || d.mod === mod) };
    },
  }];
  if (passos.length) ferramentas.push({
    name: "get_install_steps",
    title: "Como instalar no Java",
    description: "Returns the steps to install the Java (Fabric) mod files, in Portuguese.",
    inputSchema: { type: "object", properties: {} },
    annotations: { readOnlyHint: true },
    execute: () => ({ passos }),
  });
  return ferramentas;
}

async function registrar() {
  if (!document.modelContext?.registerTool) return;
  const r = await fetch(new URL("./versoes.json", import.meta.url));
  if (!r.ok) throw new Error(`versões: ${r.status}`);
  const passos = [...document.querySelectorAll("#instalar li")].map((li) => li.textContent.trim());
  for (const f of criarFerramentas(await r.json(), passos)) await document.modelContext.registerTool(f);
}

registrar().catch((e) => console.warn("WebMCP não registrado:", e.message));
