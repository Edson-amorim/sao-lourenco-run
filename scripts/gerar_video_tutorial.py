"""Gera o vídeo tutorial acessível (MP4 + legendas WebVTT) do aplicativo São Lourenço Run."""

from __future__ import annotations

import asyncio
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FFMPEG_BIN = shutil.which("ffmpeg") or (
    r"C:\ffmpeg-8.0.1-essentials_build\ffmpeg-8.0.1-essentials_build\bin\ffmpeg.exe"
)
FFPROBE_BIN = shutil.which("ffprobe") or (
    r"C:\ffmpeg-8.0.1-essentials_build\ffmpeg-8.0.1-essentials_build\bin\ffprobe.exe"
)

WIDTH = 1280
HEIGHT = 720

ROOT_DIR = Path(__file__).resolve().parent.parent
WEB_STATIC_DIR = ROOT_DIR / "src" / "sao_lourenco_run" / "web" / "static"
ANDROID_RAW_DIR = ROOT_DIR / "android" / "app" / "src" / "main" / "res" / "raw"


@dataclass(frozen=True)
class CenaTutorial:
    numero: int
    etapa: str
    titulo: str
    itens_tela: tuple[str, ...]
    destaque_talkback: str
    narracao: str


CENAS: tuple[CenaTutorial, ...] = (
    CenaTutorial(
        numero=1,
        etapa="APRESENTAÇÃO",
        titulo="São Lourenço Run — Guia de Uso",
        itens_tela=(
            "Aplicativo Android nativo para o grupo de corrida",
            "Compatível com TalkBack, Switch Access e Voice Access",
            "Perfis separados para Diretor e Associado",
        ),
        destaque_talkback="Dica: todo o tutorial tem narração em português e transcrição em texto.",
        narracao=(
            "Bem-vindo ao tutorial do aplicativo São Lourenço Run. "
            "Este aplicativo foi criado para o grupo de corrida com total compatibilidade "
            "com o TalkBack e os recursos nativos de acessibilidade do Android."
        ),
    ),
    CenaTutorial(
        numero=2,
        etapa="PASSO 1 — ESCOLHA DE PERFIL",
        titulo="Escolha seu perfil antes do login",
        itens_tela=(
            "( ) Perfil Diretor — cadastrar, remover e publicar comunicados",
            "( ) Perfil Associado — ler comunicados e acompanhar seus dados",
            "[ Botão ] Continuar para o login",
        ),
        destaque_talkback="O botão Continuar só é liberado após selecionar Diretor ou Associado.",
        narracao=(
            "Ao abrir o aplicativo, o primeiro passo obrigatório é escolher o seu perfil antes do login. "
            "Selecione Diretor para administrar o grupo, ou Associado para acompanhar os comunicados. "
            "Em seguida, acione o botão Continuar para login."
        ),
    ),
    CenaTutorial(
        numero=3,
        etapa="PASSO 2 — LOGIN",
        titulo="Entre com usuário, e-mail ou telefone",
        itens_tela=(
            "Campo 1: Nome de usuário, e-mail ou telefone com DDD",
            "Campo 2: Senha com botão Mostrar ou Ocultar",
            "[ Botão ] Entrar   |   [ Botão ] Voltar e trocar perfil",
        ),
        destaque_talkback="Aceita telefone com ou sem máscara, e-mail ou nome de usuário.",
        narracao=(
            "Na tela de login, informe seu nome de usuário, endereço de e-mail ou telefone com DDD, "
            "digite a senha e toque em Entrar. Se quiser conferir a senha digitada, use o botão Mostrar. "
            "Você também pode voltar e trocar de perfil a qualquer momento."
        ),
    ),
    CenaTutorial(
        numero=4,
        etapa="PERFIL ASSOCIADO",
        titulo="Área do Associado",
        itens_tela=(
            "Seus dados: nome, usuário, e-mail, telefone e nível de corrida",
            "Mural completo de comunicados oficiais da diretoria",
            "Botão Sair da conta no final da tela",
        ),
        destaque_talkback="Associados não criam nem removem contas; o cadastro é feito pelo Diretor.",
        narracao=(
            "Ao entrar como Associado, você visualiza seus dados de corredor e lê todos os comunicados "
            "oficiais publicados pela diretoria. O associado não cria conta própria nem remove usuários; "
            "o cadastro é feito exclusivamente pela diretoria."
        ),
    ),
    CenaTutorial(
        numero=5,
        etapa="PERFIL DIRETOR — COMUNICADOS",
        titulo="Painel do Diretor e Mural Oficial",
        itens_tela=(
            "Resumo: diretores ativos, associados e comunicados publicados",
            "Formulário: título, categoria e mensagem do comunicado",
            "[ Botão ] Publicar comunicado oficial",
        ),
        destaque_talkback="Avisos publicados aparecem na hora no mural de todos os corredores.",
        narracao=(
            "Ao entrar como Diretor, você acompanha o resumo do grupo e pode publicar novos comunicados "
            "oficiais informando título, categoria e mensagem. Os avisos aparecem imediatamente no mural "
            "para todos os corredores."
        ),
    ),
    CenaTutorial(
        numero=6,
        etapa="PERFIL DIRETOR — ASSOCIADOS",
        titulo="Cadastro e Remoção de Associados",
        itens_tela=(
            "[ Botão ] Cadastrar novo associado (nome, usuário, e-mail, telefone e senha)",
            "Lista de associados com botão Remover associado em cada cartão",
            "Diálogo nativo de confirmação antes de concluir a exclusão",
        ),
        destaque_talkback="Somente o perfil Diretor cadastra e remove associados.",
        narracao=(
            "Somente o Diretor cadastra e remove associados. No Painel do Diretor, toque em Cadastrar novo "
            "associado e preencha os dados. Para remover um associado, acione o botão Remover associado "
            "no cartão correspondente e confirme no diálogo de segurança."
        ),
    ),
    CenaTutorial(
        numero=7,
        etapa="PERFIL DIRETOR — TRANSIÇÃO DE GESTÃO",
        titulo="Saída da Diretoria e Histórico Mantido",
        itens_tela=(
            "[ Botão ] Cadastrar novo diretor para manter a gestão ativa",
            "Sair da diretoria e remover minha conta (ou remoção por outro diretor)",
            "Comunicados e associados criados antes da saída são 100% mantidos",
        ),
        destaque_talkback="O sistema sempre exige pelo menos um diretor ativo no grupo.",
        narracao=(
            "Um Diretor também pode cadastrar outros diretores. Caso alguém saia da diretoria, "
            "pode remover a própria conta ou outro diretor pode removê-la, desde que reste pelo menos "
            "um diretor ativo. Tudo o que o ex-diretor publicou ou cadastrou antes de sair é mantido."
        ),
    ),
    CenaTutorial(
        numero=8,
        etapa="ACESSIBILIDADE E AJUDA",
        titulo="Navegação com TalkBack e Seção Ajuda",
        itens_tela=(
            "Deslize para a direita ou esquerda para navegar entre controles",
            "Dê dois toques na tela para ativar o botão selecionado",
            "Botão Ajuda no topo da tela disponível em qualquer momento",
        ),
        destaque_talkback="Obrigado por usar o São Lourenço Run. Bons treinos!",
        narracao=(
            "Para navegar com o TalkBack, deslize para a direita ou para a esquerda para percorrer "
            "os elementos e dê dois toques para confirmar. Sempre que precisar rever este vídeo ou ler "
            "a transcrição completa em texto, acione o botão Ajuda no topo da tela. Bons treinos!"
        ),
    ),
)


