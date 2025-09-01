import os
import io
import glob
from io import BytesIO
import re
import pandas as pd
import streamlit as st
from streamlit_drawable_canvas import st_canvas
from PIL import Image, ImageDraw, ImageFont

# --------------------------
# Funções de crachá
# --------------------------
def desenhar_campo(desenho, texto, coordenadas, tamanho_fonte, fonte_path):
    x1, y1, x2, y2 = coordenadas
    centro_x, centro_y = (x1 + x2) / 2, (y1 + y2) / 2

    try:
        fonte = ImageFont.truetype(fonte_path, tamanho_fonte)
    except IOError:
        fonte = ImageFont.load_default()

    desenho.text((centro_x, centro_y), texto, font=fonte, fill="white", anchor="mm")


def criar_cracha_preview(campos_config, imagem_modelo):
    # garante que a imagem seja aberta corretamente
    if isinstance(imagem_modelo, bytes):
        img = Image.open(BytesIO(imagem_modelo)).convert("RGBA")
    elif isinstance(imagem_modelo, BytesIO):
        img = Image.open(imagem_modelo).convert("RGBA")
    else:
        # caso seja diretamente o objeto do st.file_uploader
        img = Image.open(imagem_modelo).convert("RGBA")

    draw = ImageDraw.Draw(img)

    # desenha os campos de exemplo no preview
    for campo in campos_config:
        texto = f"{campo['coluna']} (exemplo)"
        centro_x, centro_y = campo.get("coords", (10, 10))
        
        tamanho = campo.get("tamanho", 20)
        fonte_path = campo.get("fonte_path", None)

        try:
            if fonte_path:
                fonte = ImageFont.truetype(fonte_path, tamanho)
            else:
                fonte = ImageFont.load_default()
        except:
            fonte = ImageFont.load_default()
        print(centro_x, centro_y)
        draw.text((centro_x, centro_y), texto, fill="black", font=fonte, anchor="mm")

    return img

def criar_cracha(campos_config, imagem_modelo, linha, nome_saida):
    img = criar_cracha_preview(campos_config, imagem_modelo, linha)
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

    # --------------------------
    # Selectbox de fontes
    # --------------------------
    pasta_fontes = "./static/"
    os.makedirs(pasta_fontes, exist_ok=True)

    fontes_disponiveis = [f for f in os.listdir(pasta_fontes) if f.lower().endswith(".ttf")]
    if fontes_disponiveis:
        nomes_exibicao = [os.path.splitext(f)[0] for f in fontes_disponiveis]
        fontes_dict = {nome: os.path.join(pasta_fontes, nome + ".ttf") for nome in nomes_exibicao}
    else:
        st.warning("⚠️ Nenhuma fonte .ttf encontrada na pasta ./static/")
        fontes_dict = {}

    saida_path = "./crachas"
    os.makedirs(saida_path, exist_ok=True)

    modelos_dict = {}
    df = None
    modelo_coluna = None

    campos_config = []

    if csv_file:
        df = pd.read_csv(csv_file)
        colunas = list(df.columns)

        if len(colunas) < 2:
            st.error("❌ O CSV precisa ter pelo menos 2 colunas (Nome e Modelo).")
        else:
            modelo_coluna = st.selectbox("🖼️ Coluna do modelo", colunas)

            modelos_unicos = df[modelo_coluna].dropna().unique()
            st.subheader("📂 Upload dos modelos de crachá")
            for modelo in modelos_unicos:
                modelos_dict[modelo] = st.file_uploader(f"Modelo '{modelo}'", type="png", key=f"modelo_{modelo}")

            st.subheader("➕ Configuração dos campos")
            qtd_campos = st.number_input("Quantos campos você deseja adicionar?", 1, 10, 1)
            for i in range(qtd_campos):
                st.markdown(f"### Campo {i+1}")
                coluna_escolhida = st.selectbox(f"Coluna do CSV (campo {i+1})", colunas, key=f"col_{i}")
                fonte_escolhida = st.selectbox(f"Fonte (campo {i+1})", list(fontes_dict.keys()), key=f"fonte_{i}")
                tamanho_fonte = st.number_input(f"Tamanho da fonte (campo {i+1})", 10, 200, 50, key=f"tam_{i}")

                st.write("📌 Desenhe a área para este campo no modelo")
                modelo_preview = None
                for nome_modelo, arquivo in modelos_dict.items():
                    if arquivo:  # pega o primeiro modelo válido para preview
                        modelo_preview = Image.open(io.BytesIO(arquivo.getbuffer())).convert("RGBA")
                        break
                
                st.subheader("Delimitação da área do texto")
                col1, col2, col3, col4 = st.columns(4)

                with col1:
                    x1 = st.number_input("largura", min_value=0, max_value=5000, value=0)
                with col2:
                    y1 = st.number_input("altura", min_value=0, max_value=5000, value=0)
                with col3:
                    x2 = st.number_input("x", min_value=0, max_value=5000, value=0)
                with col4:
                    y2 = st.number_input("y", min_value=0, max_value=5000, value=0)

                if True:
                    campos_config.append(
                        {
                            "coluna": coluna_escolhida,
                            "fonte_path": fontes_dict[fonte_escolhida],
                            "tamanho": tamanho_fonte,
                            "coords": (x2 + x1 / 2, y2 + y1 / 2)  # centro do campo
                        }
                    )
                else:
                    campos_config.append(
                        {
                            "coluna": coluna_escolhida,
                            "fonte_path": fontes_dict[fonte_escolhida],
                            "tamanho": tamanho_fonte,
                            "coords": (x2 + x1 / 2, y2 + y1 / 2)  # centro do campo
                        }
                    )
                
    gerar = st.button("🚀 Gerar Crachás")

with col_dir:
    st.header("👀 Preview")
    if modelos_dict and modelo_coluna and campos_config:
        for nome_modelo, arquivo in modelos_dict.items():
            if arquivo:
                modelo_bytes = io.BytesIO(arquivo.getbuffer())
                preview_img = criar_cracha_preview(campos_config, modelo_bytes)
                st.image(preview_img, caption=f"Preview do modelo '{nome_modelo}'")
                break

# --------------------------
# Geração final
# --------------------------
if gerar:
    if df is not None and modelos_dict and modelo_coluna and campos_config:
        faltando = [m for m, f in modelos_dict.items() if f is None]
        if faltando:
            st.error(f"❌ Faltam modelos para: {', '.join(faltando)}")
        else:
            modelos_imagens = {m: io.BytesIO(f.getvalue()) for m, f in modelos_dict.items()}
            for i, linha in df.iterrows():
                modelo_valor = linha[modelo_coluna]
                modelo_bytes = modelos_imagens[modelo_valor]
                nome_arquivo = os.path.join(saida_path, f"cracha_{i+1}.png")
                criar_cracha(campos_config, modelo_bytes, linha, nome_arquivo)

            pdf_final = os.path.join(saida_path, "capa_pasta.pdf")
            pdf_path = criar_pdf_de_crachas(saida_path, pdf_final)

            if pdf_path:
                with open(pdf_path, "rb") as f:
                    st.download_button("📥 Baixar PDF final", f, file_name="capa_pasta.pdf")

                st.success(f"Crachás gerados em '{saida_path}' e PDF final criado!")
    else:
        st.error("Por favor, carregue o CSV, escolha colunas, configure campos e envie os modelos.")
