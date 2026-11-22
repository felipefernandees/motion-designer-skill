#!/usr/bin/env python3
"""Estado de um vídeo: em que etapa ele está, o que já passou no portão e o que ficou velho. É o que deixa a edição
RETOMÁVEL (sessão nova lê o estado e continua) e CONFIÁVEL (o render recusa vídeo com portão aberto).

Uso:
  estado.py <id>                          mostra o estado (etapa por etapa, com o que está velho)
  estado.py <id> abrir --preset <nome> --bruto <arquivo> [--pasta "<pasta do vídeo>"]
  estado.py <id> ok <etapa> [--nota "..."] [--prova <arquivo>] [--insumo <arquivo> ...]   etapa feita (script ou conferência)
  estado.py <id> aprovar <etapa> [--nota "..."]    o CRIADOR aprovou (pauta, cor de cena nova, revisão)
  estado.py <id> pular <etapa> --motivo "..."      etapa que não se aplica a este vídeo (ex.: som no overlay)
  estado.py <id> exige <etapa>                     sai com código 1 se alguma etapa ANTERIOR não fechou

Etapas, na ordem: entrada, corte, voz, cor, pauta, motion, som, revisao, export.
Portões que só o criador fecha (aprovar): pauta e revisao. O arquivo mora em studio-hf/public/edicoes/<id>.estado.json.
Insumo = arquivo de que a etapa dependeu (cortes.json, o bruto, a receita de cor). Se ele mudar depois, a etapa aparece
como VELHA e as seguintes também: refazer antes de renderizar."""
import json
import sys
import time
from pathlib import Path

from comum import PUBLIC, falha

ETAPAS = ["entrada", "corte", "voz", "cor", "pauta", "motion", "som", "revisao", "export"]
SO_CRIADOR = {"pauta", "revisao"}


def arquivo(vid):
    return PUBLIC / "edicoes" / f"{vid}.estado.json"


def le(vid):
    a = arquivo(vid)
    return json.loads(a.read_text(encoding="utf-8")) if a.exists() else None


def grava(vid, e):
    a = arquivo(vid)
    a.parent.mkdir(parents=True, exist_ok=True)
    e["atualizado"] = time.strftime("%Y-%m-%d %H:%M")
    a.write_text(json.dumps(e, ensure_ascii=False, indent=1), encoding="utf-8")


def _marca(p):
    p = Path(p)
    return [p.stat().st_size, int(p.stat().st_mtime)] if p.exists() else None


def _bloco(preset, nome):
    """Bloco do preset.json (herdando do neutro) como texto estável: é a 'receita' de que a etapa dependeu. Mexer em
    outra parte do preset (uma peça, a memória) não envelhece a etapa; mexer no bloco dela, sim."""
    base = Path(__file__).resolve().parents[1] / "presets"
    out = {}
    for d in (base / "neutro", base / preset, base / "pessoais" / preset):
        if (d / "preset.json").exists():
            out.update(json.loads((d / "preset.json").read_text(encoding="utf-8")).get(nome) or {})
    return json.dumps(out, sort_keys=True, ensure_ascii=False)


def marca(vid, etapa, status="feito", nota="", prova="", insumos=(), bloco="", **extra):
    """Chamado pelos scripts do motor ao terminar a etapa deles. Sem estado aberto, não faz nada (vídeo antigo)."""
    e = le(vid)
    if e is None:
        return None
    if etapa not in ETAPAS:
        falha(f"etapa desconhecida: {etapa} (use {', '.join(ETAPAS)})")
    e["etapas"][etapa] = {"status": status, "quando": time.strftime("%Y-%m-%d %H:%M"), "nota": nota, "prova": str(prova) if prova else "",
                          "insumos": {str(Path(i).resolve()): _marca(i) for i in insumos}, **extra, **({"bloco": bloco, "receita": _bloco(e["preset"], bloco)} if bloco else {})}
    grava(vid, e)
    return e


def situacao(e):
    """[(etapa, status, motivo)] com 'velha' quando um insumo mudou ou uma etapa anterior foi refeita depois."""
    out, sujo = [], False
    for nome in ETAPAS:
        d = e["etapas"].get(nome)
        if not d:
            out.append((nome, "pendente", "")); continue
        mudou = [Path(k).name for k, v in d.get("insumos", {}).items() if _marca(k) != v]
        if d.get("bloco") and _bloco(e["preset"], d["bloco"]) != d.get("receita"):
            mudou.append(f"bloco '{d['bloco']}' do preset")
        if d["status"] != "pulado" and (mudou or sujo):
            out.append((nome, "velha", "mudou: " + ", ".join(mudou) if mudou else "uma etapa anterior foi refeita")); sujo = True
        else:
            out.append((nome, d["status"], d.get("nota") or d.get("motivo", "")))
    return out


