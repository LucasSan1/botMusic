# bin

## mpv-windows.zip

`mpv.exe` oficial do Windows (build do shinchiro), compactado porque o binário
descompactado tem ~118 MB e passa do limite de 100 MB por arquivo do GitHub.

- Origem: https://github.com/shinchiro/mpv-winbuild-cmake/releases/tag/20261210
- Arquivo: `mpv-x86_64-20261210-git-afd386480c.7z`
- Conteúdo do zip: apenas `mpv.exe`

No Windows, o `services/player.py` extrai o `mpv.exe` para esta pasta na
primeira vez que precisa tocar alguma coisa (o exe extraído não vai pro git).

O mpv é distribuído sob GPLv2+ (o build inclui ffmpeg com GPL habilitado).
Fontes: https://github.com/mpv-player/mpv e
https://github.com/shinchiro/mpv-winbuild-cmake
