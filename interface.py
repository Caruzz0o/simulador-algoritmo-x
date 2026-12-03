# Interface do simulador (Fase 3 do roteiro)
# Duas janelas: o painel de controle e o feed "Para você".
# Rodar: python interface.py

import tkinter as tk
from tkinter import font, simpledialog, ttk

from feed import TAMANHO_FEED, Simulacao, ranquear
from pontuacao import (FATOR_FORA_DA_REDE, PESOS, multiplicador_diversidade,
                       probabilidade, score_heavy_ranker)

NOMES = {
    "curtida": "Curtidas",
    "retweet": "Retweets",
    "resposta": "Respostas",
    "clique_perfil": "Cliques no perfil",
    "clique_conversa": "Cliques na conversa",
    "resposta_respondida_autor": "Respostas que o autor respondeu",
    "video_50": "Viram 50% do vídeo",
    "feedback_negativo": "Feedback negativo",
    "denuncia": "Denúncias",
}

SEMENTE = 2026  # mesma semente = mesma simulação toda vez que abrir

VERMELHO = "#b00020"
VERDE = "#1b7f3b"
AZUL = "#1d9bf0"
LARANJA = "#c25e00"
CINZA = "#536471"


def br(numero, casas=4):
    return f"{numero:.{casas}f}".replace(".", ",")


def num(numero):
    return f"{numero:g}".replace(".", ",")


def milhar(numero):
    return f"{numero:,}".replace(",", ".")


def contar(numero, singular, plural):
    return f"{milhar(numero)} {singular if numero == 1 else plural}"


def rotulo(post):
    return f"{post.autor} ({post.usuario}): {post.texto[:35]}"


def resumo(post, tamanho=22):
    if len(post.texto) <= tamanho:
        return post.texto
    return post.texto[:tamanho - 3] + "..."