def falta_antes(e, etapa):
    ruins = []
    for nome, st, motivo in situacao(e)[:ETAPAS.index(etapa)]:
        pede = nome in SO_CRIADOR or e["etapas"].get(nome, {}).get("pede_ok")  # pede_ok: a etapa disse que precisa do criador (ex.: cor em cenário novo)
        if st in ("pendente", "velha") or (pede and st != "aprovado" and st != "pulado"):
            ruins.append(f"{nome}: {st}" + (f" ({motivo})" if motivo else "") + (" · falta o OK do criador" if pede and st == "feito" else ""))
    return ruins


def exige(vid, etapa, avisa_sem_estado=True):
    """Para scripts: recusa seguir se alguma etapa anterior está aberta. Vídeo sem estado (antigo) só avisa."""
    e = le(vid)
    if e is None:
        if avisa_sem_estado:
            print(f"AVISO: {vid} não tem estado aberto (vídeo antigo); portões não conferidos. Abra com estado.py {vid} abrir ...", file=sys.stderr)
        return
    ruins = falta_antes(e, etapa)
    if ruins:
        falha(f"{vid}: não dá pra entrar em '{etapa}' com portão aberto:\n  - " + "\n  - ".join(ruins) + f"\n(veja: estado.py {vid})")


def _opt(args, nome, varios=False):
    vals = [args[i + 1] for i, a in enumerate(args) if a == nome and i + 1 < len(args)]
    return vals if varios else (vals[0] if vals else "")


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    vid, cmd = a[0], (a[1] if len(a) > 1 else "ver")
    if cmd == "abrir":
        if le(vid):
            falha(f"{vid} já tem estado ({arquivo(vid)}); pra recomeçar, arquive o arquivo antes")
        preset, bruto = _opt(a, "--preset"), _opt(a, "--bruto")
        if not preset or not bruto:
            falha("abrir pede --preset <nome> e --bruto <arquivo>")
        grava(vid, {"id": vid, "preset": preset, "bruto": str(Path(bruto).resolve()), "pasta": _opt(a, "--pasta"), "aberto": time.strftime("%Y-%m-%d %H:%M"), "etapas": {}})
        marca(vid, "entrada", insumos=[bruto], nota=f"preset {preset}")
        print(f"aberto: {arquivo(vid)}")
    elif cmd in ("ok", "aprovar", "pular"):
        if len(a) < 3:
            sys.exit(__doc__)
        etapa = a[2]
        if le(vid) is None:
            falha(f"{vid} não tem estado aberto (estado.py {vid} abrir --preset ... --bruto ...)")
        if cmd == "ok" and etapa in SO_CRIADOR:
            print(f"nota: '{etapa}' fica como FEITO; só fecha com o OK do criador (estado.py {vid} aprovar {etapa})")
        if cmd == "pular" and not _opt(a, "--motivo"):
            falha("pular pede --motivo")
        if cmd != "pular":
            exige(vid, etapa)
        ant = le(vid)["etapas"].get(etapa, {})
        if cmd == "aprovar" and ant.get("status") == "feito":  # aprovar uma etapa que o script já fechou: mantém insumos, prova e medidas
            marca(vid, etapa, "aprovado", nota=_opt(a, "--nota") or ant.get("nota", ""), prova=ant.get("prova", ""), insumos=list(ant.get("insumos", {})))
        else:
            marca(vid, etapa, {"ok": "feito", "aprovar": "aprovado", "pular": "pulado"}[cmd], nota=_opt(a, "--nota") or _opt(a, "--motivo"),
                  prova=_opt(a, "--prova"), insumos=_opt(a, "--insumo", varios=True))
        print(f"{vid} · {etapa}: {cmd}")
    elif cmd == "exige":
        exige(vid, a[2])
        print("ok")
    else:
        e = le(vid)
        if e is None:
            falha(f"{vid} não tem estado aberto")
        print(f"{vid} · preset {e['preset']} · bruto {Path(e['bruto']).name}" + (f" · pasta {e['pasta']}" if e.get("pasta") else ""))
        sinal = {"pendente": "[ ]", "feito": "[x]", "aprovado": "[OK]", "pulado": "[-]", "velha": "[!]"}
        for nome, st, motivo in situacao(e):
            d = e["etapas"].get(nome, {})
            print(f"  {sinal[st]:5} {nome:8} {st:9} {d.get('quando', ''):16} {motivo}" + (f"  prova: {d['prova']}" if d.get("prova") else ""))
        prox = next((n for n, st, _ in situacao(e) if st in ("pendente", "velha") or ((n in SO_CRIADOR or e["etapas"].get(n, {}).get("pede_ok")) and st == "feito")), None)
        print(f"próxima: {prox or 'nada, vídeo fechado'}")
