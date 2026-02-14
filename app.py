from fastapi import FastAPI, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
import replicate
import tempfile
import base64
from pydantic import BaseModel
import requests
import re
import json
import os


app = FastAPI()

# Configura CORS para frontend GitHub Pages
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Inicializa o cliente Replicate
client = replicate.Client(
    api_token=os.getenv("REPLICATE_API_TOKEN")
)

class Link(BaseModel):
    url: str

class PromptConfig(BaseModel):
    ia_decide: bool
    pessoas: str
    objetos: str
    ambiente: str
    estilo: str

@app.post("/teste")
def teste():
    return "Acessando a API"

@app.post("/extract")
def extract(data: Link):

    print(f"O link recebido foi ${data.url}." )

    # # resolve redirect do link afiliado
    # r = requests.get(
    #     data.url,
    #     allow_redirects=True,
    #     headers={"User-Agent": "Mozilla/5.0"}
    # )

    # final_url = r.url
    # print("URL FINAL:", final_url)

    # # extrai shopid e itemid
    # match = re.search(r"-i\.(\d+)\.(\d+)", final_url)

    # # formato /product/shopid/itemid
    # if not match:
    #     match = re.search(r"/product/(\d+)/(\d+)", final_url)

    # # formato novo /opaanlp/shopid/itemid  ← SEU CASO
    # if not match:
    #     match = re.search(r"/opaanlp/(\d+)/(\d+)", final_url)

    # if not match:
    #     return {"error": "Formato Shopee não reconhecido"}

    # shopid = match.group(1)
    # itemid = match.group(2)

    # api = f"https://shopee.com.br/api/v4/item/get?shopid={shopid}&itemid={itemid}"

    # headers = {
    # "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
    # "Accept": "application/json",
    # "Referer": "https://shopee.com.br/",
    # "Origin": "https://shopee.com.br",
    # "Accept-Language": "pt-BR,pt;q=0.9"
    # }

    # resp = requests.get(api, headers=headers, timeout=15)

    # try:
    #     product = resp.json()
    # except:
    #     return {"error": "Shopee retornou HTML / bloqueio"}
    
    # print("RESPOSTA SHOPEE:", product)
    # hashes = product["data"]["item"]["images"]

    # images = [f"https://cf.shopee.com.br/file/{h}" for h in hashes]

    # return {
    #     "shopid": shopid,
    #     "itemid": itemid,
    #     "images": images
    # }

    return {
        "shopid": "555444333",
        "itemid": "111222333",
        "images": ["https://picsum.photos/800/800?random=10"]
    }
   
@app.post("/humanizar")
async def humanizar(
    file: UploadFile = File(...),
    num_images: int = Form(2),
    prompt: str = Form(...)
):
    prompt = json.loads(prompt)
    config = PromptConfig(**prompt)
    
    # Salva imagem temporária
    with tempfile.NamedTemporaryFile(delete=False, suffix=".png") as tmp:
        tmp.write(await file.read())
        img_path = tmp.name

    # Configura input para Replicate

    prompt1 = build_prompt(config)

    prompt2 = """ Crie uma imagem humanizada e bonita, utilizando a imagem de entrada,
                colocando plantas e objetos contextualizando com a utilização do produto e coloque o 
                fundo como algum cômodo da casa. """
    
    input_data={
        "prompt": prompt1 ,
        "input_images": [open(img_path, "rb")],
        "quality": "low",
        "background": "auto",
        "moderation": "auto",
        "aspect_ratio": "1:1",
        "output_format": "png",
        "input_fidelity": "high",
        "number_of_images": num_images,
        "output_compression": 90
    }
   
    output = client.run(
        "openai/gpt-image-1.5",
        input=input_data
    )

    # Converte cada imagem para base64
    images_base64 = []
    for item in output:
        img_bytes = item.read()
        img_b64 = base64.b64encode(img_bytes).decode("utf-8")
        images_base64.append(f"data:image/png;base64,{img_b64}")

    return {"images": images_base64}


