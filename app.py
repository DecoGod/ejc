import os
import io
import glob
import re
import pandas as pd
import streamlit as st
from PIL import Image, ImageDraw, ImageFont

# --------------------------
# Funções de crachá
# --------------------------
def criar_cracha_preview(nome_cracha, imagem_modelo, coordenadas, tamanho_fonte, fonte_path):
    img = Image.open(imagem_modelo).convert("RGBA")
    desenho = ImageDraw.Draw(img)

    x1, y1, x2, y2 = coordenadas
    centro_x, centro_y = (x1 + x2) / 2, (y1 + y2) / 2

    try:
        fonte = ImageFont.truetype(fonte_path, tamanho_fonte)
    except IOError:
        fonte = ImageFont.load_default()
        st.warning("⚠️ Fonte personalizada não encontrada. Usando padrão.")

    desenho.text((centro_x, centro_y), nome_cracha, font=fonte, fill="white", anchor="mm")
    return img


def criar_cracha(nome_cracha, imagem_modelo, nome_saida, coordenadas, tamanho_fonte, fonte_path):
    img = criar_cracha_preview(nome_cracha, imagem_modelo, coordenadas, tamanho_fonte, fonte_path)
    img.save(nome_saida)


def criar_pdf_de_crachas(diretorio_crachas, nome_pdf_saida):
    padrao_busca = os.path.join(diretorio_crachas, "cracha_*.png")
    arquivos_png = glob.glob(padrao_busca)

    if not arquivos_png:
        st.error("Nenhum arquivo PNG encontrado.")
        return None

    arquivos_png_ordenados = sorted(
        arquivos_png,
        key=lambda f: int(re.search(r'(\d+)', os.path.basename(f)).group())
    )

    img_pdf = Image.open(arquivos_png_ordenados[0]).convert('RGB')
    lista_imgs_adicionais = [Image.open(f).convert('RGB') for f in arquivos_png_ordenados[1:]]
    img_pdf.save(nome_pdf_saida, "PDF", resolution=100.0, save_all=True, append_images=lista_imgs_adicionais)

    return nome_pdf_saida


# --------------------------
# Interface Streamlit
# --------------------------
st.set_page_config(page_title="Gerador de Crachás", layout="wide")
st.title("🪪 Gerador de Crachás")

col_esq, col_dir = st.columns([1, 2])

with col_esq:
    st.header("⚙️ Configurações")

    # Upload do CSV
    csv_file = st.file_uploader("Selecione o CSV com os dados", type="csv")

    tamanho_fonte = st.number_input("Tamanho da fonte", min_value=20, max_value=200, value=80)

    # --------------------------
    # Selectbox de fontes
    # --------------------------
    pasta_fontes = "./static/"
    os.makedirs(pasta_fontes, exist_ok=True)

    fontes_disponiveis = [f for f in os.listdir(pasta_fontes) if f.lower().endswith(".ttf")]
    if fontes_disponiveis:
        nomes_exibicao = [os.path.splitext(f)[0] for f in fontes_disponiveis]
        fonte_escolhida = st.selectbox("Fonte", nomes_exibicao)
        fonte_path = os.path.join(pasta_fontes, fonte_escolhida + ".ttf")
    else:
        st.warning("⚠️ Nenhuma fonte .ttf encontrada na pasta ./static/")
        fonte_path = None

    st.subheader("Coordenadas da área do texto")
    x1 = st.number_input("x1", 0, 5000, 0)
    y1 = st.number_input("y1", 0, 5000, 1860)
    x2 = st.number_input("x2", 0, 5000, 1413)
    y2 = st.number_input("y2", 0, 5000, 1999)

    saida_path = "./crachas"
    os.makedirs(saida_path, exist_ok=True)

    modelos_dict = {}
    df = None
    nome_coluna = None
    modelo_coluna = None

    if csv_file:
        df = pd.read_csv(csv_file)
        colunas = list(df.columns)

        if len(colunas) < 2:
            st.error("❌ O CSV precisa ter pelo menos 2 colunas (Nome e Modelo).")
        else:
            nome_coluna = st.selectbox("📛 Coluna do nome", colunas)
            modelo_coluna = st.selectbox("🖼️ Coluna do modelo", [c for c in colunas if c != nome_coluna])

            modelos_unicos = df[modelo_coluna].dropna().unique()
            st.subheader("📂 Upload dos modelos de crachá")
            for modelo in modelos_unicos:
                modelos_dict[modelo] = st.file_uploader(f"Modelo '{modelo}'", type="png", key=f"modelo_{modelo}")

    gerar = st.button("🚀 Gerar Crachás")

with col_dir:
    st.header("👀 Preview")
    if modelos_dict and nome_coluna and modelo_coluna and fonte_path:
        for nome_modelo, arquivo in modelos_dict.items():
            if arquivo:
                modelo_bytes = io.BytesIO(arquivo.read())
                preview_img = criar_cracha_preview(
                    "Fulano de Tal", modelo_bytes, (x1, y1, x2, y2), tamanho_fonte, fonte_path
                )
                st.image(preview_img, caption=f"Preview do modelo '{nome_modelo}'", use_container_width=True)
                break

# --------------------------
# Geração final
# --------------------------
if gerar:
    if df is not None and modelos_dict and nome_coluna and modelo_coluna and fonte_path:
        faltando = [m for m, f in modelos_dict.items() if f is None]
        if faltando:
            st.error(f"❌ Faltam modelos para: {', '.join(faltando)}")
        else:
            modelos_imagens = {m: io.BytesIO(f.getvalue()) for m, f in modelos_dict.items()}
            for i, linha in df.iterrows():
                nome = str(linha[nome_coluna])
                modelo_valor = linha[modelo_coluna]
                modelo_bytes = modelos_imagens[modelo_valor]
                nome_arquivo = os.path.join(saida_path, f"cracha_{i+1}.png")
                criar_cracha(nome, modelo_bytes, nome_arquivo, (x1, y1, x2, y2), tamanho_fonte, fonte_path)

            pdf_final = os.path.join(saida_path, "capa_pasta.pdf")
            pdf_path = criar_pdf_de_crachas(saida_path, pdf_final)

            if pdf_path:
                with open(pdf_path, "rb") as f:
                    st.download_button("📥 Baixar PDF final", f, file_name="capa_pasta.pdf")

                st.success(f"Crachás gerados em '{saida_path}' e PDF final criado!")
    else:
        st.error("Por favor, carregue o CSV, escolha colunas, selecione fonte e envie os modelos.")
