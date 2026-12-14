import glob
import os
import uuid
import logging

from yt_dlp import YoutubeDL
from yt_dlp.utils import DownloadError

from services.terminal import log


RUNTIMES_JS = {"deno": {}, "node": {}}


class YdlSilencioso:
    def debug(self, mensagem):
        pass

    def info(self, mensagem):
        pass

    def warning(self, mensagem):
    
        logging.warning("yt-dlp: %s", mensagem)

    def error(self, mensagem):
        # o except de cada função já registra o erro com traceback
        pass


# opções compartilhadas entre busca e download
YDL_OPTS = {
    "quiet": True,
    "no_warnings": True,
    "noprogress": True,  # sem barra de progresso sujando o terminal
    "logger": YdlSilencioso(),
    "js_runtimes": RUNTIMES_JS,
    "remote_components": ["ejs:github"],  # baixa o solver sob demanda
}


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

        logging.error("Erro na busca: %s | %s", query, error, exc_info=not esperado)
        log(f"Erro na busca: {error}")
        return None


def downloadAudio(url, pasta):
    # baixa o áudio pra arquivo local antes de tocar
    # o mpv não consegue mais tocar a URL do YouTube direto (o ffmpeg leva 403 no range que ele pede)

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

        logging.error("Erro no download: %s | %s", url, error, exc_info=not esperado)
        log(f"Erro no download: {error}")

        # download interrompido deixa .part por aí, então varre os restos
        # desse prefixo (senão o prefetch vai enchendo a pasta de lixo)
        for resto in glob.glob(os.path.join(pasta, f"{prefixo}-*")):
            try:
                os.remove(resto)
            except OSError:
                pass

        return None
