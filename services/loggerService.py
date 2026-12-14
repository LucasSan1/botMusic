from pathlib import Path
import logging
import sys
import threading

from logging.handlers import RotatingFileHandler


_loggerInitialized = False


def getLogPath():
    logDir = Path.home() / "botMusic" / "logs"

    logDir.mkdir(
        parents=True,
        exist_ok=True
    )

    return logDir / "app.log"


def handleException(excType, excValue, excTraceback):
    logging.critical(
        "ERRO NÃO TRATADO (CRASH)",
        exc_info=(
            excType,
            excValue,
            excTraceback
        )
    )

    # Se o bicho morrer, quero ver o traceback na tela, não descobrir depois olhando o log
    sys.__excepthook__(excType, excValue, excTraceback)


def handleThreadException(args):
    # crash em thread não passa pelo sys.excepthook, e esse bot é quase todo thread, então tem que tratar com carinho
    logging.critical(
        "ERRO NÃO TRATADO EM THREAD (CRASH)",
        exc_info=(
            args.exc_type,
            args.exc_value,
            args.exc_traceback
        )
    )

    threading.__excepthook__(args)


def setupLogger():
    global _loggerInitialized

    if _loggerInitialized:
        return

    logFile = getLogPath()

    for handler in logging.root.handlers[:]:
        logging.root.removeHandler(handler)

    try:
        handler = RotatingFileHandler(
            filename=str(logFile),
            maxBytes=5 * 1024 * 1024,
            backupCount=5,
            encoding="utf-8"
        )

        formatter = logging.Formatter(
            "%(asctime)s | %(levelname)s | %(message)s"
        )

        handler.setFormatter(formatter)

        logging.getLogger().addHandler(handler)

    except OSError as error:
        # sem arquivo de log o bot ainda toca música (antigamente eu deixaria ele morrer por causa do log kkk)
        print(f"Aviso: não consegui abrir o log ({error}), seguindo sem arquivo", file=sys.stderr)

    logging.getLogger().setLevel(logging.INFO)

    sys.excepthook = handleException
    threading.excepthook = handleThreadException

    logging.info(
        "==== NOVA EXECUÇÃO INICIADA ===="
    )

    logging.info("Log path: %s", logFile)

    _loggerInitialized = True
