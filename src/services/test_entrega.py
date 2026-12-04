import unittest
from datetime import datetime

from entrega import (
    Plano,
    SemEntregadorDisponivelError,
    aplicar_prioridade,
    calcular_espera,
    calcular_janela_entrega,
    calcular_tempo_base,
    validar_plano,
)

AGORA = datetime(2026, 1, 1, 12, 0)


class TestEtapas(unittest.TestCase):
    def test_tempo_base_cresce_com_distancia(self):
        self.assertLess(calcular_tempo_base(2), calcular_tempo_base(10))

    def test_mais_entregadores_menos_espera(self):
        self.assertLess(calcular_espera(5), calcular_espera(1))

    def test_premium_reduz_espera(self):
        self.assertLess(
            aplicar_prioridade(10, Plano.PREMIUM),
            aplicar_prioridade(10, Plano.PADRAO),
        )

    def test_plano_invalido(self):
        with self.assertRaises(ValueError):
            validar_plano("gold")


class TestCriteriosDeAceite(unittest.TestCase):
    def test_premium_janela_igual_ou_mais_curta(self):
        padrao = calcular_janela_entrega(8, 3, "padrao", AGORA)
        premium = calcular_janela_entrega(8, 3, "premium", AGORA)
        self.assertLessEqual(
            premium.janela_fim - premium.janela_inicio,
            padrao.janela_fim - padrao.janela_inicio,
        )
        self.assertLessEqual(premium.janela_fim, padrao.janela_fim)

    def test_sem_entregador_retorna_erro(self):
        with self.assertRaises(SemEntregadorDisponivelError):
            calcular_janela_entrega(5, 0, "padrao", AGORA)

    def test_fim_maior_que_inicio(self):
        for dist in (0, 0.5, 5, 50):
            for plano in ("padrao", "premium"):
                j = calcular_janela_entrega(dist, 2, plano, AGORA)
                self.assertGreater(j.janela_fim, j.janela_inicio)


if __name__ == "__main__":
    unittest.main()
