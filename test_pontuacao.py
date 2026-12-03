import unittest

from pontuacao import (PESOS, aplicar_ajustes, multiplicador_diversidade,
                       pontuar_tweet, probabilidade, score_heavy_ranker)


class TestProbabilidade(unittest.TestCase):
    def test_taxa_simples(self):
        self.assertAlmostEqual(probabilidade(50, 1000), 0.05)

    def test_zero_interacoes(self):
        self.assertEqual(probabilidade(0, 1000), 0.0)

    def test_visualizacoes_zero_gera_erro(self):
        with self.assertRaises(ValueError):
            probabilidade(10, 0)

    def test_interacoes_negativas_geram_erro(self):
        with self.assertRaises(ValueError):
            probabilidade(-1, 100)

    def test_mais_interacoes_que_visualizacoes_gera_erro(self):
        with self.assertRaises(ValueError):
            probabilidade(200, 100)


class TestScoreHeavyRanker(unittest.TestCase):
    def test_sem_interacoes_score_zero(self):
        self.assertEqual(score_heavy_ranker({}), 0.0)

    def test_peso_de_cada_interacao(self):
        for tipo, peso in PESOS.items():
            with self.subTest(tipo=tipo):
                self.assertAlmostEqual(score_heavy_ranker({tipo: 1.0}), peso)

    def test_soma_ponderada(self):
        # 0.5*0.1 + 1.0*0.02 + 13.5*0.01 = 0.205
        probs = {"curtida": 0.1, "retweet": 0.02, "resposta": 0.01}
        self.assertAlmostEqual(score_heavy_ranker(probs), 0.205)

    def test_resposta_vale_27_curtidas(self):
        self.assertAlmostEqual(
            score_heavy_ranker({"resposta": 0.01}),
            score_heavy_ranker({"curtida": 0.27}))

    def test_denuncia_deixa_score_negativo(self):
        probs = {"curtida": 0.5, "denuncia": 0.01}
        self.assertLess(score_heavy_ranker(probs), 0)

    def test_interacao_desconhecida_gera_erro(self):
        with self.assertRaises(KeyError):
            score_heavy_ranker({"emoji": 0.1})

    def test_probabilidade_invalida_gera_erro(self):
        with self.assertRaises(ValueError):
            score_heavy_ranker({"curtida": 1.5})


class TestAjustes(unittest.TestCase):
    def test_diversidade_primeiro_tweet_sem_penalidade(self):
        self.assertEqual(multiplicador_diversidade(0), 1.0)

    def test_diversidade_decai_e_respeita_piso(self):
        self.assertAlmostEqual(multiplicador_diversidade(1), 0.625)
        self.assertAlmostEqual(multiplicador_diversidade(50), 0.25, places=6)

    def test_fora_da_rede_reduz_25_por_cento(self):
        self.assertAlmostEqual(aplicar_ajustes(10.0, fora_da_rede=True), 7.5)

    def test_link_sem_fator_nao_muda_score(self):
        self.assertEqual(aplicar_ajustes(10.0, tem_link=True), 10.0)

    def test_link_com_fator_hipotetico(self):
        self.assertAlmostEqual(
            aplicar_ajustes(10.0, tem_link=True, fator_link=0.5), 5.0)

    def test_penalidade_nao_melhora_score_negativo(self):
        self.assertEqual(aplicar_ajustes(-5.0, fora_da_rede=True), -5.0)

    def test_fator_link_invalido_gera_erro(self):
        with self.assertRaises(ValueError):
            aplicar_ajustes(10.0, tem_link=True, fator_link=2.0)


class TestPontuarTweet(unittest.TestCase):
    def test_muitas_curtidas_fora_da_rede_com_link(self):
        base = pontuar_tweet(1000, {"curtida": 900})
        penalizado = pontuar_tweet(1000, {"curtida": 900}, fora_da_rede=True,
                                   tem_link=True, fator_link=0.5)
        self.assertAlmostEqual(base, 0.45)
        self.assertAlmostEqual(penalizado, 0.45 * 0.75 * 0.5)

    def test_respostas_superam_curtidas(self):
        com_respostas = pontuar_tweet(1000, {"resposta": 10})
        com_curtidas = pontuar_tweet(1000, {"curtida": 100})
        self.assertGreater(com_respostas, com_curtidas)


if __name__ == "__main__":
    unittest.main()