def _carregar_fonte(tamanho: int, negrito: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidatos = (
        [
            r"C:\Windows\Fonts\segoeuib.ttf",
            r"C:\Windows\Fonts\arialbd.ttf",
        ]
        if negrito
        else [
            r"C:\Windows\Fonts\segoeui.ttf",
            r"C:\Windows\Fonts\arial.ttf",
        ]
    )
    for caminho in candidatos:
        if Path(caminho).exists():
            return ImageFont.truetype(caminho, tamanho)
    return ImageFont.load_default()


def _quebrar_linhas(draw: ImageDraw.ImageDraw, texto: str, fonte, largura_max: int) -> list[str]:
    palavras = texto.split()
    linhas: list[str] = []
    atual = ""
    for palavra in palavras:
        teste = f"{atual} {palavra}".strip()
        bbox = draw.textbbox((0, 0), teste, font=fonte)
        if bbox[2] - bbox[0] <= largura_max:
            atual = teste
        else:
            if atual:
                linhas.append(atual)
            atual = palavra
    if atual:
        linhas.append(atual)
    return linhas


def renderizar_slide(cena: CenaTutorial, destino_png: Path) -> None:
    """Desenha um slide em alto contraste (1280x720) representando a tela do aplicativo."""
    fundo = (15, 23, 42)          # Azul-marinho escuro de alto contraste
    topo_cor = (20, 83, 45)       # Verde institucional São Lourenço Run
    cartao_cor = (30, 41, 59)
    borda_foco = (56, 189, 248)   # Ciano de alto contraste (foco acessível)
    texto_claro = (248, 250, 252)
    texto_suave = (203, 213, 225)
    destaque_fundo = (22, 101, 52)

    img = Image.new("RGB", (WIDTH, HEIGHT), fundo)
    draw = ImageDraw.Draw(img)

    fonte_barra = _carregar_fonte(26, negrito=True)
    fonte_etapa = _carregar_fonte(22, negrito=True)
    fonte_titulo = _carregar_fonte(44, negrito=True)
    fonte_item = _carregar_fonte(28, negrito=False)
    fonte_destaque = _carregar_fonte(24, negrito=True)

    # Barra superior simulando TopAppBar do Android
    draw.rectangle([0, 0, WIDTH, 78], fill=topo_cor)
    draw.text((48, 22), "São Lourenço Run — Tutorial Acessível", fill=texto_claro, font=fonte_barra)
    indicador = f"Etapa {cena.numero} de {len(CENAS)}"
    bbox_ind = draw.textbbox((0, 0), indicador, font=fonte_etapa)
    draw.text((WIDTH - (bbox_ind[2] - bbox_ind[0]) - 48, 26), indicador, fill=(187, 247, 208), font=fonte_etapa)

    # Tag da etapa e título principal
    draw.text((56, 108), cena.etapa, fill=borda_foco, font=fonte_etapa)
    y = 144
    for linha in _quebrar_linhas(draw, cena.titulo, fonte_titulo, WIDTH - 112):
        draw.text((56, y), linha, fill=texto_claro, font=fonte_titulo)
        y += 54

    # Cartão principal simulando os elementos da tela
    cartao_topo = y + 18
    cartao_base = HEIGHT - 134
    draw.rounded_rectangle(
        [56, cartao_topo, WIDTH - 56, cartao_base],
        radius=20,
        fill=cartao_cor,
        outline=borda_foco,
        width=3,
    )

    y_item = cartao_topo + 34
    for indice, item in enumerate(cena.itens_tela, start=1):
        linhas_item = _quebrar_linhas(draw, f"{indice}. {item}", fonte_item, WIDTH - 180)
        for linha in linhas_item:
            draw.text((92, y_item), linha, fill=texto_claro, font=fonte_item)
            y_item += 38
        y_item += 18

    # Faixa inferior de orientação acessível / TalkBack
    draw.rounded_rectangle(
        [56, HEIGHT - 106, WIDTH - 56, HEIGHT - 32],
        radius=14,
        fill=destaque_fundo,
    )
    linhas_dica = _quebrar_linhas(draw, cena.destaque_talkback, fonte_destaque, WIDTH - 160)
    y_dica = HEIGHT - 86 if len(linhas_dica) == 1 else HEIGHT - 96
    for linha in linhas_dica[:2]:
        draw.text((84, y_dica), linha, fill=texto_suave, font=fonte_destaque)
        y_dica += 30

    img.save(destino_png, format="PNG")


async def _gerar_audio_edge_tts(texto: str, destino_mp3: Path) -> bool:
    try:
        import edge_tts

        comunicador = edge_tts.Communicate(
            text=texto,
            voice="pt-BR-FranciscaNeural",
            rate="-4%",
        )
        await comunicador.save(str(destino_mp3))
        return destino_mp3.exists() and destino_mp3.stat().st_size > 1000
    except Exception:
        return False


def _gerar_audio_sapi_windows(texto: str, destino_wav: Path) -> None:
    texto_escapado = texto.replace("'", "''")
    comando = (
        "Add-Type -AssemblyName System.Speech; "
        "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
        "$v = $s.GetInstalledVoices() | Where-Object { $_.VoiceInfo.Culture.Name -eq 'pt-BR' } | Select-Object -First 1; "
        "if ($v) { $s.SelectVoice($v.VoiceInfo.Name) }; "
        "$s.Rate = 0; "
        f"$s.SetOutputToWaveFile('{destino_wav}'); "
        f"$s.Speak('{texto_escapado}'); "
        "$s.Dispose();"
    )
    subprocess.run(
        ["powershell", "-NoProfile", "-Command", comando],
        check=True,
    )


def gerar_audio_cena(cena: CenaTutorial, pasta_temp: Path) -> Path:
    mp3_path = pasta_temp / f"cena_{cena.numero:02d}.mp3"
    ok_edge = asyncio.run(_gerar_audio_edge_tts(cena.narracao, mp3_path))
    if ok_edge:
        return mp3_path

    wav_path = pasta_temp / f"cena_{cena.numero:02d}.wav"
    _gerar_audio_sapi_windows(cena.narracao, wav_path)
    return wav_path


def obter_duracao_segundos(caminho_audio: Path) -> float:
    resultado = subprocess.run(
        [
            FFPROBE_BIN,
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(caminho_audio),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    return float(resultado.stdout.strip())


def formatar_timestamp_vtt(segundos: float) -> str:
    total_ms = int(round(segundos * 1000))
    horas = total_ms // 3_600_000
    minutos = (total_ms % 3_600_000) // 60_000
    segs = (total_ms % 60_000) // 1000
    ms = total_ms % 1000
    return f"{horas:02d}:{minutos:02d}:{segs:02d}.{ms:03d}"


def main() -> None:
    WEB_STATIC_DIR.mkdir(parents=True, exist_ok=True)
    ANDROID_RAW_DIR.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="slr_video_") as tmp:
        pasta_temp = Path(tmp)
        segmentos: list[Path] = []
        linhas_vtt: list[str] = ["WEBVTT", ""]
        cursor_tempo = 0.0
        pausa_entre_cenas = 0.7

        for cena in CENAS:
            slide_png = pasta_temp / f"slide_{cena.numero:02d}.png"
            renderizar_slide(cena, slide_png)

            audio_path = gerar_audio_cena(cena, pasta_temp)
            duracao_audio = obter_duracao_segundos(audio_path)
            duracao_total = duracao_audio + pausa_entre_cenas

            inicio_vtt = formatar_timestamp_vtt(cursor_tempo)
            fim_vtt = formatar_timestamp_vtt(cursor_tempo + duracao_audio)
            linhas_vtt.append(f"{cena.numero}")
            linhas_vtt.append(f"{inicio_vtt} --> {fim_vtt}")
            linhas_vtt.append(cena.narracao)
            linhas_vtt.append("")
            cursor_tempo += duracao_total

            segmento_mp4 = pasta_temp / f"segmento_{cena.numero:02d}.mp4"
            subprocess.run(
                [
                    FFMPEG_BIN,
                    "-y",
                    "-loop",
                    "1",
                    "-framerate",
                    "15",
                    "-i",
                    str(slide_png),
                    "-i",
                    str(audio_path),
                    "-af",
                    f"apad=pad_dur={pausa_entre_cenas}",
                    "-t",
                    f"{duracao_total:.3f}",
                    "-c:v",
                    "libx264",
                    "-profile:v",
                    "baseline",
                    "-level",
                    "3.1",
                    "-pix_fmt",
                    "yuv420p",
                    "-r",
                    "15",
                    "-crf",
                    "26",
                    "-c:a",
                    "aac",
                    "-b:a",
                    "96k",
                    "-ar",
                    "44100",
                    "-ac",
                    "1",
                    "-movflags",
                    "+faststart",
                    str(segmento_mp4),
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
            )
            segmentos.append(segmento_mp4)

        lista_concat = pasta_temp / "concat.txt"
        lista_concat.write_text(
            "\n".join(f"file '{seg.as_posix()}'" for seg in segmentos) + "\n",
            encoding="utf-8",
        )

        video_web = WEB_STATIC_DIR / "tutorial_sao_lourenco_run.mp4"
        subprocess.run(
            [
                FFMPEG_BIN,
                "-y",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(lista_concat),
                "-c",
                "copy",
                "-movflags",
                "+faststart",
                str(video_web),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
        )

        vtt_web = WEB_STATIC_DIR / "tutorial_sao_lourenco_run.vtt"
        vtt_web.write_text("\n".join(linhas_vtt), encoding="utf-8")

        video_android = ANDROID_RAW_DIR / "tutorial_sao_lourenco_run.mp4"
        shutil.copy2(video_web, video_android)

        duracao_final = obter_duracao_segundos(video_web)
        tamanho_kb = video_web.stat().st_size / 1024
        print(f"VIDEO_GERADO: {video_web} ({tamanho_kb:.1f} KB, {duracao_final:.1f}s)")
        print(f"ANDROID_RAW: {video_android}")
        print(f"LEGENDAS_VTT: {vtt_web}")


if __name__ == "__main__":
    main()
