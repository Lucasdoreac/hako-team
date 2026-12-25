#!/usr/bin/env python3
"""Catálogo único de versões do HAKO Team. Só biblioteca padrão.

  gerar            reescreve os blocos marcados em docs/index.html, README.md e docs/SHA256SUMS
  validar          confere regras, hashes locais e se os blocos gerados estão em dia (sai 1 se não)
  online [--base]  baixa cada arquivo publicado pela URL pública e compara o hash
                   200+hash igual = ok; 404/403/erro/hash diferente nunca viram aprovação
"""
import hashlib, json, re, sys, urllib.request, urllib.error
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CAT = json.loads((RAIZ / "catalogo.json").read_text(encoding="utf-8"))
TIPOS = {"alpha": "Alpha", "beta": "Beta", "release": "Release"}
PROIBIDO = re.compile(r"minecraft-addons-java-fabric|/tmp/|file://|preview|localhost", re.I)

def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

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
        if e["estado"] not in ("publicado", "candidata", "nao-verificada"):
            r.append(f"{i}: estado inválido")
        for k, v in e.items():
            if isinstance(v, str) and PROIBIDO.search(v):
                r.append(f"{i}: campo {k} aponta para preview, arquivo temporário ou repositório privado")
        if e["estado"] == "publicado":
            f = RAIZ / "docs" / e.get("arquivo", "")
            if e.get("tipo") not in TIPOS:
                r.append(f"{i}: tipo ausente ou inválido")
            if not f.is_file():
                r.append(f"{i}: arquivo docs/{e.get('arquivo')} não existe")
            elif sha(f) != e.get("sha256"):
                r.append(f"{i}: hash do arquivo difere do catálogo")
            if e.get("tipo") == "release" and not (e.get("evidencia_publicacao") and e.get("confirmado_em")):
                r.append(f"{i}: Release exige evidencia_publicacao e confirmado_em")
        else:
            if e.get("arquivo") or e.get("tipo"):
                r.append(f"{i}: {e['estado']} não pode ter arquivo nem tipo publicado")
    return r

def rotulo(e):
    return f"{e['nome']} {e['versao']} · {TIPOS[e['tipo']]}"

def botao(prod):
    e = [x for x in publicadas() if x["produto"] == prod][-1]
    return (f'<a class="botao" download href="{e["arquivo"]}">Baixar {e["nome"]} '
            f'<small>{e["versao"]} · {TIPOS[e["tipo"]]} · JAR ↓</small></a>')

def tabela():
    linhas = []
    for e in CAT["entradas"]:
        if e["estado"] == "publicado":
            st = f'{TIPOS[e["tipo"]]}, publicada · <a href="{e["arquivo"]}">JAR</a> · <code>{e["sha256"][:12]}…</code>'
        elif e["estado"] == "candidata":
            st = f'Candidata a {TIPOS[e["tipo_alvo"]]}, ainda sem download'
        else:
            st = "Sem verificação autenticada, sem download"
        linhas.append(f'<tr><td>{e["nome"]} {e["versao"]}</td><td>{e["plataforma"]}</td><td>{st}</td></tr>')
    return ('<table><thead><tr><th>Versão</th><th>Plataforma</th><th>Estado</th></tr></thead><tbody>\n'
            + "\n".join(linhas) + "\n</tbody></table>")

def readme_bloco():
    out = []
    for e in publicadas():
        out.append(f'- **{e["nome"]}** {e["versao"]} ({TIPOS[e["tipo"]]}, {e["plataforma"]}): '
                   f'[`{e["arquivo"]}`]({url(e)}), SHA-256 `{e["sha256"]}`')
    for e in CAT["entradas"]:
        if e["estado"] != "publicado":
            out.append(f'- {e["nome"]} {e["versao"]} ({e["plataforma"]}): '
                       f'{"candidata, sem download" if e["estado"]=="candidata" else "sem verificação autenticada, sem download"}.')
    return "\n".join(out)

def sums():
    return "".join(f'{e["sha256"]}  {e["arquivo"]}\n' for e in sorted(publicadas(), key=lambda x: x["arquivo"]))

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
    rd = (RAIZ / "README.md").read_text(encoding="utf-8")
    rd = troca(rd, "downloads", readme_bloco())
    return {"docs/index.html": idx, "README.md": rd, "docs/SHA256SUMS": sums()}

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

def online(base):
    ruim = 0
    for e in publicadas():
        u = base + e["arquivo"]
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "hako-team-catalogo"}), timeout=60) as r:
                corpo, cod = r.read(), r.status
            ok = cod == 200 and hashlib.sha256(corpo).hexdigest() == e["sha256"]
            print(("OK   " if ok else "FALHA") + f" {cod} {u}" + ("" if ok else " (hash diferente)"))
        except urllib.error.HTTPError as x:
            ok = False; print(f"FALHA {x.code} {u}")
        except Exception as x:
            ok = False; print(f"FALHA erro {u}: {x}")
        ruim += not ok
    for pag in ("", "guardiao/"):
        u = base + pag
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "hako-team-catalogo"}), timeout=60) as r:
                print(f"OK   {r.status} {u}")
        except Exception as x:
            ruim += 1; print(f"FALHA {u}: {x}")
    sys.exit(1 if ruim else 0)

if __name__ == "__main__":
    c = sys.argv[1] if len(sys.argv) > 1 else ""
    if c == "gerar": gerar()
    elif c == "validar": validar()
    elif c == "online": online(sys.argv[2] if len(sys.argv) > 2 else CAT["site"])
    else: sys.exit(__doc__)
