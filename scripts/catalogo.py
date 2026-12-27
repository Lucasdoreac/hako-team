#!/usr/bin/env python3
"""Catálogo único de versões do HAKO Team. Só biblioteca padrão.

  gerar            reescreve os blocos marcados em docs/index.html, README.md e docs/SHA256SUMS
  validar          confere regras, hashes locais e se os blocos gerados estão em dia (sai 1 se não)
  online [--base]  baixa cada arquivo publicado pela URL pública e compara o hash
                   200+hash igual = ok; 404/403/erro/hash diferente nunca viram aprovação
"""
import hashlib, html, json, re, sys, urllib.request, urllib.error
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CAT = json.loads((RAIZ / "catalogo.json").read_text(encoding="utf-8"))
TIPOS = {"alpha": "Alpha", "beta": "Beta", "release": "Release"}
PROIBIDO = re.compile(r"minecraft-addons-java-fabric|/tmp/|file://|preview|localhost", re.I)

def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

NOME_LOCAL = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*\.(jar|mcaddon)$")
HOSTS_EXTERNOS = {"www.curseforge.com", "lucasdoreac.itch.io"}
URL_EXTERNA = re.compile(r"^https://(?P<h>[^/]+)/[A-Za-z0-9/_.-]+$")
esc = lambda v: html.escape(str(v), quote=True)

def externas():
    return [e for e in CAT["entradas"] if e["estado"] == "externo"]

def publicadas():
    return [e for e in CAT["entradas"] if e["estado"] == "publicado"]

def url(e):
    return CAT["site"] + e["arquivo"]

def erros():
    r = []
    ids = [e["id"] for e in CAT["entradas"]]
    if len(ids) != len(set(ids)):
        r.append("ids repetidos")
    for e in CAT["entradas"]:
        i = e["id"]
        if e["estado"] not in ("publicado", "externo", "candidata", "nao-verificada"):
            r.append(f"{i}: estado inválido")
        for k, v in e.items():
            if isinstance(v, str) and PROIBIDO.search(v):
                r.append(f"{i}: campo {k} aponta para preview, arquivo temporário ou repositório privado")
        if e["estado"] == "publicado":
            nome = e.get("arquivo", "")
            f = RAIZ / "docs" / nome
            if not NOME_LOCAL.match(nome) or not (RAIZ / "docs").resolve() in f.resolve().parents:
                r.append(f"{i}: nome de arquivo inválido ou fora de docs/")
            elif not f.is_file():
                r.append(f"{i}: arquivo docs/{nome} não existe")
            elif sha(f) != e.get("sha256"):
                r.append(f"{i}: hash do arquivo difere do catálogo")
            if e.get("tipo") not in TIPOS:
                r.append(f"{i}: tipo ausente ou inválido")
            if e.get("tipo") == "release" and not (e.get("evidencia_publicacao") and e.get("confirmado_em")):
                r.append(f"{i}: Release exige evidencia_publicacao e confirmado_em")
        elif e["estado"] == "externo":
            m = URL_EXTERNA.match(e.get("url_externa", ""))
            if not m or m.group("h") not in HOSTS_EXTERNOS:
                r.append(f"{i}: url_externa inválida ou de host não permitido")
            if e.get("tipo") not in TIPOS:
                r.append(f"{i}: tipo ausente ou inválido")
            if not (e.get("evidencia_publicacao") and e.get("confirmado_em")):
                r.append(f"{i}: externo exige evidencia_publicacao e confirmado_em")
            if e.get("arquivo") or e.get("sha256"):
                r.append(f"{i}: externo não tem arquivo local nem hash")
        else:
            if e.get("arquivo") or e.get("tipo") or e.get("url_externa"):
                r.append(f"{i}: {e['estado']} não pode ter arquivo, tipo nem link publicado")
    return r

def rotulo(e):
    return f"{e['nome']} {e['versao']} · {TIPOS[e['tipo']]}"

def canal(e):
    return "itch.io" if e["url_externa"].startswith("https://lucasdoreac.itch.io/") else "CurseForge"

