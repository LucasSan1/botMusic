# botMusic

Bot de música em CLI (YouTube): busca, baixa com `yt-dlp` e toca com `mpv`.

## Requisitos

- Python 3 + dependências: `pip install -r requirements.txt`
- `mpv`:
  - **Linux**: `sudo apt install mpv` (ou o pacote da tua distro)
  - **Windows**: já vem no repo como `bin/mpv-windows.zip` (build oficial do shinchiro); na primeira execução o bot extrai o `mpv.exe` pra `bin/` sozinho
  - A ordem de busca é: variável `BOTMUSIC_MPV` → `bin/mpv.exe` ou `bin/mpv` (extraindo o zip no Windows, se preciso) → `mpv` do PATH

## Rodando

```bash
python main.py
```

Comandos: `.play <música>`, `.queue`, `.skip`, `.exit`

## Configuração (variáveis de ambiente)

- `BOTMUSIC_TEMP`: pasta onde os áudios baixados ficam temporariamente. Sem ela, usa uma pasta temporária do sistema (apagada ao sair). Com ela, a pasta é usada e esvaziada, mas não apagada.
- `BOTMUSIC_MPV`: caminho explícito do executável do mpv.

## Logs

Salvos em `~/botMusic/logs/app.log` (`C:\Users\<usuário>\botMusic\logs\app.log` no Windows), com rotação em 5 MB × 5 arquivos.
