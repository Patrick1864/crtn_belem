import streamlit as st
import sqlite3
import os
from datetime import datetime
import pandas as pd
from PIL import Image
import plotly.express as px

# ========================
# CONFIGURAÇÃO DA PÁGINA
# ========================
st.set_page_config(page_title="CRTN BELÉM", layout="centered")

# ========================
# ESTILO VISUAL PRETO E DOURADO ROBUSTO E RESPONSIVO
# ========================
st.markdown("""
<style>
/* FUNDO */
body, .block-container {
    background-color: #000000 !important;
    color: #FFD700 !important;
}

/* TÍTULOS E TEXTOS */
h1, h2, h3, h4, label, span, p {
    color: #FFD700 !important;
    font-weight: bold !important;
    text-shadow: 1px 1px 2px #333333;
}

/* BOTÕES */
div.stButton > button {
    background: linear-gradient(180deg, #FFD700, #d4af37) !important;
    color: #000000 !important;
    font-weight: bold !important;
    font-size: 20px !important;
    padding: 14px 20px !important;
    width: 100% !important;
    border-radius: 15px !important;
    border: none !important;
    box-shadow: 0px 4px 10px rgba(255, 215, 0, 0.3);
    transition: transform 0.2s, background 0.3s;
}
div.stButton > button:hover {
    background: linear-gradient(180deg, #FFE066, #f0c75e) !important;
    transform: scale(1.02);
}

/* INPUTS */
input, select, textarea {
    border-radius: 12px !important;
    padding: 12px !important;
    background-color: #1a1a1a !important;
    color: #FFD700 !important;
    font-size: 16px !important;
    border: 2px solid #d4af37 !important;
    width: 100% !important;
}
::placeholder {
    color: #f0c75e !important;
    font-style: italic;
}

/* CARDS RESPONSIVOS */
.card {
    background: #111111;
    border-radius: 18px;
    padding: 18px;
    margin-bottom: 15px;
    box-shadow: 0px 6px 14px rgba(255, 215, 0, 0.25);
    color: #FFD700;
    font-size: 16px;
}
</style>
""", unsafe_allow_html=True)

# ========================
# BANCO DE DADOS
# ========================
DB_FILE = "crtn_belem.db"

