import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import banco
from app.logica import analisar_calibracoes, densidade_calibrada, erro_estimativa


def calibracao(volume, estimado, real):
    return {
        "volume_m3": volume,
        "peso_estimado_t": estimado,
        "peso_real_t": real,
    }


class TestErro(unittest.TestCase):
    def test_subestimou(self):
        # estimou 612 t, balança deu 665 t: erro -53 t, -8,0%
        erro_t, erro_pct = erro_estimativa(612.0, 665.0)
        self.assertAlmostEqual(erro_t, -53.0)
        self.assertAlmostEqual(erro_pct, -7.97, places=2)

    def test_superestimou(self):
        erro_t, erro_pct = erro_estimativa(900.0, 800.0)
        self.assertAlmostEqual(erro_t, 100.0)
        self.assertAlmostEqual(erro_pct, 12.5)

    def test_entradas_invalidas(self):
        with self.assertRaises(ValueError):
            erro_estimativa(0, 800.0)
        with self.assertRaises(ValueError):
            erro_estimativa(800.0, 0)


class TestDensidadeCalibrada(unittest.TestCase):
    def test_recupera_densidade_real(self):
        # material de densidade real 0,90 estimado com 0,80:
        # volumes 1000 e 500 m3 pesam 900 e 450 t na balança
        cals = [calibracao(1000, 800, 900), calibracao(500, 400, 450)]
        self.assertAlmostEqual(densidade_calibrada(cals), 0.90)

    def test_sem_calibracao(self):
        self.assertIsNone(densidade_calibrada([]))


class TestResumo(unittest.TestCase):
    def test_vies_e_melhora_do_erro(self):
        # mesmo caso: viés de -11,1% (estimativa sempre abaixo)
        cals = [calibracao(1000, 800, 900), calibracao(500, 400, 450),
                calibracao(800, 640, 720)]
        r = analisar_calibracoes(cals)
        self.assertEqual(r.total, 3)
        self.assertAlmostEqual(r.vies_pct, -11.11, places=2)
        self.assertAlmostEqual(r.erro_medio_abs_pct, 11.11, places=2)
        self.assertAlmostEqual(r.densidade_calibrada, 0.90)
        self.assertAlmostEqual(r.erro_medio_abs_pct_calibrado, 0.0)
        self.assertEqual(r.confianca, "moderada")

    def test_poucas_calibracoes_confianca_fraca(self):
        r = analisar_calibracoes([calibracao(1000, 800, 900)])
        self.assertEqual(r.confianca, "fraca")

    def test_muitas_calibracoes_confianca_boa(self):
        cals = [calibracao(1000, 800, 880)] * 6
        self.assertEqual(analisar_calibracoes(cals).confianca, "boa")

    def test_sem_calibracoes(self):
        r = analisar_calibracoes([])
        self.assertEqual(r.total, 0)
        self.assertIsNone(r.densidade_calibrada)


class TestBancoCalibracao(unittest.TestCase):
    def test_exemplos_simulados_e_registro(self):
        conexao = banco.conectar(":memory:")
        exemplos = banco.listar_calibracoes(conexao)
        self.assertEqual(len(exemplos), 7)
        self.assertTrue(all(c["simulado"] for c in exemplos))
        # exemplos do shredder têm viés negativo: estimar com 0,90
        # subestima o material, cuja densidade real fica perto de 0,98
        shredder = [c for c in exemplos
                    if c["material"] == "Shredder (sucata triturada)"]
        resumo = analisar_calibracoes(shredder)
        self.assertLess(resumo.vies_pct, 0)
        self.assertGreater(resumo.densidade_calibrada, 0.90)
        self.assertLess(
            resumo.erro_medio_abs_pct_calibrado, resumo.erro_medio_abs_pct
        )

        banco.registrar_calibracao(
            conexao, data="2026-12-29", baia="Baia 1", volume_m3=1020.0,
            densidade_usada=0.80, peso_estimado_t=816.0, peso_real_t=887.0,
        )
        todas = banco.listar_calibracoes(conexao)
        self.assertEqual(len(todas), 8)
        # os exemplos usam datas relativas a hoje; pega a nossa pelo flag
        nossa = [c for c in todas if not c["simulado"]][-1]
        self.assertAlmostEqual(nossa["erro_t"], -71.0)

    def test_registro_invalido(self):
        conexao = banco.conectar(":memory:")
        with self.assertRaises(ValueError):
            banco.registrar_calibracao(
                conexao, data="2026-12-29", baia="Baia 1", volume_m3=1020.0,
                densidade_usada=0.80, peso_estimado_t=816.0, peso_real_t=0,
            )


if __name__ == "__main__":
    unittest.main()
