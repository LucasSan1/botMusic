import glob
import os
import re
import shutil
import subprocess
import uuid
import logging

from yt_dlp import YoutubeDL
from yt_dlp.utils import DownloadError
from yt_dlp.version import __version__ as YTDLP_VERSAO

from services.terminal import log


RUNTIMES_JS = {"deno": {}, "node": {}}

ANSI = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")


def limparAnsi(texto):
    return ANSI.sub("", texto)


class YdlSilencioso:
    def debug(self, mensagem):
        pass

    def info(self, mensagem):
        pass

    def warning(self, mensagem):
        if "ffmpeg not found" in mensagem:
            return

        logging.warning("yt-dlp: %s", limparAnsi(mensagem))

    def error(self, mensagem):
        # o except de cada função já registra o erro com traceback
        pass


def _specNavegador(valor):
    nome = valor
    container = None
    perfil = None
    keyring = None

    if "::" in nome:
        nome, container = nome.split("::", 1)

    if ":" in nome:
        nome, perfil = nome.split(":", 1)

    if "+" in nome:
        nome, keyring = nome.split("+", 1)

    return (
        nome.strip().lower(),
        perfil,
        keyring.strip().upper() if keyring else None,
        container,
    )


def _configExtra():
    # cookies e client são opcionais, sem as variáveis o bot fica como antes
    extras = {}
    avisos = []

    arquivo = os.environ.get("BOTMUSIC_COOKIES", "").strip()
    navegador = os.environ.get("BOTMUSIC_COOKIES_BROWSER", "").strip()
    clientes = os.environ.get("BOTMUSIC_YT_CLIENT", "").strip()

    if arquivo and navegador:
        avisos.append("BOTMUSIC_COOKIES e BOTMUSIC_COOKIES_BROWSER definidos; usando só o arquivo")

    if arquivo:
        caminho = os.path.abspath(os.path.expanduser(arquivo))

        if os.path.isfile(caminho):
            extras["cookiefile"] = caminho
        else:
            avisos.append(f"BOTMUSIC_COOKIES aponta pra arquivo inexistente: {caminho}")
    elif navegador:
        extras["cookiesfrombrowser"] = _specNavegador(navegador)

    if clientes:
        lista = [c.strip() for c in clientes.split(",") if c.strip()]

        if lista:
            extras["extractor_args"] = {"youtube": {"player_client": lista}}

    return extras, avisos


EXTRAS_YOUTUBE, AVISOS_YOUTUBE = _configExtra()


# opções compartilhadas entre busca e download
YDL_OPTS = {
    "quiet": True,
    "no_warnings": True,
    "noprogress": True,  
    "logger": YdlSilencioso(),
    "js_runtimes": RUNTIMES_JS,
    "remote_components": ["ejs:github"], 
    **EXTRAS_YOUTUBE,
}


def runtimesJs():
    try:
        from yt_dlp.utils._jsruntime import DenoJsRuntime, NodeJsRuntime
    except ImportError:
        DenoJsRuntime = NodeJsRuntime = None

    achados = []

    for nome, classe in (("deno", DenoJsRuntime), ("node", NodeJsRuntime)):
        if classe is not None:
            info = classe().info

            if info is not None:
                sufixo = "" if info.supported else " (versão não suportada)"
                achados.append(f"{info.name} {info.version}{sufixo}")

            continue

        caminho = shutil.which(nome)

        if not caminho:
            continue

        try:
            saida = subprocess.run(
                [caminho, "--version"], capture_output=True, text=True, timeout=5
            ).stdout
            achados.append(saida.splitlines()[0].strip())
        except (OSError, subprocess.SubprocessError, IndexError):
            achados.append(nome)

    return achados


def logConfig():
    for aviso in AVISOS_YOUTUBE:
        logging.warning("Config YouTube: %s", aviso)

    cookies = (
        EXTRAS_YOUTUBE.get("cookiefile")
        or EXTRAS_YOUTUBE.get("cookiesfrombrowser")
        or "desligados"
    )
    clientes = EXTRAS_YOUTUBE.get("extractor_args", {}).get("youtube", {}).get("player_client")
    cliente = ",".join(clientes) if clientes else "padrão do yt-dlp"
    runtimes = ", ".join(runtimesJs()) or "nenhum"

    logging.info(
        "YouTube: yt-dlp %s | runtimes JS: %s | cookies=%s | player_client=%s",
        YTDLP_VERSAO, runtimes, cookies, cliente,
    )


def searchMusic(query):
    try:
        ydl_opts = {
            **YDL_OPTS,
            "default_search": "ytsearch1",
            "skip_download": True,
        }

        with YoutubeDL(ydl_opts) as ydl:
            results = ydl.extract_info(query, download=False)

            entry = results["entries"][0]

            return {
                "titulo": entry.get("title"),
                "url": entry.get("webpage_url")
            }

    except Exception as error:
        esperado = isinstance(error, DownloadError)
        erro = limparAnsi(f"{error}")

        logging.error("Erro na busca: %s | %s", query, erro, exc_info=not esperado)
        log(f"Erro na busca: {erro}")
        return None


def downloadAudio(url, pasta):

    prefixo = uuid.uuid4().hex

    try:
        ydl_opts = {
            **YDL_OPTS,
            "format": "bestaudio/best",
            "noplaylist": True,
            "outtmpl": os.path.join(pasta, f"{prefixo}-%(id)s.%(ext)s"),
        }

        with YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)

            return ydl.prepare_filename(info)

    except Exception as error:
        esperado = isinstance(error, DownloadError)
        erro = limparAnsi(f"{error}")

        logging.error("Erro no download: %s | %s", url, erro, exc_info=not esperado)
        log(f"Erro no download: {erro}")

        for resto in glob.glob(os.path.join(pasta, f"{prefixo}-*")):
            try:
                os.remove(resto)
            except OSError:
                pass

        return None
