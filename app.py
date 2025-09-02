import os
import io
import glob
from io import BytesIO
import re
import pandas as pd
import streamlit as st
from streamlit_drawable_canvas import st_canvas
import math
from PIL import Image, ImageDraw, ImageFont

# --------------------------
# Funções de crachá
# --------------------------

def converter_string(texto, tipo="title"):
    """
    Converte uma string baseado no tipo especificado.
    
    Tipos:
    - "MAIÚSCULO": tudo maiúsculo
    - "minúsculo": tudo minúsculo
    - "Formato De Título": primeira letra de cada palavra maiúscula
    - "Inicial maiúscula": primeira letra da string maiúscula
    - "Nome": estilo nome próprio (capitular nomes, manter preposições em minúscula)
    """

    if tipo == "MAIÚSCULO":
        return texto.upper()
    elif tipo == "minúsculo":
        return texto.lower()
    elif tipo == "Formato De Título":
        return texto.title()
    elif tipo == "Inicial maiúscula":
        return texto.capitalize()
    elif tipo == "Nome":
        # palavras que devem permanecer em minúscula
        ignorar = {"de", "da", "do", "dos", "das", "e"}
        palavras = texto.split()
        resultado = []
        for i, palavra in enumerate(palavras):
            if i == 0 or palavra.lower() not in ignorar:
                resultado.append(palavra.capitalize())
            else:
                resultado.append(palavra.lower())
        return " ".join(resultado)
    else:
        raise ValueError(f"Tipo '{tipo}' não reconhecido. Use upper, lower, title, capitalize ou nome.")

def ajustar_tamanho_texto(texto, box_width, font_path, font_size, margem_percentual=5):
    """
    Retorna o novo tamanho da fonte ajustado para que o texto caiba na largura da caixa,
    respeitando a margem percentual definida.
    """
    largura_util = box_width * (1 - 2 * margem_percentual / 100)

    while font_size > 1:
        fonte = ImageFont.truetype(font_path, font_size)
        bbox = fonte.getbbox(texto)
        text_width = bbox[2] - bbox[0]

        if text_width <= largura_util:
            break  # já cabe, pode parar

        font_size -= 1

    return font_size

def criar_cracha_preview(campos_config, imagem_modelo, valor = None):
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
        larguraCampo, alturaCampo, xCampo, yCampo, larguraImg = campo.get("coords", (10, 10, 100, 50, 100))
        
        tamanho = campo.get("tamanho", 20)
        fonte_path = campo.get("fonte_path", None)
        case = campo.get("case", "title")
        cor = campo.get("cor", "#000000")

        x1 = converter_para_px(larguraCampo, unidade, larguraImg, img.width)
        y1 = converter_para_px(alturaCampo, unidade, larguraImg, img.height)
        x2 = converter_para_px(xCampo, unidade, larguraImg, img.width)
        y2 = converter_para_px(yCampo, unidade, larguraImg, img.width)

        texto = "Exemplo de Texto"
        if valor is not None:
            texto = valor[campo['coluna']]
        texto = converter_string(texto, case)
        
        tamanho = ajustar_tamanho_texto(texto, x1, fonte_path, tamanho)

        try:
            if fonte_path:
                fonte = ImageFont.truetype(fonte_path, tamanho)
            else:
                fonte = ImageFont.load_default()
        except:
            fonte = ImageFont.load_default()
        
        # ajusta o tamanho da fonte para caber na largura do campo
        
        draw.text((x2 + x1 / 2, y2 + y1 / 2), texto, fill=cor, font=fonte, anchor="mm")

    return img

def criar_cracha(campos_config, imagem_modelo, linha, nome_saida):
    img = criar_cracha_preview(campos_config, imagem_modelo, linha)
    img.save(nome_saida)


