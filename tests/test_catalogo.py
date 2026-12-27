import copy, importlib.util, json, sys, unittest
from pathlib import Path
RAIZ = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("catalogo", RAIZ / "scripts/catalogo.py")
c = importlib.util.module_from_spec(spec); spec.loader.exec_module(c)
BASE = copy.deepcopy(c.CAT)

def com(fn):
    c.CAT = copy.deepcopy(BASE); fn(c.CAT); r = c.erros(); c.CAT = copy.deepcopy(BASE); return r

class T(unittest.TestCase):
    def test_catalogo_atual_valido(self): self.assertEqual(c.erros(), [])
    def test_hash_diferente_bloqueia(self):
        self.assertTrue(any("hash" in e for e in com(lambda k: k["entradas"][0].update(sha256="0"*64))))
    def test_arquivo_inexistente_bloqueia(self):
        self.assertTrue(any("não existe" in e for e in com(lambda k: k["entradas"][0].update(arquivo="x.jar"))))
    def test_release_sem_evidencia_bloqueia(self):
        self.assertTrue(any("Release exige" in e for e in com(lambda k: k["entradas"][0].update(tipo="release"))))
    def test_candidata_com_arquivo_bloqueia(self):
        self.assertTrue(any("não pode ter" in e for e in com(lambda k: k["entradas"][2].update(arquivo="a.jar"))))
    def test_url_de_preview_ou_privado_bloqueia(self):
        self.assertTrue(any("privado" in e for e in com(lambda k: k["entradas"][3].update(nota="https://github.com/Lucasdoreac/minecraft-addons-java-fabric/x"))))
    def test_ids_repetidos_bloqueiam(self):
        self.assertTrue(any("repetidos" in e for e in com(lambda k: k["entradas"].append(copy.deepcopy(k["entradas"][0])))))
    def test_geracao_deterministica(self): self.assertEqual(c.render(), c.render())
    def test_paginas_em_dia(self):
        for p, t in c.render().items(): self.assertEqual((RAIZ / p).read_text(encoding="utf-8"), t, p)
    def test_candidata_nao_vira_link(self):
        h = c.render()["docs/index.html"]; self.assertNotIn("hako-marreta-fabric-0.1.1", h)


class Versoes(unittest.TestCase):
    def test_so_o_que_tem_download(self):
        d = json.loads(c.render()["docs/versoes.json"])["downloads"]
        self.assertNotIn("0.1.1", [x["versao"] for x in d])
        self.assertEqual({x["mod"]: x["versao"] for x in d if x.get("atual")}, {"Marreta": "0.1.3", "Marreta Bedrock": "1.3.11", "Guardião": "0.1.0"})

def ext(k): return k["entradas"][3]

class Externo(unittest.TestCase):
    def test_externo_valido_sem_arquivo_nem_hash(self):
        self.assertEqual(c.erros(), []); self.assertNotIn("sha256", BASE["entradas"][3])
    def test_externo_com_hash_ou_arquivo_bloqueia(self):
        self.assertTrue(any("nem hash" in e for e in com(lambda k: ext(k).update(sha256="0"*64))))
        self.assertTrue(any("nem hash" in e for e in com(lambda k: ext(k).update(arquivo="a.mcaddon"))))
    def test_externo_exige_evidencia(self):
        self.assertTrue(any("exige evidencia" in e for e in com(lambda k: ext(k).pop("evidencia_publicacao"))))
    def test_externo_url_invalida_ou_host_estranho(self):
        for u in ("http://www.curseforge.com/x/1", "https://evil.example/x/1", "javascript:alert(1)"):
            self.assertTrue(any("url_externa" in e for e in com(lambda k: ext(k).update(url_externa=u))), u)
    def test_link_externo_na_pagina_e_no_readme(self):
        u = BASE["entradas"][3]["url_externa"]; r = c.render()
        self.assertIn(u, r["docs/index.html"]); self.assertIn(u, r["README.md"])
    def test_externo_nao_entra_no_sha256sums(self):
        self.assertNotIn("1.3.10", c.render()["docs/SHA256SUMS"]); self.assertNotIn("mcaddon", c.render()["docs/SHA256SUMS"])
    def test_ultima_verificacao_inconclusiva_aparece_sem_apagar_confirmacao(self):
        h = c.render()["docs/index.html"]; self.assertIn("inconclusiva", h); self.assertIn("2026-12-24", h)

class Local(unittest.TestCase):
    def test_caminho_fora_de_docs_ou_nome_estranho(self):
        for n in ("../README.md", "a/b.jar", "x.txt", ".oculto.jar", "<b>.jar"):
            self.assertTrue(any("inválido" in e for e in com(lambda k: k["entradas"][0].update(arquivo=n))), n)
    def test_escape_html(self):
        c.CAT = copy.deepcopy(BASE); c.CAT["entradas"][0]["nome"] = '<script>"x"</script>'
        try: h = c.tabela()
        finally: c.CAT = copy.deepcopy(BASE)
        self.assertNotIn("<script>", h); self.assertIn("&lt;script&gt;", h)
    def test_botao_sem_entrada_publicada_nao_derruba(self):
        c.CAT = copy.deepcopy(BASE); c.CAT["entradas"] = [e for e in c.CAT["entradas"] if e["produto"] != "guardiao"]
        try: self.assertIn("Sem download", c.botao("guardiao")); c.render()
        finally: c.CAT = copy.deepcopy(BASE)

class Online(unittest.TestCase):
    def rodar(self, externo, locais=True):
        orig = c.buscar
        def falso(u):
            if "itch.io" in u: return 200, b""
            if "curseforge" in u: return externo, b""
            if u.endswith("/"): return 200, b""
            for e in c.publicadas():
                if u.endswith(e["arquivo"]): return (200, (RAIZ/"docs"/e["arquivo"]).read_bytes()) if locais else (200, b"adulterado")
            return 404, b""
        c.buscar = falso
        try: return c.online(c.CAT["site"])
        finally: c.buscar = orig
    def test_externo_200_ok(self): self.assertEqual(self.rodar(200), 0)
    def test_externo_403_inconclusivo_mantem_status(self): self.assertEqual(self.rodar(403), 0)
    def test_externo_404_removido_falha(self): self.assertEqual(self.rodar(404), 1)
    def test_local_hash_diferente_falha(self): self.assertEqual(self.rodar(200, locais=False), 1)

if __name__ == "__main__": unittest.main()
