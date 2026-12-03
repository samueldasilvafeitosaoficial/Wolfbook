#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Wolfbook Core - Modelos de Dados, Banco em Memória e Lógica de Negócios
Camada de back-end independente de interface (desacoplada do terminal).
"""

import uuid
from datetime import datetime, timedelta

# ==========================================
# 1. MODELOS DE DADOS (CLASSES)
# ==========================================

class Usuario:
    """Classe que representa um usuário do sistema (Cliente ou Admin)."""
    
    def __init__(self, nome, email, senha, is_admin=False):
        self.id = str(uuid.uuid4())[:8]
        self.nome = nome
        self.email = email
        self.senha = senha
        self.is_admin = is_admin
        self.saldo = 0.0
        self.livros_comprados = []  # Lista de IDs de livros
        self.livros_alugados = {}   # Dicionário {id_livro: data_devolucao}
        self.data_cadastro = datetime.now()

    def adicionar_saldo(self, valor):
        """Adiciona fundos à carteira do usuário."""
        if valor > 0:
            self.saldo += valor
            return True
        return False

    def debitar_saldo(self, valor):
        """Remove fundos da carteira, se houver saldo suficiente."""
        if self.saldo >= valor:
            self.saldo -= valor
            return True
        return False

    def __str__(self):
        tipo = "Administrador" if self.is_admin else "Cliente"
        return f"[{self.id}] {self.nome} ({self.email}) - {tipo} | Saldo: R$ {self.saldo:.2f}"


class Livro:
    """Classe que representa um livro disponível na loja/biblioteca."""
    
    def __init__(self, titulo, autor, genero, preco_venda, preco_aluguel, estoque_venda, estoque_aluguel):
        self.id = str(uuid.uuid4())[:8]
        self.titulo = titulo
        self.autor = autor
        self.genero = genero
        self.preco_venda = preco_venda
        self.preco_aluguel = preco_aluguel
        self.estoque_venda = estoque_venda
        self.estoque_aluguel = estoque_aluguel
        self.avaliacoes = []  # Lista de notas de 1 a 5

    def media_avaliacoes(self):
        """Calcula a nota média do livro."""
        if not self.avaliacoes:
            return 0.0
        return sum(self.avaliacoes) / len(self.avaliacoes)

    def tem_estoque_venda(self):
        return self.estoque_venda > 0

    def tem_estoque_aluguel(self):
        return self.estoque_aluguel > 0

    def decrementar_estoque_venda(self):
        if self.tem_estoque_venda():
            self.estoque_venda -= 1
            return True
        return False

    def decrementar_estoque_aluguel(self):
        if self.tem_estoque_aluguel():
            self.estoque_aluguel -= 1
            return True
        return False

    def incrementar_estoque_aluguel(self):
        self.estoque_aluguel += 1


class Transacao:
    """Registra uma operação financeira de venda ou aluguel."""
    
    def __init__(self, usuario_id, livro_id, tipo, valor):
        self.id = str(uuid.uuid4())[:12]
        self.usuario_id = usuario_id
        self.livro_id = livro_id
        self.tipo = tipo  # 'COMPRA' ou 'ALUGUEL'
        self.valor = valor
        self.data = datetime.now()

    def __str__(self):
        return f"[{self.data.strftime('%d/%m/%Y %H:%M')}] {self.tipo} - Valor: R$ {self.valor:.2f} (Usuário: {self.usuario_id} | Livro: {self.livro_id})"

class GatewayPagamento:
    """Simula uma API externa de pagamentos via Pix e Cartão de Crédito."""
    
    @staticmethod
    def gerar_payload_pix(valor):
        """Gera uma chave 'Pix Copia e Cola' simulada no padrão EMV."""
        codigo_unico = str(uuid.uuid4()).replace("-", "")[:16].upper()
        return f"00020126360014BR.GOV.BCB.PIX0114WOLFBOOK520400005303986540{valor:.2f}5802BR6304{codigo_unico}"

    @staticmethod
    def processar_cartao(numero, nome_titular, validade, cvv, valor):
        """Valida os dados básicos de um cartão de crédito fictício."""
        apenas_digitos = "".join(filter(str.isdigit, numero))
        cvv_digitos = "".join(filter(str.isdigit, cvv))
        
        if len(apenas_digitos) != 16:
            return False, "Recusado pela operadora: O número do cartão deve conter 16 dígitos."
        if len(cvv_digitos) != 3:
            return False, "Recusado pela operadora: O código CVV deve conter 3 dígitos."
        if len(nome_titular.strip()) < 3 or "/" not in validade:
            return False, "Recusado pela operadora: Dados do titular ou data de validade (MM/AA) inválidos."
        if valor <= 0:
            return False, "O valor da recarga deve ser maior que zero."
            
        return True, f"Pagamento de R$ {valor:.2f} aprovado no cartão final {apenas_digitos[-4:]}!"

# ==========================================
# 2. BANCO DE DADOS (SIMULAÇÃO EM MEMÓRIA)
# ==========================================

class BancoDeDados:
    """Simula um banco de dados usando dicionários e listas em memória."""
    
    def __init__(self):
        self.usuarios = {}    # {email: obj_usuario}
        self.livros = {}      # {id_livro: obj_livro}
        self.transacoes = []  # [obj_transacao, ...]
        self._popular_dados_iniciais()

    def _popular_dados_iniciais(self):
        """Popula o sistema com dados fictícios para testes."""
        admin = Usuario("Admin Wolf", "admin@wolfbook.com", "admin123", is_admin=True)
        self.usuarios[admin.email] = admin
        
        cliente = Usuario("João Silva", "joao@email.com", "senha123")
        cliente.adicionar_saldo(150.00)
        self.usuarios[cliente.email] = cliente

        livros_iniciais = [
            Livro("O Senhor dos Anéis", "J.R.R. Tolkien", "Fantasia", 89.90, 15.00, 10, 5),
            Livro("1984", "George Orwell", "Ficção Científica", 45.50, 8.50, 20, 10),
            Livro("Dom Quixote", "Miguel de Cervantes", "Clássico", 60.00, 10.00, 5, 2),
            Livro("O Código Da Vinci", "Dan Brown", "Suspense", 55.00, 9.90, 15, 8),
            Livro("Sapiens", "Yuval Noah Harari", "História", 75.90, 12.50, 12, 6),
            Livro("A Arte da Guerra", "Sun Tzu", "Estratégia", 25.00, 5.00, 30, 15),
            Livro("Harry Potter e a Pedra Filosofal", "J.K. Rowling", "Fantasia", 49.90, 11.00, 25, 10),
            Livro("O Pequeno Príncipe", "Antoine de Saint-Exupéry", "Infantil", 30.00, 6.00, 40, 20),
            Livro("A Culpa é das Estrelas", "John Green", "Romance", 35.50, 7.50, 18, 9),
            Livro("O Iluminado", "Stephen King", "Terror", 59.90, 14.00, 8, 4)
        ]

        livros_iniciais[0].avaliacoes = [5, 5, 4, 5]
        livros_iniciais[1].avaliacoes = [4, 5, 5]

        for livro in livros_iniciais:
            self.livros[livro.id] = livro


# ==========================================
# 3. LÓGICA DE NEGÓCIOS (SISTEMA PRINCIPAL)
# ==========================================

class SistemaWolfbook:
    """Gerencia toda a lógica principal do aplicativo."""
    
    def __init__(self):
        self.db = BancoDeDados()
        self.usuario_logado = None

    def cadastrar_usuario(self, nome, email, senha):
        if email in self.db.usuarios:
            return False, "E-mail já está cadastrado no sistema!"
        if len(senha) < 6:
            return False, "A senha deve ter pelo menos 6 caracteres."
        
        novo_usuario = Usuario(nome, email, senha)
        self.db.usuarios[email] = novo_usuario
        return True, "Cadastro realizado com sucesso! Faça login para continuar."

    def fazer_login(self, email, senha):
        usuario = self.db.usuarios.get(email)
        if usuario and usuario.senha == senha:
            self.usuario_logado = usuario
            return True, f"Bem-vindo(a) de volta, {usuario.nome}!"
        return False, "E-mail ou senha incorretos."

    def fazer_logout(self):
        self.usuario_logado = None

    def buscar_livros(self, termo):
        termo = termo.lower().strip()
        if not termo:
            return list(self.db.livros.values())
        resultados = []
        for livro in self.db.livros.values():
            if (termo in livro.titulo.lower() or 
                termo in livro.autor.lower() or 
                termo in livro.genero.lower()):
                resultados.append(livro)
        return resultados

    def comprar_livro(self, livro_id):
        if not self.usuario_logado:
            return False, "Você precisa estar logado para comprar."
        
        livro = self.db.livros.get(livro_id)
        if not livro:
            return False, "Livro não encontrado."
            
        if livro.id in self.usuario_logado.livros_comprados:
            return False, "Você já possui este livro na sua biblioteca."

        if not livro.tem_estoque_venda():
            return False, "Lamentamos, mas este livro está esgotado para venda."

        if self.usuario_logado.debitar_saldo(livro.preco_venda):
            livro.decrementar_estoque_venda()
            self.usuario_logado.livros_comprados.append(livro.id)
            
            transacao = Transacao(self.usuario_logado.id, livro.id, "COMPRA", livro.preco_venda)
            self.db.transacoes.append(transacao)
            
            return True, f"Compra do livro '{livro.titulo}' realizada com sucesso!"
        else:
            return False, f"Saldo insuficiente. O livro custa R$ {livro.preco_venda:.2f} e seu saldo é R$ {self.usuario_logado.saldo:.2f}."
    def admin_adicionar_saldo_cliente(self, email_cliente, valor):
        """Permite que apenas o Administrador credite saldo na conta de um usuário."""
        if not self.usuario_logado or not self.usuario_logado.is_admin:
            return False, "Acesso negado. Apenas administradores podem liberar saldo manualmente."
            
        cliente = self.db.usuarios.get(email_cliente)
        if not cliente:
            return False, "Usuário não encontrado."
            
        if cliente.adicionar_saldo(valor):
            return True, f"R$ {valor:.2f} adicionados com sucesso à conta de {cliente.nome}!"
        return False, "Valor inválido. Insira um valor maior que zero."

    def recarregar_via_gateway(self, metodo, valor, dados_cartao=None):
        """Processa a recarga do cliente passando pelo simulador de Pix ou Cartão."""
        if not self.usuario_logado:
            return False, "Você precisa estar logado."
        if valor <= 0:
            return False, "O valor deve ser maior que zero."

        if metodo == "PIX":
            self.usuario_logado.adicionar_saldo(valor)
            return True, f"Pagamento Pix confirmado! R$ {valor:.2f} foram creditados na sua carteira."
            
        elif metodo == "CARTAO":
            aprovado, msg = GatewayPagamento.processar_cartao(
                dados_cartao.get("numero", ""),
                dados_cartao.get("titular", ""),
                dados_cartao.get("validade", ""),
                dados_cartao.get("cvv", ""),
                valor
            )
            if aprovado:
                self.usuario_logado.adicionar_saldo(valor)
                return True, msg
            return False, msg

        return False, "Método de pagamento inválido."    


    def alugar_livro(self, livro_id, dias=7):
        if not self.usuario_logado:
            return False, "Você precisa estar logado para alugar."
            
        livro = self.db.livros.get(livro_id)
        if not livro:
            return False, "Livro não encontrado."
            
        if livro.id in self.usuario_logado.livros_alugados:
            return False, "Você já está alugando este livro. Devolva-o antes de alugar novamente."

        if not livro.tem_estoque_aluguel():
            return False, "Lamentamos, não há cópias disponíveis para aluguel no momento."

        if self.usuario_logado.debitar_saldo(livro.preco_aluguel):
            livro.decrementar_estoque_aluguel()
            
            data_devolucao = datetime.now() + timedelta(days=dias)
            self.usuario_logado.livros_alugados[livro.id] = data_devolucao
            
            transacao = Transacao(self.usuario_logado.id, livro.id, "ALUGUEL", livro.preco_aluguel)
            self.db.transacoes.append(transacao)
            
            return True, f"Aluguel de '{livro.titulo}' aprovado. Devolução até: {data_devolucao.strftime('%d/%m/%Y')}."
        else:
            return False, "Saldo insuficiente para o aluguel."

    def devolver_livro(self, livro_id, nota=None):
        if not self.usuario_logado:
            return False, "Você precisa estar logado."
            
        if livro_id not in self.usuario_logado.livros_alugados:
            return False, "Você não tem este livro alugado."

        livro = self.db.livros.get(livro_id)
        
        del self.usuario_logado.livros_alugados[livro_id]
        if livro:
            livro.incrementar_estoque_aluguel()
            if nota and 1 <= nota <= 5:
                livro.avaliacoes.append(nota)
                
        return True, "Livro devolvido com sucesso! Obrigado pela avaliação."

    def adicionar_novo_livro(self, titulo, autor, genero, preco_venda, preco_aluguel, est_venda, est_aluguel):
        if not self.usuario_logado or not self.usuario_logado.is_admin:
            return False, "Acesso negado. Apenas administradores."
            
        novo_livro = Livro(titulo, autor, genero, preco_venda, preco_aluguel, est_venda, est_aluguel)
        self.db.livros[novo_livro.id] = novo_livro
        return True, f"Livro '{titulo}' adicionado ao catálogo com sucesso! (ID: {novo_livro.id})"
