import os

from yt_dlp import YoutubeDL

from services.terminal import log


RUNTIMES_JS = {"deno": {}, "node": {}}

# opções compartilhadas entre busca e download
YDL_OPTS = {
    "quiet": True,
    "no_warnings": True,
    "noprogress": True,  # sem barra de progresso sujando o terminal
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
        log(f"Erro na busca: {error}")
        return None


def downloadAudio(url, pasta):
    # baixa o áudio pra arquivo local antes de tocar
    # o mpv não consegue mais tocar a URL do YouTube direto (o ffmpeg leva 403 no range que ele pede)
    try:
        ydl_opts = {
            **YDL_OPTS,
            "format": "bestaudio/best",
            "noplaylist": True,
            "outtmpl": os.path.join(pasta, "%(id)s.%(ext)s"),
        }

        with YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)

            return ydl.prepare_filename(info)

    except Exception as error:
        log(f"Erro no download: {error}")
        return None
