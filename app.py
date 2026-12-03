#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Wolfbook Web - Servidor Flask (Substitui a classe InterfaceTerminal)
Conecta as rotas HTTP (HTML/CSS) ao motor de regras do SistemaWolfbook.
"""
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, flash
from wolfbook_core import SistemaWolfbook
from wolfbook_core import SistemaWolfbook, GatewayPagamento


app = Flask(__name__)
app.secret_key = "chave_secreta_wolfbook_lab"

# Instância única do sistema em memória
sistema = SistemaWolfbook()


@app.context_processor
def injetar_usuario():
    """Disponibiliza o usuário logado automaticamente em todos os arquivos HTML."""
    return dict(usuario=sistema.usuario_logado, agora=datetime.now())


# ==========================================
# ROTAS PÚBLICAS E CATÁLOGO
# ==========================================

@app.route("/")
def catalogo():
    termo = request.args.get("q", "").strip()
    if termo:
        livros = sistema.buscar_livros(termo)
    else:
        livros = list(sistema.db.livros.values())
    return render_template("catalogo.html", livros=livros, termo=termo)


# ==========================================
# ROTAS DE AUTENTICAÇÃO (LOGIN E CADASTRO)
# ==========================================

@app.route("/auth", methods=["GET"])
def tela_auth():
    if sistema.usuario_logado:
        return redirect(url_for("catalogo"))
    return render_template("login.html", nome_form="", email_form="")


@app.route("/login", methods=["POST"])
def login():
    email = request.form.get("email", "").strip()
    senha = request.form.get("senha", "")
    
    sucesso, msg = sistema.fazer_login(email, senha)
    flash(msg, "sucesso" if sucesso else "erro")
    
    if sucesso:
        if sistema.usuario_logado.is_admin:
            return redirect(url_for("painel_admin"))
        return redirect(url_for("catalogo"))
    return redirect(url_for("tela_auth"))


@app.route("/cadastro", methods=["POST"])
def cadastro():
    nome = request.form.get("nome", "").strip()
    email = request.form.get("email", "").strip()
    senha = request.form.get("senha", "")
    
    sucesso, msg = sistema.cadastrar_usuario(nome, email, senha)
    flash(msg, "sucesso" if sucesso else "erro")
    
    if not sucesso:
        # Preserva o nome e o e-mail preenchidos caso o usuário erre a senha!
        return render_template("login.html", nome_form=nome, email_form=email)
        
    return redirect(url_for("tela_auth"))


@app.route("/logout")
def logout():
    sistema.fazer_logout()
    flash("Logout realizado com sucesso.", "sucesso")
    return redirect(url_for("tela_auth"))


# ==========================================
# ROTAS DO CLIENTE (LOJA, BIBLIOTECA E SALDO)
# ==========================================

@app.route("/comprar/<livro_id>", methods=["POST"])
def comprar(livro_id):
    sucesso, msg = sistema.comprar_livro(livro_id)
    flash(msg, "sucesso" if sucesso else "erro")
    return redirect(url_for("catalogo"))


@app.route("/alugar/<livro_id>", methods=["POST"])
def alugar(livro_id):
    sucesso, msg = sistema.alugar_livro(livro_id)
    flash(msg, "sucesso" if sucesso else "erro")
    return redirect(url_for("catalogo"))


@app.route("/minha-biblioteca")
def minha_biblioteca():
    if not sistema.usuario_logado or sistema.usuario_logado.is_admin:
        flash("Faça login com uma conta de cliente para acessar sua biblioteca.", "erro")
        return redirect(url_for("tela_auth"))
        
    user = sistema.usuario_logado
    livros_comprados = [
        sistema.db.livros[lid] for lid in user.livros_comprados if lid in sistema.db.livros
    ]
    
    livros_alugados = []
    for lid, data_dev in user.livros_alugados.items():
        livro = sistema.db.livros.get(lid)
        if livro:
            livros_alugados.append({
                "livro": livro,
                "data_devolucao": data_dev,
                "atrasado": datetime.now() > data_dev
            })
            
    return render_template(
        "biblioteca.html",
        comprados=livros_comprados,
        alugados=livros_alugados
    )


@app.route("/devolver/<livro_id>", methods=["POST"])
def devolver(livro_id):
    nota_str = request.form.get("nota", "").strip()
    try:
        nota = int(nota_str) if nota_str else None
    except ValueError:
        nota = None
        
    sucesso, msg = sistema.devolver_livro(livro_id, nota)
    flash(msg, "sucesso" if sucesso else "erro")
    return redirect(url_for("minha_biblioteca"))


@app.route("/checkout-saldo", methods=["POST"])
def checkout_saldo():
    """Rota que processa o pagamento simulado via Pix ou Cartão de Crédito."""
    if not sistema.usuario_logado:
        return redirect(url_for("tela_auth"))
        
    metodo = request.form.get("metodo", "")
    try:
        valor = float(request.form.get("valor", "0").replace(",", "."))
    except ValueError:
        flash("Erro: Digite um valor numérico válido.", "erro")
        return redirect(url_for("minha_biblioteca"))

    # Se o cliente escolheu Pix e ainda está gerando o QR Code
    if metodo == "GERAR_PIX":
        if valor <= 0:
            flash("Escolha um valor maior que zero para gerar o Pix.", "erro")
            return redirect(url_for("minha_biblioteca"))
        chave_pix = GatewayPagamento.gerar_payload_pix(valor)
        return render_template("pix_checkout.html", valor=valor, chave_pix=chave_pix)

    # Confirmação de Pix ou processamento de Cartão
    dados_cartao = {
        "numero": request.form.get("numero_cartao", ""),
        "titular": request.form.get("titular_cartao", ""),
        "validade": request.form.get("validade_cartao", ""),
        "cvv": request.form.get("cvv_cartao", "")
    }
    
    sucesso, msg = sistema.recarregar_via_gateway(metodo, valor, dados_cartao)
    flash(msg, "sucesso" if sucesso else "erro")
    return redirect(url_for("minha_biblioteca"))


@app.route("/admin/recarregar-saldo", methods=["POST"])
def admin_recarregar_saldo():
    """Rota exclusiva para o Administrador adicionar saldo a um cliente."""
    if not sistema.usuario_logado or not sistema.usuario_logado.is_admin:
        flash("Acesso restrito a administradores.", "erro")
        return redirect(url_for("catalogo"))
        
    email_cliente = request.form.get("email_cliente", "").strip()
    try:
        valor = float(request.form.get("valor", "0").replace(",", "."))
        sucesso, msg = sistema.admin_adicionar_saldo_cliente(email_cliente, valor)
        flash(msg, "sucesso" if sucesso else "erro")
    except ValueError:
        flash("Erro: Valor numérico inválido.", "erro")
        
    return redirect(url_for("painel_admin"))


# ==========================================
# ROTAS DO ADMINISTRADOR
# ==========================================

@app.route("/admin")
def painel_admin():
    if not sistema.usuario_logado or not sistema.usuario_logado.is_admin:
        flash("Acesso restrito a administradores.", "erro")
        return redirect(url_for("catalogo"))
        
    transacoes = list(reversed(sistema.db.transacoes))
    total_vendas = sum(t.valor for t in transacoes if t.tipo == "COMPRA")
    total_alugueis = sum(t.valor for t in transacoes if t.tipo == "ALUGUEL")
    usuarios = list(sistema.db.usuarios.values())
    
    return render_template(
        "admin.html",
        transacoes=transacoes,
        total_vendas=total_vendas,
        total_alugueis=total_alugueis,
        receita_geral=total_vendas + total_alugueis,
        usuarios=usuarios
    )


@app.route("/admin/novo-livro", methods=["POST"])
def admin_add_livro():
    if not sistema.usuario_logado or not sistema.usuario_logado.is_admin:
        return redirect(url_for("catalogo"))
        
    try:
        titulo = request.form.get("titulo", "").strip()
        autor = request.form.get("autor", "").strip()
        genero = request.form.get("genero", "").strip()
        preco_venda = float(request.form.get("preco_venda", "0").replace(",", "."))
        preco_aluguel = float(request.form.get("preco_aluguel", "0").replace(",", "."))
        est_venda = int(request.form.get("est_venda", "0"))
        est_aluguel = int(request.form.get("est_aluguel", "0"))
        
        sucesso, msg = sistema.adicionar_novo_livro(
            titulo, autor, genero, preco_venda, preco_aluguel, est_venda, est_aluguel
        )
        flash(msg, "sucesso" if sucesso else "erro")
    except ValueError:
        flash("Erro: Entradas numéricas de preço ou estoque inválidas.", "erro")
        
    return redirect(url_for("painel_admin"))


if __name__ == "__main__":
    app.run(debug=True, port=5000)