def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS usuarios (
                    Usuario TEXT PRIMARY KEY,
                    Senha TEXT NOT NULL,
                    Tipo TEXT NOT NULL,
                    RA INTEGER)""")
    c.execute("""CREATE TABLE IF NOT EXISTS alunos (
                    RA INTEGER PRIMARY KEY AUTOINCREMENT,
                    Nome TEXT,
                    Faixa TEXT,
                    Graus INTEGER,
                    Presencas INTEGER DEFAULT 0,
                    Faltas INTEGER DEFAULT 0,
                    Foto TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS historico (
                    ID INTEGER PRIMARY KEY AUTOINCREMENT,
                    RA INTEGER,
                    DataHora TEXT,
                    Tipo TEXT,
                    Validado INTEGER DEFAULT 0,
                    ValidadoPor TEXT,
                    FOREIGN KEY (RA) REFERENCES alunos (RA))""")
    # cadastra logins de professores
    professores = [
        ("professor", "1234", "professor", None),
        ("Hercules Pereira", "Pedro123*", "professor", None),
        ("Fernando Quirino Bernardo", "Carol123*", "professor", None),
    ]
    for usuario, senha, tipo, ra in professores:
        c.execute("SELECT * FROM usuarios WHERE Usuario=?", (usuario,))
        if not c.fetchone():
            c.execute("INSERT INTO usuarios (Usuario, Senha, Tipo, RA) VALUES (?, ?, ?, ?)", (usuario, senha, tipo, ra))
    conn.commit()
    conn.close()

def add_usuario(usuario, senha, tipo, ra=None):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("INSERT INTO usuarios (Usuario, Senha, Tipo, RA) VALUES (?, ?, ?, ?)", (usuario, senha, tipo, ra))
    conn.commit()
    conn.close()

def add_aluno(nome, faixa, graus, foto=None):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("INSERT INTO alunos (Nome, Faixa, Graus, Foto) VALUES (?, ?, ?, ?)", (nome, faixa, graus, foto))
    ra = c.lastrowid
    conn.commit()
    conn.close()
    return ra

def registrar_evento(ra, tipo, validado=0, professor=None):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    datahora = datetime.now().strftime("%d/%m/%Y %H:%M")
    c.execute("INSERT INTO historico (RA, DataHora, Tipo, Validado, ValidadoPor) VALUES (?, ?, ?, ?, ?)", (ra, datahora, tipo, validado, professor))
    if validado == 1:
        if tipo == "Presença":
            c.execute("UPDATE alunos SET Presencas = Presencas + 1 WHERE RA=?", (ra,))
        elif tipo == "Falta":
            c.execute("UPDATE alunos SET Faltas = Faltas + 1 WHERE RA=?", (ra,))
    conn.commit()
    conn.close()

def validar_evento(id_evento, professor):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT RA, Tipo FROM historico WHERE ID=?", (id_evento,))
    row = c.fetchone()
    if row:
        ra, tipo = row
        c.execute("UPDATE historico SET Validado=1, ValidadoPor=? WHERE ID=?", (professor, id_evento))
        if tipo == "Presença":
            c.execute("UPDATE alunos SET Presencas = Presencas + 1 WHERE RA=?", (ra,))
        elif tipo == "Falta":
            c.execute("UPDATE alunos SET Faltas = Faltas + 1 WHERE RA=?", (ra,))
    conn.commit()
    conn.close()

def carregar_alunos():
    conn = sqlite3.connect(DB_FILE)
    df = pd.read_sql_query("SELECT * FROM alunos", conn)
    conn.close()
    return df

def carregar_historico(ra):
    conn = sqlite3.connect(DB_FILE)
    df = pd.read_sql_query("SELECT ID, DataHora, Tipo, Validado, ValidadoPor FROM historico WHERE RA=? ORDER BY DataHora DESC", conn, params=(ra,))
    conn.close()
    return df

def carregar_todos_eventos():
    conn = sqlite3.connect(DB_FILE)
    df = pd.read_sql_query("SELECT * FROM historico ORDER BY DataHora DESC", conn)
    conn.close()
    return df

def validar_login(usuario, senha):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT Usuario, Tipo, RA FROM usuarios WHERE Usuario=? AND Senha=?", (usuario, senha))
    result = c.fetchone()
    conn.close()
    return result

def excluir_aluno(ra):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("DELETE FROM usuarios WHERE RA=?", (ra,))
    c.execute("DELETE FROM alunos WHERE RA=?", (ra,))
    c.execute("DELETE FROM historico WHERE RA=?", (ra,))
    conn.commit()
    conn.close()

# inicializa banco
init_db()

# ========================
# CABEÇALHO
# ========================
col1, col2 = st.columns([1, 4])
with col1:
    try:
        st.image(os.path.join(os.getcwd(), "logo_crtn.jpeg"), width=100)
    except:
        st.markdown("<h2 style='color:#FFD700;'>CRTN</h2>", unsafe_allow_html=True)
with col2:
    st.markdown("""
        <div style='padding:15px; background:#000000; color:#FFD700; font-size:26px; font-weight:bold; 
                    border-radius:10px; text-align:center; box-shadow:0px 4px 12px rgba(255, 215, 0, 0.3);'>
            CRTN BELÉM - SISTEMA DE PRESENÇA
        </div>
    """, unsafe_allow_html=True)
st.write("")

# ========================
# LOGIN / CADASTRO
# ========================
if "usuario" not in st.session_state:
    st.session_state.usuario = None
    st.session_state.tipo = None
    st.session_state.ra = None

perfil = st.sidebar.radio("Quem está acessando?", ["Aluno", "Professor"])

if st.session_state.usuario is None:
    if perfil == "Aluno":
        acao = st.radio("Você já possui login?", ["Login", "Criar Conta"])
        if acao == "Login":
            usuario = st.text_input("Usuário")
            senha = st.text_input("Senha", type="password")
            if st.button("Entrar"):
                result = validar_login(usuario, senha)
                if result and result[1] == "aluno":
                    st.session_state.usuario, st.session_state.tipo, st.session_state.ra = result
                    st.success(f"Bem-vindo {usuario}!")
                else:
                    st.error("Login inválido ou não é aluno.")
        else:
            st.subheader("🥋 Criar Conta de Aluno")
            usuario = st.text_input("Usuário (login)")
            senha = st.text_input("Senha", type="password")
            nome = st.text_input("Nome completo")
            faixa = st.selectbox("Faixa", ["Branca", "Cinza", "Cinza/Laranja", "Cinza/Amarela",
                                           "Laranja", "Amarela", "Verde", "Azul", "Roxa", "Marrom", "Preta"])
            graus = st.slider("Grau", 0, 4, 0)
            foto_file = st.file_uploader("Foto do aluno", type=["jpg","jpeg","png"])
            if st.button("Cadastrar"):
                if usuario.strip()=="" or senha.strip()=="" or nome.strip()=="":
                    st.error("Preencha todos os campos.")
                else:
                    foto_path = None
                    if foto_file:
                        foto_path = os.path.join("fotos", f"{usuario}.jpg")
                        os.makedirs("fotos", exist_ok=True)
                        Image.open(foto_file).save(foto_path)
                    ra = add_aluno(nome, faixa, graus, foto_path)
                    add_usuario(usuario, senha, "aluno", ra)
                    st.success("Conta criada com sucesso! Faça login.")
    else:
        st.subheader("🥋 Login do Professor")
        usuario = st.text_input("Usuário")
        senha = st.text_input("Senha", type="password")
        if st.button("Entrar"):
            result = validar_login(usuario, senha)
            if result and result[1] == "professor":
                st.session_state.usuario, st.session_state.tipo, st.session_state.ra = result
                st.success(f"Bem-vindo {usuario}!")
            else:
                st.error("Login inválido ou não é professor.")
    st.stop()

# ========================
# ÁREA DO ALUNO
# ========================
if st.session_state.tipo == "aluno":
    st.subheader(f"📌 Área do Aluno - {st.session_state.usuario}")
    if st.button("Solicitar Presença"):
        registrar_evento(st.session_state.ra, "Presença", validado=0)
        st.success("Sua presença foi registrada e aguarda validação do professor.")
    df = carregar_alunos()
    dados = df[df["RA"] == st.session_state.ra].iloc[0]
    foto = dados["Foto"]
    if foto and os.path.exists(foto):
        st.image(foto, width=150)
    presencas, faltas = dados["Presencas"], dados["Faltas"]
    total = presencas+faltas
    pct = round(presencas/total*100,1) if total>0 else 0
    st.markdown(f"<div class='card'>🎖️ <b>Faixa:</b> {dados['Faixa']} | <b>Graus:</b> {dados['Graus']}<br>✅ Presenças: {presencas} | ❌ Faltas: {faltas}<br>📊 Aproveitamento: {pct}%</div>", unsafe_allow_html=True)
    st.markdown("### 📅 Histórico")
    hist = carregar_historico(st.session_state.ra)
    filtro = st.selectbox("Filtrar por tipo", ["Todos","Presença","Falta","Competição","Seminário","Graduação"])
    if filtro!="Todos":
        hist = hist[hist["Tipo"]==filtro]
    st.dataframe(hist)

# ========================
# ÁREA DO PROFESSOR
# ========================
if st.session_state.tipo == "professor":
    st.subheader("🛡️ Painel do Professor")
    df = carregar_alunos()

    # mostrar cards de alunos
    for _, row in df.iterrows():
        col1, col2 = st.columns([1,3])
        with col1:
            if row["Foto"] and os.path.exists(row["Foto"]):
                st.image(row["Foto"], width=100)
        with col2:
            st.markdown(f"<div class='card'><b>{row['Nome']}</b><br>Faixa: {row['Faixa']} | Graus: {row['Graus']}<br>Presenças: {row['Presencas']} | Faltas: {row['Faltas']}</div>", unsafe_allow_html=True)

    st.markdown("### ✅ Validação de Presenças")
    eventos = carregar_todos_eventos()
    pendentes = eventos[eventos["Validado"]==0]
    if not pendentes.empty:
        if st.button("Validar todos"):
            for id_evento in pendentes["ID"]:
                validar_evento(id_evento, st.session_state.usuario)
            st.success("Todos validados!")
        for _, ev in pendentes.iterrows():
            ra = ev["RA"]
            aluno_nome = df[df["RA"]==ra]["Nome"].values[0]
            if st.button(f"Validar {ev['Tipo']} - {aluno_nome} ({ev['DataHora']})", key=ev["ID"]):
                validar_evento(ev["ID"], st.session_state.usuario)
                st.success(f"{ev['Tipo']} de {aluno_nome} validada!")

    st.markdown("### ❌ Excluir Aluno")
    nomes = df["Nome"].tolist()
    escolha = st.selectbox("Selecione um aluno", [""]+nomes)
    if escolha:
        ra = df[df["Nome"]==escolha]["RA"].values[0]
        if st.button(f"Excluir {escolha}"):
            excluir_aluno(ra)
            st.warning(f"Aluno {escolha} excluído.")

    st.markdown("### 📊 Estatísticas")
    if not df.empty:
        ranking = df.sort_values("Presencas", ascending=False)
        fig = px.bar(ranking, x="Nome", y="Presencas", title="Ranking de Presença")
        st.plotly_chart(fig)