def atual(prod):
    return max((e for e in publicadas() + externas() if e["produto"] == prod),
               key=lambda e: tuple(map(int, e["versao"].split("."))), default=None)

def botao(prod):
    e = atual(prod)
    if e and e["estado"] == "externo":
        return link_externo(e)
    if not e:
        return "<small>Sem download publicado.</small>"
    return (f'<a class="botao" download href="{esc(e["arquivo"])}">Baixar {esc(e["nome"])} '
            f'<small>{esc(e["versao"])} · {TIPOS[e["tipo"]]} · JAR ↓</small></a>')

def verif(e):
    v = e.get("ultima_verificacao")
    return f' Última checagem pública {esc(v["data"])}: {esc(v["resultado"])} ({esc(v["detalhe"])}).' if v else ""

def link_externo(e):
    return (f'<a class="botao" href="{esc(e["url_externa"])}" rel="noopener">Baixar {esc(e["nome"])} '
            f'<small>{esc(e["versao"])} · {canal(e)} ↗</small></a>')

def externos_html():
    return "\n".join(link_externo(e) for e in externas()
                     if e == atual(e["produto"]) and e["produto"] not in {"marreta", "guardiao"})

def tabela():
    linhas = []
    for e in CAT["entradas"]:
        if e["estado"] == "publicado":
            st = f'{TIPOS[e["tipo"]]}, publicada · <a href="{esc(e["arquivo"])}">JAR</a> · <code>{esc(e["sha256"][:12])}…</code>'
        elif e["estado"] == "externo":
            st = (f'{TIPOS[e["tipo"]]}, publicada em {canal(e)} (confirmada em {esc(e["confirmado_em"])}) · '
                  f'<a href="{esc(e["url_externa"])}" rel="noopener">arquivo</a>.{verif(e)}')
        elif e["estado"] == "candidata":
            st = 'Candidata anterior, sem download' if e.get('anterior') else f'Candidata a {TIPOS[e["tipo_alvo"]]}, ainda sem download'
        else:
            st = "Sem verificação autenticada, sem download"
        linhas.append(f'<tr><td>{esc(e["nome"])} {esc(e["versao"])}</td><td>{esc(e["plataforma"])}</td><td>{st}</td></tr>')
    return ('<table><thead><tr><th>Versão</th><th>Plataforma</th><th>Estado</th></tr></thead><tbody>\n'
            + "\n".join(linhas) + "\n</tbody></table>")

def readme_bloco():
    out = []
    for e in publicadas():
        out.append(f'- **{e["nome"]}** {e["versao"]} ({TIPOS[e["tipo"]]}, {e["plataforma"]}): '
                   f'[`{e["arquivo"]}`]({url(e)}), SHA-256 `{e["sha256"]}`')
    for e in externas():
        v = e.get("ultima_verificacao")
        out.append(f'- **{e["nome"]}** {e["versao"]} ({TIPOS[e["tipo"]]}, {e["plataforma"]}): '
                   f'[arquivo em {canal(e)}]({e["url_externa"]}), publicada e confirmada em {e["confirmado_em"]}. '
                   f'Sem cópia nem hash locais.' + (f' Última checagem pública {v["data"]}: {v["resultado"]} ({v["detalhe"]}).' if v else ""))
    for e in CAT["entradas"]:
        if e["estado"] in ("candidata", "nao-verificada"):
            if e["estado"] == "candidata" and e.get("anterior"):
                out.append(f'- {e["nome"]} {e["versao"]} ({e["plataforma"]}) · candidata anterior, sem download.')
                continue
            out.append(f'- {e["nome"]} {e["versao"]} ({e["plataforma"]}): '
                       f'{"candidata, sem download" if e["estado"]=="candidata" else "sem verificação autenticada, sem download"}.')
    return "\n".join(out)

def sums():
    return "".join(f'{e["sha256"]}  {e["arquivo"]}\n' for e in sorted(publicadas(), key=lambda x: x["arquivo"]))

