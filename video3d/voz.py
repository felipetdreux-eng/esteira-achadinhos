#!/usr/bin/env python3
"""Gera a voz dos vídeos 3D que ainda não têm (video3d/vozes.json -> video3d/vozes/<nome>.m4a). Roda no GitHub (chaves lá)."""
import json
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
import pipeline as pl  # noqa: E402

PADRAO = (pl.VOICE, pl.VOICE_STYLE, pl.ESTILO_CURTO)


def main():
    dest = RAIZ / "video3d/vozes"
    dest.mkdir(exist_ok=True)
    falhou = 0
    estilos = json.loads((RAIZ / "video3d/vozes_estilo.json").read_text(encoding="utf-8"))
    absurdos = {p["slug"] for p in json.loads((RAIZ / "video3d/produtos.json").read_text(encoding="utf-8")) if p.get("formato") == "absurdo"}
    for nome, texto in json.loads((RAIZ / "video3d/vozes.json").read_text(encoding="utf-8")).items():
        alvo = dest / f"{nome}.m4a"
        if alvo.exists():
            continue
        wav = Path(tempfile.mkdtemp()) / "v.wav"
        try:
            est = estilos.get(nome) or (estilos["_absurdo"] if nome in absurdos else None)
            if est:  # narrador próprio: não compara com a voz dos achadinhos nem cai na voz reserva
                pl.VOICE, pl.VOICE_STYLE, pl.ESTILO_CURTO = est["voz"], est["estilo"], est["curto"]
                pl.tts(texto, wav)
                pl.limpar_voz(wav, texto)
            else:
                pl.VOICE, pl.VOICE_STYLE, pl.ESTILO_CURTO = PADRAO
                pl.tts_melhor(texto, wav)
            pl.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-c:a", "aac", "-b:a", "160k", str(alvo)])
            pal = [[a, round(float(b), 2), round(float(c), 2)] for a, b, c in pl.palavras_ouvidas(alvo, "small")]
            alvo.with_suffix(".json").write_text(json.dumps({"dur": round(pl.duracao(alvo), 2), "palavras": pal}, ensure_ascii=False), encoding="utf-8")
            print("ok", nome, round(pl.duracao(alvo), 2))
        except Exception as e:  # noqa: BLE001
            falhou = 1
            print("falhou", nome, str(e)[:200])
    return falhou


if __name__ == "__main__":
    sys.exit(main())
