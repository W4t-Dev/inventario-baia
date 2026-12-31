import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import banco
from app.logica import analisar_calibracoes_por_material


class TestCatalogo(unittest.TestCase):
    def test_exemplos_incluem_shredder(self):
        conexao = banco.conectar(":memory:")
        materiais = {m["nome"]: m["densidade_padrao"]
                     for m in banco.listar_materiais(conexao)}
        self.assertIn("Shredder (sucata triturada)", materiais)
        # faixa típica da literatura para sucata triturada: 0,9 a 1,2
        self.assertGreaterEqual(materiais["Shredder (sucata triturada)"], 0.9)
        self.assertLessEqual(materiais["Shredder (sucata triturada)"], 1.2)
        # tipos diferentes, densidades diferentes
        self.assertLess(materiais["Cavaco"],
                        materiais["Shredder (sucata triturada)"])

    def test_salvar_editar_excluir(self):
        conexao = banco.conectar(":memory:")
        banco.salvar_material(conexao, "Sucata de retorno", 0.75)
        banco.salvar_material(conexao, "Sucata de retorno", 0.78)
        materiais = {m["nome"]: m["densidade_padrao"]
                     for m in banco.listar_materiais(conexao)}
        self.assertEqual(materiais["Sucata de retorno"], 0.78)
        banco.excluir_material(conexao, "Sucata de retorno")
        nomes = [m["nome"] for m in banco.listar_materiais(conexao)]
        self.assertNotIn("Sucata de retorno", nomes)

    def test_salvar_invalido(self):
        conexao = banco.conectar(":memory:")
        with self.assertRaises(ValueError):
            banco.salvar_material(conexao, "  ", 0.8)
        with self.assertRaises(ValueError):
            banco.salvar_material(conexao, "Teste", 0)


class TestCalibracaoPorMaterial(unittest.TestCase):
    def test_cada_material_calibra_a_sua(self):
        conexao = banco.conectar(":memory:")
        cals = banco.listar_calibracoes(conexao)
        shredder, fb1 = analisar_calibracoes_por_material(
            cals, "Shredder (sucata triturada)")
        mista, fb2 = analisar_calibracoes_por_material(
            cals, "Sucata mista / leve")
        self.assertFalse(fb1)
        self.assertFalse(fb2)
        self.assertAlmostEqual(shredder.densidade_calibrada, 0.98, places=2)
        self.assertAlmostEqual(mista.densidade_calibrada, 0.66, places=2)
        self.assertEqual(mista.confianca, "fraca")  # só 2 calibrações

    def test_sem_calibracao_do_tipo_usa_geral(self):
        conexao = banco.conectar(":memory:")
        cals = banco.listar_calibracoes(conexao)
        resumo, fallback = analisar_calibracoes_por_material(cals, "Cavaco")
        self.assertTrue(fallback)
        self.assertEqual(resumo.total, len(cals))

    def test_medicao_guarda_material(self):
        conexao = banco.conectar(":memory:")
        banco.registrar(
            conexao, data="2026-12-29", baia="Baia 1", percentual=60,
            altura_m=4.8, formato="cume", densidade_t_m3=1.0,
            volume_m3=1020.0, peso_central_t=1020.0, peso_min_t=816.0,
            peso_max_t=1224.0, material="Shredder (sucata triturada)",
        )
        # filtra os exemplos simulados: eles usam a data de hoje e a
        # listagem ordena por data, então o último nem sempre é o nosso
        ultima = [m for m in banco.listar(conexao) if not m["simulado"]][-1]
        self.assertEqual(ultima["material"], "Shredder (sucata triturada)")
        # exemplos simulados distribuídos entre tipos
        tipos = {m["material"] for m in banco.listar(conexao) if m["simulado"]}
        self.assertGreater(len(tipos), 1)


if __name__ == "__main__":
    unittest.main()


class TestOcupacaoAlturaNoBanco(unittest.TestCase):
    def test_registra_ocupacao_e_altura_separados(self):
        import tempfile
        from pathlib import Path as _P
        from app import banco as _banco
        from app.logica import estimar as _estimar
        with tempfile.TemporaryDirectory() as tmp:
            conexao = _banco.conectar(_P(tmp) / "teste.db")
            r = _estimar(ocupacao_pct=25, altura_monte_m=5, formato="cume",
                         densidade_t_m3=1.0)
            _banco.registrar(
                conexao, data="2026-12-30", baia="Baia 1",
                ocupacao_pct=r.ocupacao_pct, altura_m=r.altura_m,
                formato=r.formato, densidade_t_m3=1.0,
                volume_m3=r.volume_m3, peso_central_t=r.peso_central_t,
                peso_min_t=r.peso_min_t, peso_max_t=r.peso_max_t,
                material="Shredder (sucata triturada)",
            )
            ultima = [m for m in _banco.listar(conexao)
                      if not m["simulado"]][-1]
            self.assertEqual(ultima["ocupacao_pct"], 25.0)
            self.assertEqual(ultima["altura_m"], 5.0)
            self.assertAlmostEqual(ultima["volume_m3"], 265.625)
            # exemplos antigos migrados: chão todo ocupado
            self.assertTrue(all(
                m["ocupacao_pct"] == 100.0
                for m in _banco.listar(conexao) if m["simulado"]
            ))
