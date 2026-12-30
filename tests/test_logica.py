import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.logica import (
    FATORES_FORMATO,
    estimar,
    formatar_faixa_br,
    formatar_numero_br,
    volume_baia,
)


class TestGeometria(unittest.TestCase):
    def test_baia_cheia(self):
        # retângulo 10 x 25 x 8 = 2.000 m3
        r = estimar(percentual=100, formato="topo_plano")
        self.assertEqual(r.volume_m3, 2000.0)
        self.assertEqual(r.altura_m, 8.0)

    def test_metade_da_baia(self):
        # 50% da parede = 4 m de altura: 10 x 25 x 4 = 1.000 m3
        r = estimar(percentual=50, formato="topo_plano")
        self.assertEqual(r.volume_m3, 1000.0)
        self.assertEqual(r.altura_m, 4.0)

    def test_exemplo_60_por_cento_cume(self):
        # 60% x 8 m = 4,8 m; caixa 10 x 25 x 4,8 = 1.200 m3;
        # cume corrige por 0,85 -> 1.020 m3; densidade 0,80 -> 816 t,
        # faixa de ±20%: 652,8 a 979,2 t
        r = estimar(percentual=60, formato="cume")
        self.assertAlmostEqual(r.altura_m, 4.8)
        self.assertAlmostEqual(r.volume_caixa_m3, 1200.0)
        self.assertAlmostEqual(r.volume_m3, 1020.0)
        self.assertAlmostEqual(r.peso_central_t, 816.0)
        self.assertAlmostEqual(r.peso_min_t, 652.8)
        self.assertAlmostEqual(r.peso_max_t, 979.2)

    def test_altura_equivale_percentual_antigo(self):
        # compatibilidade: percentual antigo = altura em % da parede,
        # chão todo ocupado
        por_altura = estimar(altura_monte_m=4.0, formato="cume")
        por_pct = estimar(percentual=50, formato="cume")
        self.assertEqual(por_altura.volume_m3, por_pct.volume_m3)
        self.assertEqual(por_altura.ocupacao_pct, 100.0)
        self.assertEqual(por_pct.ocupacao_pct, 100.0)

    def test_altura_acima_da_parede_e_limitada(self):
        r = estimar(altura_monte_m=20)
        self.assertEqual(r.altura_m, 8.0)
        self.assertEqual(r.ocupacao_pct, 100.0)

    def test_baia_vazia(self):
        r = estimar(percentual=0)
        self.assertEqual(r.volume_m3, 0.0)
        self.assertEqual(r.peso_central_t, 0.0)

    def test_dimensoes_editaveis(self):
        self.assertEqual(volume_baia(5, 10, 3), 150.0)


class TestFatorFormato(unittest.TestCase):
    def test_fatores(self):
        self.assertEqual(FATORES_FORMATO["topo_plano"], 1.00)
        self.assertEqual(FATORES_FORMATO["cume"], 0.85)
        self.assertEqual(FATORES_FORMATO["cone"], 0.70)

    def test_tres_formatos_sobre_a_mesma_caixa(self):
        # caixa a 60%: 1.200 m3; plano 1.200, cume 1.020, cone 840
        plano = estimar(percentual=60, formato="topo_plano")
        cume = estimar(percentual=60, formato="cume")
        cone = estimar(percentual=60, formato="cone")
        self.assertAlmostEqual(plano.volume_m3, 1200.0)
        self.assertAlmostEqual(cume.volume_m3, 1020.0)
        self.assertAlmostEqual(cone.volume_m3, 840.0)
        for r in (plano, cume, cone):
            self.assertAlmostEqual(r.volume_caixa_m3, 1200.0)

    def test_padrao_e_cume(self):
        r = estimar(percentual=60)
        self.assertEqual(r.formato, "cume")
        self.assertAlmostEqual(r.volume_m3, 1020.0)

    def test_formato_invalido(self):
        with self.assertRaises(ValueError):
            estimar(percentual=60, formato="piramide")


class TestFaixaDePeso(unittest.TestCase):
    def test_faixa_com_incerteza(self):
        r = estimar(percentual=100, densidade_t_m3=0.8, incerteza_pct=20,
                    formato="topo_plano")
        self.assertEqual(r.peso_central_t, 1600.0)
        self.assertEqual(r.peso_min_t, 1280.0)
        self.assertEqual(r.peso_max_t, 1920.0)

    def test_incerteza_zero(self):
        r = estimar(percentual=50, incerteza_pct=0)
        self.assertEqual(r.peso_min_t, r.peso_central_t)
        self.assertEqual(r.peso_max_t, r.peso_central_t)

    def test_densidade_maior_pesa_mais(self):
        leve = estimar(percentual=60, densidade_t_m3=0.4)
        pesada = estimar(percentual=60, densidade_t_m3=1.2)
        self.assertGreater(pesada.peso_central_t, leve.peso_central_t)

    def test_entradas_invalidas(self):
        with self.assertRaises(ValueError):
            estimar(percentual=150)
        with self.assertRaises(ValueError):
            estimar()
        with self.assertRaises(ValueError):
            estimar(percentual=50, densidade_t_m3=0)


class TestFormatacaoBR(unittest.TestCase):
    def test_milhar_e_decimal(self):
        self.assertEqual(formatar_numero_br(1202.4), "1.202,4")
        self.assertEqual(formatar_numero_br(2000), "2.000,0")
        self.assertEqual(formatar_numero_br(0.8, 2), "0,80")

    def test_none_e_nan(self):
        self.assertEqual(formatar_numero_br(None), "—")
        self.assertEqual(formatar_numero_br(float("nan")), "—")

    def test_faixa(self):
        self.assertEqual(formatar_faixa_br(1280, 1920), "1.280,0–1.920,0 t")


if __name__ == "__main__":
    unittest.main()


class TestOcupacaoEAlturaSeparados(unittest.TestCase):
    def test_caso_da_operacao_25_por_cento_5_metros(self):
        # 25% do chão, monte de 5 m, cume:
        # 10 x 25 x 0,25 x 5 x 0,85 = 265,625 m3
        r = estimar(ocupacao_pct=25, altura_monte_m=5, formato="cume")
        self.assertAlmostEqual(r.volume_caixa_m3, 312.5)
        self.assertAlmostEqual(r.volume_m3, 265.625)
        self.assertEqual(r.ocupacao_pct, 25.0)
        self.assertEqual(r.altura_m, 5.0)

    def test_baia_cheia_igual_modelo_anterior(self):
        r = estimar(ocupacao_pct=100, altura_monte_m=8, formato="topo_plano")
        self.assertEqual(r.volume_m3, 2000.0)

    def test_ocupacao_e_altura_independentes(self):
        pouco_chao_alto = estimar(ocupacao_pct=25, altura_monte_m=5)
        muito_chao_baixo = estimar(ocupacao_pct=100, altura_monte_m=1.25)
        self.assertAlmostEqual(pouco_chao_alto.volume_m3,
                               muito_chao_baixo.volume_m3)
        self.assertNotEqual(pouco_chao_alto.ocupacao_pct,
                            muito_chao_baixo.ocupacao_pct)

    def test_so_altura_assume_chao_todo(self):
        r = estimar(altura_monte_m=4.0, formato="topo_plano")
        self.assertEqual(r.ocupacao_pct, 100.0)
        self.assertEqual(r.volume_m3, 1000.0)

    def test_ocupacao_sem_altura_erro(self):
        with self.assertRaises(ValueError):
            estimar(ocupacao_pct=25)
        with self.assertRaises(ValueError):
            estimar(ocupacao_pct=150, altura_monte_m=5)
