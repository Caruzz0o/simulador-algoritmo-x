# Simulador do algoritmo do X - cálculo da pontuação
# Base: twitter/the-algorithm (Heavy Ranker e home-mixer)

# pesos do Heavy Ranker
PESOS = {
    "curtida": 0.5,
    "retweet": 1.0,
    "resposta": 13.5,
    "clique_perfil": 12.0,
    "clique_conversa": 11.0,
    "resposta_respondida_autor": 75.0,
    "video_50": 0.005,
    "feedback_negativo": -74.0,
    "denuncia": -369.0,
}

# ajustes do home-mixer
FATOR_FORA_DA_REDE = 0.75
DECAIMENTO_AUTOR = 0.5
PISO_AUTOR = 0.25


def probabilidade(interacoes, visualizacoes):
    if visualizacoes <= 0:
        raise ValueError("visualizacoes deve ser maior que zero")
    if interacoes < 0:
        raise ValueError("interacoes não pode ser negativo")
    if interacoes > visualizacoes:
        raise ValueError("interacoes não pode ser maior que visualizacoes")
    return interacoes / visualizacoes


def score_heavy_ranker(probabilidades):
    # soma de peso * probabilidade
    score = 0.0
    for tipo, p in probabilidades.items():
        if tipo not in PESOS:
            raise KeyError(f"interação desconhecida: {tipo}")
        if not 0.0 <= p <= 1.0:
            raise ValueError(f"probabilidade fora de [0, 1]: {tipo}={p}")
        score += PESOS[tipo] * p
    return score


def multiplicador_diversidade(posicao_autor):
    # posição 0 = primeiro tweet do autor
    if posicao_autor < 0:
        raise ValueError("posicao_autor não pode ser negativa")
    return (1 - PISO_AUTOR) * DECAIMENTO_AUTOR ** posicao_autor + PISO_AUTOR


def aplicar_ajustes(score, fora_da_rede=False, posicao_autor=0,
                    tem_link=False, fator_link=1.0):
    # fator_link é hipótese nossa, não achamos esse fator no código do Twitter
    if not 0.0 <= fator_link <= 1.0:
        raise ValueError("fator_link deve estar entre 0 e 1")
    if score <= 0:
        return score
    resultado = score * multiplicador_diversidade(posicao_autor)
    if fora_da_rede:
        resultado *= FATOR_FORA_DA_REDE
    if tem_link:
        resultado *= fator_link
    return resultado


def pontuar_tweet(visualizacoes, interacoes, fora_da_rede=False,
                  posicao_autor=0, tem_link=False, fator_link=1.0):
    probs = {tipo: probabilidade(qtd, visualizacoes)
             for tipo, qtd in interacoes.items()}
    score = score_heavy_ranker(probs)
    return aplicar_ajustes(score, fora_da_rede, posicao_autor,
                           tem_link, fator_link)