def criar_pdf_de_crachas(diretorio_crachas, nome_pdf_saida, crachas_por_pagina=8, dpi=300):

    A4_largura = int(8.27 * dpi)
    A4_altura  = int(11.69 * dpi)

    padrao_busca = os.path.join(diretorio_crachas, "cracha_*.png")
    arquivos_png = glob.glob(padrao_busca)

    if not arquivos_png:
        st.error("Nenhum arquivo PNG encontrado.")
        return None

    arquivos_png_ordenados = sorted(
        arquivos_png,
        key=lambda f: int(re.search(r'(\d+)', os.path.basename(f)).group())
    )

    imagens = [Image.open(f).convert('RGB') for f in arquivos_png_ordenados]

    colunas = math.ceil(math.sqrt(crachas_por_pagina))
    linhas = math.ceil(crachas_por_pagina / colunas)

    espacamento = 20  # espaço apenas entre os crachás
    # calcula largura e altura de cada crachá considerando apenas os espaços internos
    cracha_largura = (A4_largura - (colunas-1)*espacamento) // colunas
    cracha_altura  = (A4_altura  - (linhas-1)*espacamento) // linhas

    paginas = []

    for i in range(0, len(imagens), crachas_por_pagina):
        pagina = Image.new("RGB", (A4_largura, A4_altura), color="white")
        subset = imagens[i:i+crachas_por_pagina]

        for idx, img in enumerate(subset):
            linha = idx // colunas
            coluna = idx % colunas

            # Redimensiona mantendo proporção
            proporcao = min(cracha_largura / img.width, cracha_altura / img.height)
            nova_largura = int(img.width * proporcao)
            nova_altura  = int(img.height * proporcao)
            img_resized = img.resize((nova_largura, nova_altura))

            # Posição do crachá, centralizando dentro da célula
            x = coluna * (cracha_largura + espacamento) + (cracha_largura - nova_largura) // 2
            y = linha * (cracha_altura + espacamento) + (cracha_altura - nova_altura) // 2

            pagina.paste(img_resized, (x, y))

        paginas.append(pagina)

    paginas[0].save(nome_pdf_saida, save_all=True, append_images=paginas[1:])

    # Apaga os crachás individuais
    for arquivo in arquivos_png_ordenados:
        os.remove(arquivo)
        
    return nome_pdf_saida




def converter_para_px(valor, unidade_valor, ref_val, ref_px):
    """
    Converte um valor para pixels (px) usando a proporção baseada na unidade da referência.

    :param valor: valor a converter
    :param unidade_valor: unidade do valor ('px', 'cm', 'mm', 'in')
    :param ref_val: valor da largura da imagem na unidade de unidade_valor
    :param ref_px: valor em pixels largura da imagem 
    :return: valor convertido em pixels
    """
    # Calcula taxa em px/unidade da referência
    if unidade_valor.lower() == "px":
        taxa = ref_px / ref_val
    elif unidade_valor.lower() == "cm":
        taxa = ref_px / ref_val
    elif unidade_valor.lower() == "mm":
        taxa = ref_px / (ref_val / 10)  # mm → cm
    elif unidade_valor.lower() == "in":
        taxa = ref_px / (ref_val * 2.54)  # in → cm
    else:
        raise ValueError("Unidade de referência inválida! Use 'px', 'cm', 'mm' ou 'in'.")

    # Converte o valor para pixels
    if unidade_valor.lower() == "px":
        return valor
    elif unidade_valor.lower() == "cm":
        return valor * taxa
    elif unidade_valor.lower() == "mm":
        return (valor / 10) * taxa
    elif unidade_valor.lower() == "in":
        return valor * 2.54 * taxa
    else:
        raise ValueError("Unidade do valor inválida! Use 'px', 'cm', 'mm' ou 'in'.")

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

    # Upload de múltiplas fontes
    arquivos_fontes = st.file_uploader("Envie fontes personalizadas (.ttf)", type=["ttf"], accept_multiple_files=True)
    if arquivos_fontes:
        for arquivo_fonte in arquivos_fontes:
            caminho_fonte = os.path.join(pasta_fontes, arquivo_fonte.name)
            with open(caminho_fonte, "wb") as f:
                f.write(arquivo_fonte.getbuffer())
        st.success(f"{len(arquivos_fontes)} fonte(s) adicionada(s) com sucesso!")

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

        if len(colunas) < 1:
            st.error("❌ O CSV precisa ter pelo menos uma coluna.")
        else:
            if "mais_modelos" not in st.session_state:
                st.session_state.mais_modelos = False

            st.session_state.mais_modelos = st.checkbox("Possui mais de um modelo de crachá?", value=st.session_state.mais_modelos)
            st.info("ℹ️ Selecione a coluna que define o modelo do crachá para cada pessoa.")
            
            if st.session_state.mais_modelos:
                modelo_coluna = st.selectbox("🖼️ Coluna do modelo", colunas)
                modelos_unicos = df[modelo_coluna].dropna().unique()

            if "items_por_pagina" not in st.session_state:
                st.session_state.items_por_pagina = 1
            st.session_state.items_por_pagina = st.number_input("Crachás por página no PDF final", min_value=1, max_value=20, value=1, step=1)

            with st.expander("📂 Upload dos modelos de crachá"):
                if not st.session_state.mais_modelos:
                    modelos_dict["unico"] = st.file_uploader("Modelo único", type=["png", "jpg", "jpeg"], key="modelo_unico")
                else:
                    for modelo in modelos_unicos:
                        modelos_dict[modelo] = st.file_uploader(f"Modelo '{modelo}'", type=["png", "jpg", "jpeg"], key=f"modelo_{modelo}")

            unidade = st.selectbox("Unidade de medida do arquivo", ["px", "cm", "mm", "in"], key=f"un_1")

            col1, col2 = st.columns(2)
            with col1:
                xprop = st.number_input("Largura do modelo", min_value=1.0, max_value=5000.0, value=10.0, key=f"xprop_1")
            with col2:
                yprop = st.number_input("Altura do modelo", min_value=1.0, max_value=5000.0, value=10.0, key=f"yprop_2")
            
            with st.expander("➕ Configuração dos campos"):
                qtd_campos = st.number_input("Quantos campos você deseja adicionar?", 1, 10, 1)
                for i in range(qtd_campos):
                    st.markdown(f"### Campo {i+1}")
                    coluna_escolhida = st.selectbox(f"Coluna do CSV (campo {i+1})", colunas, key=f"col_{i}")
                    fonte_escolhida = st.selectbox(f"Fonte (campo {i+1})", list(fontes_dict.keys()), key=f"fonte_{i}")
                    tamanho_fonte = st.number_input(f"Tamanho da fonte (campo {i+1})", 10, 200, 50, key=f"tam_{i}")
                    cor = st.color_picker("Cor da fonte", "#fcfcfc", key=f"corFonte_{i}")  # valor padrão em HEX
                    caseCampo = st.selectbox("Formato do texto", ["MAIÚSCULO", "minúsculo", "Formato De Título", "Nome", "Inicial maiúscula"], key=f"case_campo{i}")


                    st.write("📌 Desenhe a área para este campo no modelo")
                    modelo_preview = None
                    for nome_modelo, arquivo in modelos_dict.items():
                        if arquivo:  # pega o primeiro modelo válido para preview
                            modelo_preview = Image.open(io.BytesIO(arquivo.getbuffer())).convert("RGBA")
                            break
                    
                    st.subheader("Delimitação da área do texto")

                    col1, col2, col3, col4 = st.columns(4)

                    with col1:
                        larguraCampo = st.number_input("largura",min_value=1.0, max_value=5000.0, value=1.0, key=f"largura_campo_{i}")
                    with col2:
                        alturaCampo = st.number_input("altura", min_value=1.0, max_value=5000.0, value=1.0, key=f"altura_campo_{i}")
                    with col3:
                        xInicialCampo = st.number_input("x", min_value=0.0, max_value=5000.0, value=0.0, key=f"x_inicial_campo_{i}")
                    with col4:
                        yInicialCampo = st.number_input("y", min_value=.0, max_value=5000.0, value=0.0, key=f"y_inicial_campo_{i}")

                    campos_config.append(
                        {
                            "coluna": coluna_escolhida,
                            "fonte_path": fontes_dict[fonte_escolhida],
                            "tamanho": tamanho_fonte,
                            "coords": (larguraCampo, alturaCampo, xInicialCampo, yInicialCampo, xprop), # centro do campo
                            "case": caseCampo,
                            "cor": cor
                        }
                    )
                    
    gerar = st.button("🚀 Gerar Crachás")

