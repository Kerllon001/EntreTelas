[app.py](https://github.com/user-attachments/files/35840598/app.py)
"""Interface HTTP local do EntreTelas. Execute com python app.py."""

import argparse
import base64
import binascii
import io
import json
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from src.visao import AREA_MINIMA_PADRAO, LIMIAR_PADRAO, MAX_BYTES, abrir_imagem, analisar


RAIZ = Path(__file__).resolve().parent
LIMITE_REQUISICAO = 2 * ((MAX_BYTES + 2) // 3 * 4) + 2048
ARQUIVOS = {
    "/": ("interface/index.html", "text/html; charset=utf-8"),
    "/estilo.css": ("interface/estilo.css", "text/css; charset=utf-8"),
    "/controles.js": ("interface/controles.js", "application/javascript; charset=utf-8"),
}


def imagem_enviada(dados, chave):
    """Converte um campo Base64 em imagem validada pelo núcleo de visão."""
    codificada = dados.get(chave)
    if not isinstance(codificada, str) or not codificada:
        raise ValueError("Selecione as duas imagens antes de analisar.")
    if len(codificada) > ((MAX_BYTES + 2) // 3) * 4:
        raise ValueError("Cada arquivo pode ter até 32 MiB.")
    try:
        bruta = base64.b64decode(codificada, validate=True)
    except (binascii.Error, ValueError) as erro:
        raise ValueError("O conteúdo da imagem é inválido.") from erro
    if len(bruta) > MAX_BYTES:
        raise ValueError("Cada arquivo pode ter até 32 MiB.")
    return abrir_imagem(io.BytesIO(bruta))


def png_base64(imagem):
    arquivo = io.BytesIO()
    imagem.save(arquivo, format="PNG")
    return "data:image/png;base64," + base64.b64encode(arquivo.getvalue()).decode("ascii")


class Interface(BaseHTTPRequestHandler):
    def enviar(self, status, tipo, conteudo):
        self.send_response(status)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(conteudo)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(conteudo)

    def json(self, status, dados):
        self.enviar(status, "application/json; charset=utf-8", json.dumps(dados).encode("utf-8"))

    def do_GET(self):
        rota = urlsplit(self.path).path
        if rota not in ARQUIVOS:
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        caminho, tipo = ARQUIVOS[rota]
        try:
            conteudo = (RAIZ / caminho).read_bytes()
        except OSError:
            self.json(HTTPStatus.NOT_FOUND, {"erro": "O arquivo não foi encontrado na pasta do projeto."})
            return
        self.enviar(HTTPStatus.OK, tipo, conteudo)

    def do_POST(self):
        if urlsplit(self.path).path != "/api/analisar":
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        if self.headers.get_content_type() != "application/json":
            self.json(HTTPStatus.UNSUPPORTED_MEDIA_TYPE, {"erro": "Envie a análise em formato JSON."})
            return
        try:
            tamanho = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            tamanho = 0
        if not 0 < tamanho <= LIMITE_REQUISICAO:
            self.json(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, {"erro": "Requisição vazia ou acima do limite de envio."})
            return
        try:
            dados = json.loads(self.rfile.read(tamanho))
            if not isinstance(dados, dict):
                raise ValueError("Envie duas imagens e os parâmetros da análise.")
            referencia = imagem_enviada(dados, "referencia")
            atual = imagem_enviada(dados, "atual")
            resultado = analisar(referencia, atual, dados.get("limiar", LIMIAR_PADRAO), dados.get("area_minima", AREA_MINIMA_PADRAO))
        except (UnicodeError, json.JSONDecodeError):
            self.json(HTTPStatus.BAD_REQUEST, {"erro": "O corpo da requisição contém dados inválidos."})
            return
        except ValueError as erro:
            self.json(HTTPStatus.UNPROCESSABLE_ENTITY, {"erro": str(erro)})
            return

        self.json(HTTPStatus.OK, {
            "largura": referencia.width,
            "altura": referencia.height,
            "caixas": [list(map(int, caixa)) for caixa in resultado.caixas],
            "pixels_alterados": int(resultado.pixels_alterados),
            "tempo_ms": float(resultado.tempo_ms),
            "anotada": png_base64(resultado.anotada),
            "mascara": png_base64(resultado.mascara),
        })


def main():
    parser = argparse.ArgumentParser(description="Inicia o EntreTelas neste computador.")
    parser.add_argument("--porta", type=int, default=8765, help="porta HTTP local (padrão 8765)")
    parser.add_argument("--abrir", action="store_true", help="abrir o endereço no navegador padrão")
    argumentos = parser.parse_args()
    if not 1 <= argumentos.porta <= 65535:
        parser.error("escolha uma porta entre 1 e 65535")
    try:
        servidor = ThreadingHTTPServer(("127.0.0.1", argumentos.porta), Interface)
    except OSError as erro:
        parser.exit(1, f"Não foi possível abrir a porta {argumentos.porta}. Tente outra com --porta.\n{erro}\n")
    with servidor:
        endereco = f"http://127.0.0.1:{argumentos.porta}"
        print(f"Abra {endereco} no navegador. Encerre com Ctrl+C.", flush=True)
        if argumentos.abrir:
            webbrowser.open(endereco)
        try:
            servidor.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
