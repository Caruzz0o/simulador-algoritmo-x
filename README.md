# Simulador do Algoritmo do X

Simulador educacional do algoritmo de recomendação do X (antigo Twitter), feito na disciplina
Oficina de Integração 1 da UTFPR, Câmpus Apucarana. A partir do código que o Twitter publicou em
2023 ([twitter/the-algorithm](https://github.com/twitter/the-algorithm) e
[twitter/the-algorithm-ml](https://github.com/twitter/the-algorithm-ml)), fizemos engenharia
reversa da conta que ordena os posts da aba "Para você" e refizemos essa conta em Python.

Equipe: Felipe Caruzzo Rosini e José Vinicio Fernandes da Costa.

| Arquivo | O que tem |
|---|---|
| `pontuacao.py` | conta do Heavy Ranker e ajustes do home-mixer (Fase 2) |
| `feed.py` | ranking do feed com diversidade de autor e a simulação automática |
| `interface.py` | as duas janelas do simulador (Fase 3) |
| `test_pontuacao.py`, `test_feed.py` | testes de unidade |

## Como abrir o simulador

Na pasta do projeto, com Python 3:

```bash
python interface.py
```

Abrem duas janelas:

- **Controle:** escolhe um post, muda as estatísticas dele (barras e botões +1/+10) e mostra
  por que ele tem aquela pontuação. O botão "Iniciar" deixa a simulação rodando: os outros
  posts ganham visualizações e interações sozinhos e posts novos vão sendo publicados.
- **Para você:** o feed de @ana com os 5 posts de maior pontuação. Os cards sobem, descem,
  entram e saem conforme o ranking muda, e o log mostra o que aconteceu.

As interações automáticas são sorteadas só para a demonstração andar sozinha. O ranking segue
as regras do código do X. A interface usa `tkinter`, que já vem com o Python.

## O que o módulo faz

`pontuacao.py` reproduz em Python a conta do Heavy Ranker e os ajustes do home-mixer:

1. **Probabilidade de cada interação:** `P = interações / visualizações`.
2. **Score do modelo:** `score = soma(peso_i * P_i)`, com os pesos de `PESOS`.
3. **Ajustes sobre score positivo:**
   - diversidade de autor: `(1 - 0,25) * 0,5^posição + 0,25`;
   - fora da rede (quem o usuário não segue): `* 0,75`;
   - link externo: `* fator_link` (padrão 1,0, porque o código público não traz esse fator).

| Função | Para que serve |
|---|---|
| `probabilidade(interacoes, visualizacoes)` | taxa de uma interação por visualização |
| `score_heavy_ranker(probabilidades)` | soma ponderada das probabilidades |
| `multiplicador_diversidade(posicao_autor)` | penalidade por tweets seguidos do mesmo autor |
| `aplicar_ajustes(score, ...)` | aplica diversidade, fora da rede e link |
| `pontuar_tweet(visualizacoes, interacoes, ...)` | faz tudo: contagens → pontuação final |

Exemplo:

```python
from pontuacao import pontuar_tweet
pontuar_tweet(1000, {"curtida": 900, "resposta": 10}, fora_da_rede=True)
```

## Como rodar os testes

Só precisa do Python 3. O `unittest` vem na biblioteca padrão, então não há nada para instalar.

```bash
python -m unittest -v
```

O resultado esperado é `Ran 32 tests` e `OK`: 21 em `test_pontuacao.py` e 11 em
`test_feed.py`.

## Fontes

- Pesos (5/abr/2023): [the-algorithm-ml, projects/home/recap/README.md](https://github.com/twitter/the-algorithm-ml/blob/main/projects/home/recap/README.md)
- Fora da rede: [OONTweetScalingScorer.scala](https://github.com/twitter/the-algorithm/blob/main/home-mixer/server/src/main/scala/com/twitter/home_mixer/functional_component/scorer/OONTweetScalingScorer.scala)
- Diversidade de autor: [DiversityDiscountProvider.scala](https://github.com/twitter/the-algorithm/blob/main/home-mixer/server/src/main/scala/com/twitter/home_mixer/product/scored_tweets/scorer/DiversityDiscountProvider.scala)
- Valores padrão dos dois fatores: [ScoredTweetsParam.scala](https://github.com/twitter/the-algorithm/blob/main/home-mixer/server/src/main/scala/com/twitter/home_mixer/product/scored_tweets/param/ScoredTweetsParam.scala)