with col_dir:
    st.header("👀 Preview")
    if modelos_dict and campos_config:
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
    if df is not None and modelos_dict and campos_config:
        faltando = [m for m, f in modelos_dict.items() if f is None]
        if faltando:
            st.error(f"❌ Faltam modelos para: {', '.join(faltando)}")
        else:
            modelos_imagens = {m: io.BytesIO(f.getvalue()) for m, f in modelos_dict.items()}
            for i, linha in df.iterrows():
                if st.session_state.mais_modelos:
                    modelo_valor = linha[modelo_coluna]
                    modelo_bytes = modelos_imagens[modelo_valor]
                    nome_arquivo = os.path.join(saida_path, f"cracha_{i+1}.png")
                    criar_cracha(campos_config, modelo_bytes, linha, nome_arquivo)
                else:
                    modelo_bytes = list(modelos_imagens.values())[0]
                    nome_arquivo = os.path.join(saida_path, f"cracha_{i+1}.png")
                    criar_cracha(campos_config, modelo_bytes, linha, nome_arquivo)

            pdf_final = os.path.join(saida_path, "capa_pasta.pdf")

            pdf_path = criar_pdf_de_crachas(saida_path, pdf_final, st.session_state.items_por_pagina)

            if pdf_path:
                with open(pdf_path, "rb") as f:
                    st.download_button("📥 Baixar PDF final", f, file_name="capa_pasta.pdf")

                st.success(f"Crachás gerados em '{saida_path}' e PDF final criado!")
    else:
        st.error("Por favor, carregue o CSV, escolha colunas, configure campos e envie os modelos.")
