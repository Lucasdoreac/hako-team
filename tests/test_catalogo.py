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
        self.assertTrue(any("privado" in e for e in com(lambda k: k["entradas"][3].update(fonte="https://github.com/Lucasdoreac/minecraft-addons-java-fabric/x"))))
    def test_ids_repetidos_bloqueiam(self):
        self.assertTrue(any("repetidos" in e for e in com(lambda k: k["entradas"].append(copy.deepcopy(k["entradas"][0])))))
    def test_geracao_deterministica(self): self.assertEqual(c.render(), c.render())
    def test_paginas_em_dia(self):
        for p, t in c.render().items(): self.assertEqual((RAIZ / p).read_text(encoding="utf-8"), t, p)
    def test_candidata_nao_vira_link(self):
        h = c.render()["docs/index.html"]; self.assertNotIn("hako-marreta-fabric-0.1.1", h)

if __name__ == "__main__": unittest.main()
