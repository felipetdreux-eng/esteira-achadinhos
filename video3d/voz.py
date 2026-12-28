#!/usr/bin/env python3
"""Gera a voz dos vídeos 3D que ainda não têm (video3d/vozes.json -> video3d/vozes/<nome>.m4a). Roda no GitHub (chaves lá)."""
import json
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
import pipeline as pl  # noqa: E402


def main():
    dest = RAIZ / "video3d/vozes"
    dest.mkdir(exist_ok=True)
    falhou = 0
    for nome, texto in json.loads((RAIZ / "video3d/vozes.json").read_text(encoding="utf-8")).items():
        alvo = dest / f"{nome}.m4a"
        if alvo.exists():
            continue
        wav = Path(tempfile.mkdtemp()) / "v.wav"
        try:
            pl.tts_melhor(texto, wav)
            pl.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-c:a", "aac", "-b:a", "160k", str(alvo)])
            print("ok", nome, round(pl.duracao(alvo), 2))
        except Exception as e:  # noqa: BLE001
            falhou = 1
            print("falhou", nome, str(e)[:200])
    return falhou


if __name__ == "__main__":
    sys.exit(main())