def versoes():
    """Só o que tem download: é o que a ferramenta WebMCP (docs/webmcp.js) entrega."""
    out = []
    for e in publicadas() + externas():
        d = {"mod": e["nome"], "versao": e["versao"], "tipo": TIPOS[e["tipo"]], "plataforma": e["plataforma"]}
        if e["estado"] == "publicado":
            d.update(url=url(e), sha256=e["sha256"], atual=e == atual(e["produto"]))
        else:
            d.update(url=e["url_externa"], confirmado_em=e["confirmado_em"], atual=e == atual(e["produto"]))
        out.append(d)
    return json.dumps({"downloads": out}, ensure_ascii=False, indent=1) + "\n"

def troca(txt, nome, novo, ext="html"):
    a, b = (f"<!--catalogo:{nome}-->", f"<!--/catalogo:{nome}-->") if ext == "html" else (f"<!--catalogo:{nome}-->", f"<!--/catalogo:{nome}-->")
    m = re.compile(re.escape(a) + r".*?" + re.escape(b), re.S)
    if not m.search(txt):
        raise SystemExit(f"marcador ausente: {nome}")
    return m.sub(lambda _: f"{a}\n{novo}\n{b}", txt, count=1)

def render():
    idx = (RAIZ / "docs/index.html").read_text(encoding="utf-8")
    idx = troca(idx, "botao-marreta", botao("marreta"))
    idx = troca(idx, "botao-guardiao", botao("guardiao"))
    idx = troca(idx, "versoes", tabela())
    idx = troca(idx, "externos", externos_html())
    rd = (RAIZ / "README.md").read_text(encoding="utf-8")
    rd = troca(rd, "downloads", readme_bloco())
    return {"docs/index.html": idx, "README.md": rd, "docs/SHA256SUMS": sums(), "docs/versoes.json": versoes()}

def gerar():
    e = erros()
    if e:
        sys.exit("catálogo inválido:\n- " + "\n- ".join(e))
    for p, t in render().items():
        (RAIZ / p).write_text(t, encoding="utf-8")
    print("gerado")

def validar():
    e = erros()
    if not e:
        for p, t in render().items():
            if (RAIZ / p).read_text(encoding="utf-8") != t:
                e.append(f"{p} fora de sincronia com catalogo.json (rode gerar)")
    if e:
        sys.exit("FALHOU:\n- " + "\n- ".join(e))
    print(f"ok: {len(CAT['entradas'])} entradas, {len(publicadas())} publicadas")

def buscar(u):
    """(codigo, corpo). Código 0 = erro de rede. Separado para os testes."""
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "hako-team-catalogo"}), timeout=60) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as x:
        return x.code, b""
    except Exception:
        return 0, b""

def online(base):
    """Arquivo local: 200 e hash igual ou falha. Externo: 404/410 = removido (falha);
    403, 429, 5xx ou rede = inconclusivo (aviso, mantém o status anterior)."""
    ruim = 0
    for e in publicadas():
        u = base + e["arquivo"]
        cod, corpo = buscar(u)
        ok = cod == 200 and hashlib.sha256(corpo).hexdigest() == e["sha256"]
        print(("OK   " if ok else "FALHA") + f" {cod} {u}" + ("" if ok or cod != 200 else " (hash diferente)"))
        ruim += not ok
    for e in externas():
        cod, _ = buscar(e["url_externa"])
        if cod == 200:
            print(f"OK   200 {e['url_externa']}")
        elif cod in (404, 410):
            print(f"FALHA {cod} {e['url_externa']} (arquivo removido)"); ruim += 1
        else:
            print(f"::warning::AVISO {cod} {e['url_externa']} inconclusivo: mantém o status anterior ({e['confirmado_em']})")
    for pag in ("", "guardiao/"):
        u = base + pag
        cod, _ = buscar(u)
        print(("OK   " if cod == 200 else "FALHA") + f" {cod} {u}")
        ruim += cod != 200
    return 1 if ruim else 0

if __name__ == "__main__":
    c = sys.argv[1] if len(sys.argv) > 1 else ""
    if c == "gerar": gerar()
    elif c == "validar": validar()
    elif c == "online": sys.exit(online(sys.argv[2] if len(sys.argv) > 2 else CAT["site"]))
    else: sys.exit(__doc__)