class PainelControle:
    def __init__(self, janela):
        self.janela = janela
        janela.title("Simulador do Algoritmo do X - Controle")
        janela.resizable(False, False)

        self.sim = Simulacao(SEMENTE)
        self.selecionado = self.sim.meu_post
        self.resultados = []
        self.opcoes = []
        self.rodando = False
        self.agendado = None
        self.carregando = False

        self.velocidade = tk.IntVar(value=2)
        self.fator_link = tk.DoubleVar(value=1.0)
        self.texto = tk.StringVar()
        self.fora_da_rede = tk.BooleanVar()
        self.tem_link = tk.BooleanVar()
        self.visualizacoes = tk.IntVar()
        self.contagens = {tipo: tk.IntVar() for tipo in PESOS}
        self.barras = {}

        self.montar_simulacao()
        self.montar_post()
        self.montar_estatisticas()
        self.montar_resultado()

        for var in [self.texto, self.fora_da_rede, self.tem_link, *self.contagens.values()]:
            var.trace_add("write", self.editar_post)
        self.fator_link.trace_add("write", lambda *_: self.atualizar())

        # as duas janelas abrem lado a lado
        janela.geometry("+10+10")
        janela.update_idletasks()
        self.feed = JanelaFeed(tk.Toplevel(janela), self)
        self.feed.janela.geometry(f"+{janela.winfo_width() + 25}+10")

        self.carregar_post()
        self.atualizar()

    def montar_simulacao(self):
        quadro = ttk.LabelFrame(self.janela, text="Simulação", padding=8)
        quadro.grid(row=0, column=0, sticky="ew", padx=10, pady=(10, 5))
        self.botao_rodar = ttk.Button(quadro, text="Iniciar", width=9, command=self.alternar)
        self.botao_rodar.pack(side="left")
        ttk.Button(quadro, text="Reiniciar", command=self.reiniciar).pack(side="left", padx=6)
        ttk.Label(quadro, text="Velocidade").pack(side="left", padx=(10, 4))
        tk.Scale(quadro, from_=1, to=5, orient="horizontal", showvalue=False, length=80,
                 variable=self.velocidade).pack(side="left")
        self.texto_tempo = ttk.Label(quadro)
        self.texto_tempo.pack(side="left", padx=10)

    def montar_post(self):
        quadro = ttk.LabelFrame(self.janela, text="Post selecionado", padding=8)
        quadro.grid(row=1, column=0, sticky="ew", padx=10, pady=5)
        self.escolha = ttk.Combobox(quadro, state="readonly", width=50)
        self.escolha.grid(row=0, column=0, columnspan=2, sticky="w")
        self.escolha.bind("<<ComboboxSelected>>", self.trocar_post)
        ttk.Button(quadro, text="Novo post", command=self.novo_post).grid(row=0, column=2, padx=(6, 0))
        ttk.Entry(quadro, textvariable=self.texto, width=62).grid(
            row=1, column=0, columnspan=3, sticky="ew", pady=6)
        ttk.Checkbutton(quadro, text="Autor fora da rede de @ana",
                        variable=self.fora_da_rede).grid(row=2, column=0, sticky="w")
        ttk.Checkbutton(quadro, text="Tem link externo",
                        variable=self.tem_link).grid(row=2, column=1, sticky="w")

    def montar_estatisticas(self):
        quadro = ttk.LabelFrame(self.janela, text="Estatísticas do post", padding=8)
        quadro.grid(row=2, column=0, sticky="nsew", padx=10, pady=(5, 10))

        ttk.Label(quadro, text="Visualizações").grid(row=0, column=0, sticky="w")
        campo = ttk.Spinbox(quadro, from_=0, to=1000000, increment=100, width=9,
                            textvariable=self.visualizacoes, command=self.confirmar_visualizacoes)
        campo.grid(row=0, column=1, sticky="w", padx=6, pady=(0, 4))
        # só aplica quando termina de digitar, senão "150" passaria por "1" e cortaria tudo
        campo.bind("<Return>", self.confirmar_visualizacoes)
        campo.bind("<FocusOut>", self.confirmar_visualizacoes)
        ttk.Button(quadro, text="+100", width=5,
                   command=lambda: self.somar("visualizacoes", 100)).grid(row=0, column=3, columnspan=2)

        for linha, tipo in enumerate(PESOS, start=1):
            ttk.Label(quadro, text=NOMES[tipo]).grid(row=linha, column=0, sticky="w")
            barra = tk.Scale(quadro, from_=0, to=0, orient="horizontal", showvalue=False,
                             length=130, variable=self.contagens[tipo])
            barra.grid(row=linha, column=1, padx=6)
            ttk.Label(quadro, textvariable=self.contagens[tipo], width=6,
                      anchor="e").grid(row=linha, column=2, padx=(0, 6))
            ttk.Button(quadro, text="+1", width=3,
                       command=lambda t=tipo: self.somar(t, 1)).grid(row=linha, column=3)
            ttk.Button(quadro, text="+10", width=4,
                       command=lambda t=tipo: self.somar(t, 10)).grid(row=linha, column=4)
            self.barras[tipo] = barra

    def montar_resultado(self):
        quadro = ttk.LabelFrame(self.janela, text="Por que essa pontuação?", padding=8)
        quadro.grid(row=0, column=1, rowspan=3, sticky="nsew", padx=(0, 10), pady=10)

        self.tabela = ttk.Treeview(quadro, columns=("prob", "peso", "parcial"),
                                   height=len(PESOS))
        self.tabela.heading("#0", text="Interação")
        self.tabela.heading("prob", text="Probabilidade")
        self.tabela.heading("peso", text="Peso")
        self.tabela.heading("parcial", text="Peso × prob.")
        self.tabela.column("#0", width=210)
        self.tabela.column("prob", width=85, anchor="e")
        self.tabela.column("peso", width=50, anchor="e")
        self.tabela.column("parcial", width=80, anchor="e")
        self.tabela.tag_configure("negativo", foreground=VERMELHO)
        for tipo in PESOS:
            self.tabela.insert("", "end", iid=tipo, text=NOMES[tipo])
        self.tabela.grid(row=0, column=0, columnspan=3, sticky="ew", pady=(0, 8))

        self.fonte_grande = font.nametofont("TkDefaultFont").copy()
        self.fonte_grande.configure(size=15, weight="bold")
        self.fonte_negrito = font.nametofont("TkDefaultFont").copy()
        self.fonte_negrito.configure(weight="bold")

        self.texto_score = ttk.Label(quadro)
        self.texto_diversidade = ttk.Label(quadro)
        self.texto_fora = ttk.Label(quadro)
        self.texto_link = ttk.Label(quadro)
        self.texto_final = ttk.Label(quadro, font=self.fonte_grande)
        self.texto_feed = ttk.Label(quadro, font=self.fonte_negrito)
        self.texto_aviso = ttk.Label(quadro, foreground=VERMELHO, wraplength=400)
        textos = [self.texto_score, self.texto_diversidade, self.texto_fora, self.texto_link,
                  self.texto_final, self.texto_feed, self.texto_aviso]
        for linha, texto in enumerate(textos, start=1):
            texto.grid(row=linha, column=0, columnspan=3, sticky="w", pady=1)
        self.texto_final.grid_configure(pady=(8, 1))

        ttk.Separator(quadro).grid(row=8, column=0, columnspan=3, sticky="ew", pady=8)
        ttk.Label(quadro, text="fator_link (hipótese, vale para todos)").grid(row=9, column=0, sticky="w")
        tk.Scale(quadro, from_=0, to=1, resolution=0.05, orient="horizontal", showvalue=False,
                 length=100, variable=self.fator_link).grid(row=9, column=1, padx=6)
        self.texto_fator = ttk.Label(quadro, width=4)
        self.texto_fator.grid(row=9, column=2, sticky="w")

    def carregar_post(self):
        # copia os números do post selecionado para a tela
        post = self.selecionado
        self.carregando = True
        if self.texto.get() != post.texto:
            self.texto.set(post.texto)
        self.fora_da_rede.set(post.fora_da_rede)
        self.tem_link.set(post.tem_link)
        self.visualizacoes.set(post.visualizacoes)
        for tipo, barra in self.barras.items():
            barra.configure(to=post.visualizacoes)
            self.contagens[tipo].set(post.interacoes[tipo])
        self.carregando = False
        self.atualizar_lista()

    def atualizar_lista(self):
        self.opcoes = list(self.sim.posts)
        self.escolha.configure(values=[rotulo(p) for p in self.opcoes])
        self.escolha.current(self.opcoes.index(self.selecionado))

    def editar_post(self, *_):
        if self.carregando:
            return
        post = self.selecionado
        post.texto = self.texto.get()
        post.fora_da_rede = self.fora_da_rede.get()
        post.tem_link = self.tem_link.get()
        for tipo, var in self.contagens.items():
            post.interacoes[tipo] = min(var.get(), post.visualizacoes)
        self.atualizar_lista()
        self.atualizar()

    def confirmar_visualizacoes(self, *_):
        post = self.selecionado
        try:
            post.visualizacoes = max(self.visualizacoes.get(), 0)
        except tk.TclError:
            pass
        for tipo in post.interacoes:
            post.interacoes[tipo] = min(post.interacoes[tipo], post.visualizacoes)
        self.carregar_post()
        self.atualizar()

    def somar(self, tipo, quantidade):
        post = self.selecionado
        if tipo == "visualizacoes":
            post.visualizacoes += quantidade
        else:
            post.interacoes[tipo] += quantidade
            # cada interação vem de alguém que viu o post
            post.visualizacoes = max(post.visualizacoes, post.interacoes[tipo])
        self.carregar_post()
        self.atualizar()

    def trocar_post(self, _evento):
        self.selecionado = self.opcoes[self.escolha.current()]
        self.carregar_post()
        self.atualizar()

    def novo_post(self):
        texto = simpledialog.askstring("Novo post", "Texto do post:", parent=self.janela)
        if not texto:
            return
        self.selecionado = self.sim.novo_post(texto)
        self.feed.registrar(f'Você publicou: "{resumo(self.selecionado, 30)}"')
        self.carregar_post()
        self.atualizar()

    def alternar(self):
        self.rodando = not self.rodando
        self.botao_rodar.configure(text="Pausar" if self.rodando else "Iniciar")
        if self.rodando:
            self.passo()
        elif self.agendado:
            self.janela.after_cancel(self.agendado)
            self.agendado = None

    def passo(self):
        for novo in self.sim.passo():
            self.feed.registrar(f'{novo.autor} publicou: "{resumo(novo, 30)}"')
        self.carregar_post()
        self.atualizar()
        self.agendado = self.janela.after(1000 // self.velocidade.get(), self.passo)

    def reiniciar(self):
        if self.rodando:
            self.alternar()
        self.sim = Simulacao(SEMENTE)
        self.selecionado = self.sim.meu_post
        self.feed.limpar()
        self.carregar_post()
        self.atualizar()

    def atualizar(self):
        try:
            fator_link = self.fator_link.get()
        except tk.TclError:
            fator_link = 1.0
        self.resultados = ranquear(self.sim.posts, fator_link)
        self.mostrar_resultado(fator_link)
        self.feed.atualizar(self.resultados, self.selecionado)
        self.texto_tempo.configure(text=f"Tempo: {self.sim.tempo}")

    def mostrar_resultado(self, fator_link):
        post = self.selecionado
        for lugar, r in enumerate(self.resultados, start=1):
            if r.post is post:
                break

        for tipo in PESOS:
            p = probabilidade(post.interacoes[tipo], post.visualizacoes) if post.visualizacoes else 0.0
            parcial = score_heavy_ranker({tipo: p})
            self.tabela.item(tipo, values=(f"{br(p * 100, 2)}%", num(PESOS[tipo]), br(parcial)),
                             tags=("negativo",) if parcial < 0 else ())

        if r.score_modelo > 0:
            multiplicadores = [multiplicador_diversidade(r.posicao_autor),
                               FATOR_FORA_DA_REDE if post.fora_da_rede else 1,
                               fator_link if post.tem_link else 1]
            textos = [f"× {num(m)}" for m in multiplicadores]
            aviso = ""
        else:
            textos = ["não aplicado"] * 3
            if post.visualizacoes:
                aviso = "Score menor ou igual a zero: os ajustes não são aplicados."
            else:
                aviso = "Post sem visualizações: ainda não dá para estimar as probabilidades."

        self.texto_score.configure(text=f"Score do modelo (Heavy Ranker): {br(r.score_modelo)}")
        self.texto_diversidade.configure(
            text=f"Diversidade de autor ({r.posicao_autor + 1}º post de {post.usuario}): {textos[0]}")
        self.texto_fora.configure(text=f"Fora da rede: {textos[1]}")
        self.texto_link.configure(text=f"Link externo: {textos[2]}")
        self.texto_final.configure(text=f"Pontuação final: {br(r.pontuacao)}")
        no_feed = lugar <= TAMANHO_FEED
        situacao = "aparece no feed" if no_feed else "fora do feed"
        self.texto_feed.configure(text=f"Ranking: #{lugar} de {len(self.resultados)} ({situacao})",
                                  foreground=VERDE if no_feed else VERMELHO)
        self.texto_aviso.configure(text=aviso)
        self.texto_fator.configure(text=num(fator_link))


class JanelaFeed:
    LARGURA = 470
    ALTURA = 86
    ESPACO = 10

    def __init__(self, janela, painel):
        self.janela = janela
        self.painel = painel
        janela.title("Para você - feed de @ana")
        janela.resizable(False, False)
        janela.protocol("WM_DELETE_WINDOW", painel.janela.destroy)

        familia = font.nametofont("TkDefaultFont").actual("family")
        self.fonte = (familia, 10)
        self.fonte_negrito = (familia, 10, "bold")
        self.fonte_pequena = (familia, 9)
        self.fonte_rank = (familia, 14, "bold")

        ttk.Label(janela, text="Para você", font=(familia, 16, "bold")).pack(anchor="w", padx=12, pady=(10, 0))
        self.subtitulo = ttk.Label(janela, foreground=CINZA)
        self.subtitulo.pack(anchor="w", padx=12)

        self.altura_canvas = TAMANHO_FEED * (self.ALTURA + self.ESPACO) + self.ESPACO
        self.canvas = tk.Canvas(janela, width=self.LARGURA + 20, height=self.altura_canvas,
                                background="#f7f9f9", highlightthickness=0)
        self.canvas.pack(pady=6)

        ttk.Label(janela, text="Fora do feed", font=self.fonte_negrito).pack(anchor="w", padx=12)
        self.lista_fora = tk.Listbox(janela, height=3, font=self.fonte_pequena, activestyle="none")
        self.lista_fora.pack(fill="x", padx=12)
        ttk.Label(janela, text="Acontecimentos", font=self.fonte_negrito).pack(anchor="w", padx=12, pady=(6, 0))
        self.lista_eventos = tk.Listbox(janela, height=4, font=self.fonte_pequena, activestyle="none")
        self.lista_eventos.pack(fill="x", padx=12, pady=(0, 10))

        self.limpar()

    def limpar(self):
        self.canvas.delete("all")
        self.cards = {}
        self.nomes = {}
        self.y_atual = {}
        self.y_alvo = {}
        self.saindo = set()
        self.marcas = {}
        self.ordem_anterior = None  # None = primeira vez, não registra acontecimentos
        self.animando = False
        self.lista_eventos.delete(0, "end")

    def registrar(self, mensagem):
        self.lista_eventos.insert(0, f"t={self.painel.sim.tempo}   {mensagem}")
        self.lista_eventos.delete(60, "end")

    def y_slot(self, indice):
        return self.ESPACO + indice * (self.ALTURA + self.ESPACO)

    def criar_card(self, post, y):
        c, x, tag = self.canvas, 10, f"post{post.id}"
        itens = {
            "fundo": c.create_rectangle(x, y, x + self.LARGURA, y + self.ALTURA,
                                        fill="white", outline="#cfd9de", tags=tag),
            "rank": c.create_text(x + 22, y + 24, font=self.fonte_rank, tags=tag),
            "mudanca": c.create_text(x + 22, y + 48, font=self.fonte_pequena, tags=tag),
            "autor": c.create_text(x + 48, y + 14, anchor="w", text=post.autor,
                                   font=self.fonte_negrito, tags=tag),
        }
        fim = c.bbox(itens["autor"])[2]
        itens["usuario"] = c.create_text(fim + 5, y + 14, anchor="w", text=post.usuario,
                                         font=self.fonte, fill=CINZA, tags=tag)
        fim = c.bbox(itens["usuario"])[2]
        itens["selo"] = c.create_text(fim + 8, y + 14, anchor="w", font=self.fonte_pequena, tags=tag)
        itens["pontos"] = c.create_text(x + self.LARGURA - 10, y + 14, anchor="e",
                                        font=self.fonte_negrito, tags=tag)
        itens["texto"] = c.create_text(x + 48, y + 26, anchor="nw", width=self.LARGURA - 60,
                                       font=self.fonte, tags=tag)
        itens["stats"] = c.create_text(x + 48, y + self.ALTURA - 13, anchor="w",
                                       font=self.fonte_pequena, fill=CINZA, tags=tag)
        self.cards[post.id] = itens
        self.y_atual[post.id] = y
        # o trecho do texto separa dois posts do mesmo autor no log
        self.nomes[post.id] = f'{post.autor} ("{resumo(post)}")'

    def preencher_card(self, r, lugar, selecionado):
        c, itens, post = self.canvas, self.cards[r.post.id], r.post
        c.itemconfigure(itens["rank"], text=f"#{lugar}")
        selo = "Fora da rede" if post.fora_da_rede else "Seguindo"
        if post.tem_link:
            selo += " · link"
        c.itemconfigure(itens["selo"], text=selo, fill=LARANJA if post.fora_da_rede else VERDE)
        c.itemconfigure(itens["pontos"], text=f"pontuação {br(r.pontuacao)}")
        texto = post.texto if len(post.texto) <= 95 else post.texto[:92] + "..."
        c.itemconfigure(itens["texto"], text=texto)
        c.itemconfigure(itens["stats"], text=" · ".join([
            contar(post.visualizacoes, "visualização", "visualizações"),
            contar(post.interacoes["curtida"], "curtida", "curtidas"),
            contar(post.interacoes["retweet"], "retweet", "retweets"),
            contar(post.interacoes["resposta"], "resposta", "respostas")]))
        c.itemconfigure(itens["fundo"], outline=AZUL if selecionado else "#cfd9de",
                        width=3 if selecionado else 1)
        if selecionado:
            c.tag_raise(f"post{post.id}")

    def marcar(self, post_id, texto, cor):
        # mostra ▲/▼/novo embaixo do número por alguns segundos
        self.canvas.itemconfigure(self.cards[post_id]["mudanca"], text=texto, fill=cor)
        self.marcas[post_id] = self.marcas.get(post_id, 0) + 1
        marca = self.marcas[post_id]
        self.janela.after(2500, lambda: self.desmarcar(post_id, marca))

    def desmarcar(self, post_id, marca):
        if post_id in self.cards and self.marcas.get(post_id) == marca:
            self.canvas.itemconfigure(self.cards[post_id]["mudanca"], text="")
            if post_id not in self.saindo:
                self.canvas.itemconfigure(self.cards[post_id]["fundo"], fill="white")

    def atualizar(self, resultados, selecionado):
        topo = resultados[:TAMANHO_FEED]
        ids_topo = [r.post.id for r in topo]
        anterior = self.ordem_anterior or []
        registrar = self.ordem_anterior is not None
        self.subtitulo.configure(
            text=f"Os {TAMANHO_FEED} posts com maior pontuação entre {len(resultados)} candidatos")

        for post_id in list(self.cards):
            if post_id not in ids_topo and post_id not in self.saindo:
                # saiu do feed: fica vermelho, desce e some
                self.saindo.add(post_id)
                self.y_alvo[post_id] = self.altura_canvas + 10
                self.canvas.itemconfigure(self.cards[post_id]["fundo"], fill="#fdecea")
                if registrar:
                    self.registrar(f"{self.nomes[post_id]} saiu do feed")

        for lugar, r in enumerate(topo, start=1):
            post_id = r.post.id
            if post_id not in self.cards:
                self.criar_card(r.post, self.altura_canvas + 10)
                self.canvas.itemconfigure(self.cards[post_id]["fundo"], fill="#e3f6e8")
                self.marcar(post_id, "novo", AZUL)
                if registrar:
                    self.registrar(f"{self.nomes[post_id]} entrou no feed em #{lugar}")
            else:
                if post_id in self.saindo:
                    # voltou antes de terminar de sair
                    self.saindo.discard(post_id)
                    self.canvas.itemconfigure(self.cards[post_id]["fundo"], fill="white")
                    if registrar:
                        self.registrar(f"{self.nomes[post_id]} voltou ao feed em #{lugar}")
                if post_id in anterior and anterior.index(post_id) + 1 != lugar:
                    diferenca = anterior.index(post_id) + 1 - lugar
                    if diferenca > 0:
                        self.marcar(post_id, f"▲{diferenca}", VERDE)
                    else:
                        self.marcar(post_id, f"▼{-diferenca}", VERMELHO)
            self.y_alvo[post_id] = self.y_slot(lugar - 1)
            self.preencher_card(r, lugar, r.post is selecionado)

        if registrar and anterior and ids_topo and ids_topo[0] != anterior[0]:
            self.registrar(f"{self.nomes[ids_topo[0]]} chegou ao topo do feed")

        self.lista_fora.delete(0, "end")
        for lugar, r in enumerate(resultados[TAMANHO_FEED:], start=TAMANHO_FEED + 1):
            self.lista_fora.insert("end", f"#{lugar}   {r.post.autor}: {resumo(r.post, 32)}   "
                                          f"pontuação {br(r.pontuacao)}")
            if r.post is selecionado:
                self.lista_fora.itemconfigure("end", foreground=AZUL)

        self.ordem_anterior = ids_topo
        if not self.animando:
            self.animando = True
            self.animar()

    def animar(self):
        # cada quadro anda 25% do caminho até a posição nova
        andando = False
        for post_id in list(self.cards):
            atual, alvo = self.y_atual[post_id], self.y_alvo[post_id]
            passo = alvo - atual if abs(alvo - atual) < 1 else (alvo - atual) * 0.25
            if passo:
                self.canvas.move(f"post{post_id}", 0, passo)
                self.y_atual[post_id] = atual + passo
                andando = True
            elif post_id in self.saindo:
                self.canvas.delete(f"post{post_id}")
                for dic in (self.cards, self.y_atual, self.y_alvo):
                    del dic[post_id]
                self.saindo.discard(post_id)
        if andando:
            self.janela.after(16, self.animar)
        else:
            self.animando = False


if __name__ == "__main__":
    raiz = tk.Tk()
    PainelControle(raiz)
    raiz.mainloop()