# Geração do prompt
def build_prompt(config):

    ", preferencialmente com elementos naturais (como plantas)."
    # Parte de pessoas
    prompt_ia_decide_pessoas = (
            "Se o produto se beneficiar de interação humana, e humanos forem relevantes "
            "para contextualização, você pode incluir uma pessoa com idade compatível, "
            "aparência natural e postura realista, utilizando o produto exatamente como "
            "seria usado na vida real."
        )
    prompt_ia_decide_objetos = ("O cenário deve conter elementos naturais, objetos ou utensílios pertinentes ao contexto de utilização do produto.")
    prompt_ia_decide_ambiente = ("A imagem deve ser construída em algum cômodo da casa, de acordo com a utilização do produto.")
    prompt_ia_decide_estilo = ("A imagem deve ser construída com um estilo visivelmente agradável e moderno, visando sempre ressaltar as características e qualidades do produto.")

    if config.ia_decide :
        pessoas = prompt_ia_decide_pessoas
        objetos = prompt_ia_decide_objetos
        ambiente = prompt_ia_decide_ambiente
        estilo = prompt_ia_decide_estilo
    else:
        if config.pessoas == "sem pessoas":
            pessoas = "Não inclua humanos."

        elif config.pessoas == "ia decide":
            pessoas = prompt_ia_decide_pessoas

        else:
            pessoas = (
                f"Você deve incluir {config.pessoas} com aparência natural e postura realista, "
                "utilizando o produto exatamente como seria usado na vida real."
            )

        if config.objetos == "sem objetos":
            objetos = "Não inclua objetos ou utensílios."
        elif config.objetos == "ia decide":
            objetos = prompt_ia_decide_objetos
        else:
            objetos = f"Inclua {config.objetos} contextualizando com a utilização do produto."

        if config.ambiente == "sem ambiente":
            ambiente = "A imagem deve ser construída fora de qualquer ambiente residencial ou profissional."
        if config.ambiente == "ia decide":
            ambiente = prompt_ia_decide_ambiente
        else:
            ambiente = f"O ambiente deve ser {config.ambiente}."

        if config.estilo == "sem estilo":
            estilo = "A imagem deve ser construída sem estilo."
        if config.estilo == "ia decide":
            estilo = prompt_ia_decide_estilo
        else:
            estilo = f"O estilo deve ser {config.estilo}."


    prompt_principal = f"""
        Você é um fotógrafo profissional de produtos comerciais e diretor criativo.
        Primeiro, analise cuidadosamente a imagem de entrada e identifique o produto principal em foco.

        Em seguida:
        Determine o propósito real do produto e sua aplicação no mundo real.
        Crie uma cena realista que demonstre claramente o uso correto do produto.

        Apresente o produto em um ambiente limpo, moderno e visualmente agradável que valorize sua função.
        O ambiente deve transmitir um estilo de vida saudável, organizado e bem planejado, iluminação equilibrada e objetos coerentes com o contexto.

        Regras obrigatórias:
        O produto original deve permanecer visualmente idêntico (forma, cores, proporções e detalhes).
        Respeitar sempre os ângulos reais de uso do produto de acordo com os lados e faces (não mostrar posições impossíveis ou irreais).
        Não redesenhe o produto.
        Não altere logos, rótulos ou estrutura.
        Não modifique textura ou identidade visual do produto.
        Apenas ajuste cenário, iluminação, enquadramento, profundidade de campo, contexto e o ângulo de utilização do produto necessário para contextualizar a imagem.
        A imagem final deve representar claramente um cenário real de uso ou lifestyle.
        
        Possíveis contextos:
        uso doméstico
        uso profissional
        ambiente externo
        close-up de detalhes
        cena lifestyle

        Estilo visual:
        fotografia ultra realista
        iluminação profissional de estúdio/comercial
        profundidade de campo rasa (bokeh natural)
        sombras suaves
        cores naturais
        tons de pele realistas
        qualidade 4K
        composição cinematográfica
        aparência de fotografia publicitária premium

        Restrições finais:
        Não adicionar textos, gráficos ou marcas d’água.
        Evitar aparência artificial ou estilo ilustrado.
        Priorizar realismo extremo e apelo de marketing profissional.
        {pessoas}
        {objetos}
        {ambiente}
        {estilo}
        """


    return prompt_principal
