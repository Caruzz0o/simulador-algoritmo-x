import unittest

from feed import INTERVALO_PUBLICACAO, Post, Simulacao, ranquear


def criar_post(id, usuario, visualizacoes, **interacoes):
    post = Post(id=id, autor=usuario, usuario=usuario, texto="")
    post.visualizacoes = visualizacoes
    post.interacoes.update(interacoes)
    return post


class TestRanquear(unittest.TestCase):
    def test_ordena_pela_pontuacao(self):
        posts = [criar_post(1, "@a", 100, curtida=10), criar_post(2, "@b", 100, resposta=10)]
        self.assertEqual([r.post.id for r in ranquear(posts)], [2, 1])

    def test_taxa_vale_mais_que_quantidade(self):
        # 10 respostas em 100 visualizações ganham de 500 curtidas em 10.000
        pequeno = criar_post(1, "@a", 100, resposta=10)
        grande = criar_post(2, "@b", 10000, curtida=500)
        self.assertEqual(ranquear([grande, pequeno])[0].post.id, 1)

    def test_segundo_post_do_mesmo_autor_perde_pontos(self):
        posts = [criar_post(1, "@a", 100, resposta=10), criar_post(2, "@a", 100, resposta=10)]
        segundo = [r for r in ranquear(posts) if r.posicao_autor == 1][0]
        self.assertAlmostEqual(segundo.pontuacao, segundo.score_modelo * 0.625)

    def test_posicao_do_autor_segue_o_score(self):
        # o melhor post do autor fica na posição 0 mesmo vindo depois na lista
        posts = [criar_post(1, "@a", 100, curtida=10), criar_post(2, "@a", 100, resposta=10)]
        resultados = {r.post.id: r for r in ranquear(posts)}
        self.assertEqual(resultados[2].posicao_autor, 0)
        self.assertEqual(resultados[1].posicao_autor, 1)

    def test_autores_diferentes_nao_se_penalizam(self):
        posts = [criar_post(1, "@a", 100, curtida=10), criar_post(2, "@b", 100, curtida=10)]
        self.assertEqual([r.posicao_autor for r in ranquear(posts)], [0, 0])

    def test_fora_da_rede_perde_para_post_igual_dentro_da_rede(self):
        dentro = criar_post(1, "@a", 100, curtida=10)
        fora = criar_post(2, "@b", 100, curtida=10)
        fora.fora_da_rede = True
        self.assertEqual([r.post.id for r in ranquear([fora, dentro])], [1, 2])

    def test_post_sem_visualizacoes_fica_com_zero(self):
        self.assertEqual(ranquear([criar_post(1, "@a", 0)])[0].pontuacao, 0.0)


class TestSimulacao(unittest.TestCase):
    def test_interacoes_nunca_passam_das_visualizacoes(self):
        sim = Simulacao(semente=1)
        for _ in range(30):
            sim.passo()
        for post in sim.posts:
            for qtd in post.interacoes.values():
                self.assertLessEqual(qtd, post.visualizacoes)

    def test_publica_post_novo_com_o_tempo(self):
        sim = Simulacao(semente=1)
        antes = len(sim.posts)
        for _ in range(INTERVALO_PUBLICACAO):
            sim.passo()
        self.assertEqual(len(sim.posts), antes + 1)

    def test_meu_post_nao_muda_sozinho(self):
        sim = Simulacao(semente=1)
        for _ in range(10):
            sim.passo()
        self.assertEqual(sim.meu_post.visualizacoes, 0)

    def test_mesma_semente_da_o_mesmo_resultado(self):
        a, b = Simulacao(semente=7), Simulacao(semente=7)
        for _ in range(10):
            a.passo()
            b.passo()
        self.assertEqual([p.visualizacoes for p in a.posts], [p.visualizacoes for p in b.posts])


if __name__ == "__main__":
    unittest.main()
