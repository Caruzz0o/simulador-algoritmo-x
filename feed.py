# Feed "Para você": junta os posts candidatos e ordena como o home-mixer

import random
from dataclasses import dataclass, field

from pontuacao import PESOS, aplicar_ajustes, probabilidade, score_heavy_ranker

TAMANHO_FEED = 5
INTERVALO_PUBLICACAO = 8  # passos da simulação entre um post novo e outro


@dataclass
class Post:
    id: int
    autor: str
    usuario: str
    texto: str
    fora_da_rede: bool = False
    tem_link: bool = False
    visualizacoes: int = 0
    interacoes: dict = field(default_factory=lambda: {tipo: 0 for tipo in PESOS})
    # só para a simulação automática: views por passo e chance de cada interação
    alcance: int = 0
    taxas: dict = field(default_factory=dict)


@dataclass
class Resultado:
    post: Post
    score_modelo: float
    posicao_autor: int
    pontuacao: float


def score_do_post(post):
    if post.visualizacoes == 0:
        return 0.0
    probs = {tipo: probabilidade(qtd, post.visualizacoes)
             for tipo, qtd in post.interacoes.items()}
    return score_heavy_ranker(probs)


def ranquear(posts, fator_link=1.0):
    scores = {post.id: score_do_post(post) for post in posts}

    # diversidade: dentro de cada autor, o post de maior score fica na posição 0
    por_autor = {}
    for post in posts:
        por_autor.setdefault(post.usuario, []).append(post)
    posicoes = {}
    for lista in por_autor.values():
        lista.sort(key=lambda p: scores[p.id], reverse=True)
        for posicao, post in enumerate(lista):
            posicoes[post.id] = posicao

    resultados = []
    for post in posts:
        pontuacao = aplicar_ajustes(scores[post.id], post.fora_da_rede,
                                    posicoes[post.id], post.tem_link, fator_link)
        resultados.append(Resultado(post, scores[post.id], posicoes[post.id], pontuacao))
    resultados.sort(key=lambda r: r.pontuacao, reverse=True)
    return resultados


def simular_passo(posts, rng):
    # interações sorteadas só para a demonstração andar sozinha;
    # isso não faz parte do algoritmo do X
    for post in posts:
        if not post.alcance:
            continue
        novas = rng.randint(post.alcance // 2, post.alcance)
        post.visualizacoes += novas
        for tipo, taxa in post.taxas.items():
            post.interacoes[tipo] += sum(1 for _ in range(novas) if rng.random() < taxa)
        # o autor só responde quem respondeu
        post.interacoes["resposta_respondida_autor"] = min(
            post.interacoes["resposta_respondida_autor"], post.interacoes["resposta"])


POSTS_INICIAIS = [
    {"autor": "Prof. Carlos", "usuario": "@profcarlos", "alcance": 30,
     "texto": "Pergunta para a turma: qual linguagem vocês aprenderam primeiro? Respondo todo mundo!",
     "taxas": {"curtida": 0.03, "resposta": 0.02, "resposta_respondida_autor": 0.006,
               "clique_conversa": 0.02, "clique_perfil": 0.005}},
    {"autor": "Memes BR", "usuario": "@memesbr", "fora_da_rede": True, "alcance": 80,
     "texto": "Quando o código funciona de primeira e você não sabe por quê",
     "taxas": {"curtida": 0.10, "retweet": 0.02, "resposta": 0.003, "clique_perfil": 0.005,
               "clique_conversa": 0.005, "feedback_negativo": 0.0005}},
    {"autor": "Tech Hoje", "usuario": "@techhoje", "tem_link": True, "alcance": 60,
     "texto": "Saiu a nova versão do Python. Veja o que mudou no link.",
     "taxas": {"curtida": 0.02, "retweet": 0.01, "resposta": 0.002, "clique_perfil": 0.002,
               "clique_conversa": 0.008}},
    {"autor": "Marina Lopes", "usuario": "@marinalopes", "alcance": 20,
     "texto": "Passei na prova de Cálculo! Obrigada a todo mundo que ajudou nos estudos",
     "taxas": {"curtida": 0.08, "resposta": 0.01, "resposta_respondida_autor": 0.004,
               "clique_perfil": 0.01}},
    {"autor": "Loja Promo", "usuario": "@lojapromo", "fora_da_rede": True, "tem_link": True,
     "alcance": 70, "texto": "SÓ HOJE!!! Celular com 90% de desconto, clique no link",
     "taxas": {"curtida": 0.004, "clique_perfil": 0.002, "feedback_negativo": 0.006,
               "denuncia": 0.001}},
    {"autor": "Bruno Dev", "usuario": "@brunodev", "fora_da_rede": True, "alcance": 40,
     "texto": "Vídeo curto: como usar o depurador do VS Code em 2 minutos",
     "taxas": {"curtida": 0.05, "retweet": 0.015, "video_50": 0.3, "clique_perfil": 0.01,
               "clique_conversa": 0.01}},
    {"autor": "Clube do Livro", "usuario": "@clubedolivro", "alcance": 15,
     "texto": "Qual foi o melhor livro que vocês leram esse ano?",
     "taxas": {"curtida": 0.05, "resposta": 0.008, "clique_perfil": 0.004,
               "clique_conversa": 0.01}},
    {"autor": "Memes BR", "usuario": "@memesbr", "fora_da_rede": True, "alcance": 80,
     "texto": "Eu explicando o trabalho em grupo que só eu fiz",
     "taxas": {"curtida": 0.09, "retweet": 0.02, "resposta": 0.004, "clique_perfil": 0.004,
               "clique_conversa": 0.005, "feedback_negativo": 0.0005}},
]

POSTS_FUTUROS = [
    {"autor": "Tech Hoje", "usuario": "@techhoje", "alcance": 90,
     "texto": "Chuva forte deixa parte da cidade sem energia. Acompanhe as atualizações.",
     "taxas": {"curtida": 0.02, "retweet": 0.03, "resposta": 0.01, "clique_conversa": 0.02,
               "clique_perfil": 0.002}},
    {"autor": "Fã Clube Futebol", "usuario": "@faclubefut", "fora_da_rede": True, "alcance": 120,
     "texto": "GOOOL nos acréscimos! Que jogo!",
     "taxas": {"curtida": 0.12, "retweet": 0.04, "resposta": 0.01, "clique_conversa": 0.01,
               "video_50": 0.4}},
    {"autor": "Prof. Carlos", "usuario": "@profcarlos", "alcance": 25,
     "texto": "Lembrete: entrega do relatório parcial até sexta.",
     "taxas": {"curtida": 0.04, "resposta": 0.005, "clique_conversa": 0.005}},
    {"autor": "Loja Promo", "usuario": "@lojapromo", "fora_da_rede": True, "tem_link": True,
     "alcance": 70, "texto": "Última chance!!! Frete grátis para todo o Brasil",
     "taxas": {"curtida": 0.003, "feedback_negativo": 0.008, "denuncia": 0.0015}},
    {"autor": "Marina Lopes", "usuario": "@marinalopes", "alcance": 20,
     "texto": "Alguém tem resumo de Física 1 para emprestar?",
     "taxas": {"curtida": 0.02, "resposta": 0.02, "resposta_respondida_autor": 0.01,
               "clique_conversa": 0.01}},
    {"autor": "Bruno Dev", "usuario": "@brunodev", "fora_da_rede": True, "alcance": 45,
     "texto": "Thread: 5 erros comuns de quem está começando em Python",
     "taxas": {"curtida": 0.06, "retweet": 0.02, "resposta": 0.005, "clique_conversa": 0.02,
               "clique_perfil": 0.01}},
]

MEU_POST = {"autor": "Você", "usuario": "@voce",
            "texto": "Meu post no simulador: o que vocês acham do algoritmo do X?"}


class Simulacao:
    def __init__(self, semente=None):
        self.rng = random.Random(semente)
        self.posts = []
        self.fila = list(POSTS_FUTUROS)
        self.tempo = 0
        self.proximo_id = 1
        for dados in POSTS_INICIAIS:
            self.publicar(dados)
        for _ in range(5):  # os posts iniciais já começam com alguns números
            simular_passo(self.posts, self.rng)
        # o seu post só muda pelos botões da tela
        self.meu_post = self.publicar(MEU_POST)

    def publicar(self, dados):
        post = Post(id=self.proximo_id, **dados)
        self.proximo_id += 1
        self.posts.append(post)
        return post

    def novo_post(self, texto):
        return self.publicar({**MEU_POST, "texto": texto})

    def passo(self):
        self.tempo += 1
        novos = []
        if self.tempo % INTERVALO_PUBLICACAO == 0 and self.fila:
            novos.append(self.publicar(self.fila.pop(0)))
        simular_passo(self.posts, self.rng)
        return novos
