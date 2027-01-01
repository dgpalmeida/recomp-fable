"""Review the local Xbox PT-BR bank without editing a disc, save or PC archive."""
import hashlib
import json
from pathlib import Path
import re
import runpy
import struct
import sys
import zlib

base = runpy.run_path(str(Path(__file__).with_name("Prepare-SubtitleTest.py")))
root = base["ROOT"]
local = root / "work/ptbr"
out = local / "oak-v3"
sys.path.insert(0, str(base["FABLE_DECOMP"] / "tools"))
from text_build import TextBank


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def revisions():
    result = {"TEXT_QST_028_"+key: value for key,value in {
        "ONSCREENHELP_BLOCK_HELP":"Aperte [Y] para bloquear.",
        "ONSCREENHELP_WIELD_HELP":"Aperte [White] para sacar a vareta e [X] para golpear o boneco.",
        "ONSCREENHELP_ATTACK_HELP":"Aperte [X] para atacar.",
        "ONSCREENHELP_STRAFE_HELP":"Segure [Left Trigger] e mova [Left Thumbstick] para andar de lado.",
        "WILL_INSTRUCTIONS_ZAP_10":"Segure [Right Trigger] para acessar seus poderes. Os disponíveis aparecem no canto inferior direito.",
        "WILL_INSTRUCTIONS_ZAP_20":"Use até três poderes com [A], [B] e [X]. Para lançar Relâmpago, pressione [Right Trigger] e segure [X].",
        "PREMELEE_INSTRUCTIONS_XP":"Caminhe até as esferas de experiência ou segure [Right Trigger] para atraí-las.",
        "SKILL_INSTRUCTIONS_BOW_10":"Aperte [Black] para sacar o arco. Como no combate corpo a corpo, use [Left Trigger] para fixar a mira.",
        "SKILL_INSTRUCTIONS_BOW_20":"Segure [X] para puxar a corda do arco. Solte para disparar.",
        "WILL_INSTRUCTIONS_ZAPTEST":"Para trocar de alvo, solte parcialmente [Left Trigger] e aperte de novo.",
        "ONSCREENHELP_BOWWIELD_HELP":"Aperte [Black] para sacar o arco.",
        "MELEE_INSTRUCTIONS_BLOCK_10":"Segure [Y] para bloquear. Enquanto bloqueia, use [Left Thumbstick] para rolar e evitar ataques.",
        "MELEE_INSTRUCTIONS_BLOCK_20":"Enquanto bloqueia, use [Left Thumbstick] para rolar e evitar ataques.",
        "ONSCREEN_WILL_REPEATED_FIRST":"Fique de frente para o boneco e segure [Right Trigger] para abrir o menu de feitiços.",
        "ONSCREENHELP_SWORD_WIELD_HELP":"Aperte [White] para sacar sua arma e [X] para atacar.",
        "ONSCREENHELP_SKILL_DAMAGE_HELP":"Segure [X] para causar mais dano.",
        "PREMELEE_INSTRUCTIONS_STICK_10":"Aperte [White] para equipar a vareta. Depois, use [X] para golpear o boneco como antes.",
        "PREMELEE_INSTRUCTIONS_PUNCH_10":"Segure [Left Trigger] para mirar no boneco. Use [Left Thumbstick] para circular em volta dele. Aperte [X] para atacar.",
        "SKILL_INSTRUCTIONS_BOW_SNIPE_10":"Pressione [Left Thumbstick] para mudar a visão. Pressione de novo para aproximar a imagem.",
        "SKILL_INSTRUCTIONS_BOW_SNIPE_20":"Segure [X] por alguns segundos para preparar o disparo. Em vez de travar a mira, use [Left Thumbstick] para apontar.",
        "ONSCREENHELP_FLOURISH_TRY_FIRST":"Tente um golpe especial agora. Aperte [B].",
        "ONSCREENHELP_FLOURISH_TRY_SECOND":"Use o golpe especial. Aperte [B].",
    }.items()}
    for file in sorted(local.glob("*-ptbr.txt")):
        for line in file.read_text(encoding="utf-8-sig").splitlines():
            if not line or line.startswith("#"):
                continue
            key, value = line.split(" ", 1)
            if not key.startswith("TXT_"):
                key = "TEXT_" + key
            keys = [key[:-1] + str(i) for i in range(1, 5)] if key.endswith("_LEVEL*") else [key]
            for name in keys:
                require(name not in result, f"Duplicate edit {name}")
                result[name] = value
    return result


def tokens(value):
    return re.findall(r"\[[^\]]+\]|\{[^}]+\}|%(?:\d+\$)?[\w%]|<(?:Mouse Wheel|Left Mouse Button|Right Mouse Button)>", value)


def main():
    out.mkdir(exist_ok=True)
    packed = (root / "work/xemu/jogo4/Fable-Europe-data/Data/lang/English/text.biz").read_bytes()
    data = zlib.decompress(packed[8:])
    require(sha(data) == base["BANK_SHA256"], "Unexpected Xbox bank")
    source = out / "source.big"
    source.write_bytes(data)
    xbox = TextBank(source)
    pc = TextBank(root / "work/pc-disc1/text.big")
    pt = TextBank(local / "gamevicio/data/lang/English/text.big")
    oldpath = root / "work/recomp/windows-mingw/nv2a-wait-01/oak10pt/saves/Cache/4d5300d1/data/lang/English/text.big"
    require(sha(oldpath.read_bytes()) == "2103c20bfa867a66b5469d862c6bed56ee5d77966a844b047b026f3641a1b4ba", "Wrong baseline")
    old = TextBank(oldpath)
    edits = revisions()
    require(not (edits.keys() - xbox.by_name.keys()), str(edits.keys() - xbox.by_name.keys()))
    applied = {}
    pending = []
    tagged = moved = recovered = 0
    for name, entry in xbox.by_name.items():
        if entry["type"] != 0:
            continue
        original = xbox.decode(name)
        en = original["content"]
        previous = old.decode(name)["content"]
        value = edits.get(name, previous)
        tags = original["tags"]
        if en == previous and all(name in bank.by_name and bank.by_name[name]["type"] == 0
                                  for bank in (pc, pt)):
            english, brazilian = [base["text_prefix"](bank.payload(bank.by_name[name])) for bank in (pc, pt)]
            if english != brazilian:
                if name not in edits and tags and all(pos == 0 for pos, _ in tags):
                    require(english == en and all(bank.by_name[name]["id"] == entry["id"]
                            and bank.decode(name)["tags"] == tags for bank in (pc, pt)), name)
                    value = brazilian.rstrip(" ")
                if value == en:
                    pending.append(name)
                else:
                    recovered += 1
        if value == en:
            continue
        if name in edits:
            require(value.count("|") == sum(pos != 0 for pos, _ in tags), f"Tag count {name}")
            parts = value.split("|")
            offsets = iter(len("".join(parts[:i]).encode("utf-16-le")) // 2 for i in range(1, len(parts)))
            tags = [(next(offsets) if pos else 0, tag) for pos, tag in tags]
            value = "".join(parts)
        value = value.rstrip(" ") + en[len(en.rstrip(" ")):]
        require(all(0 <= pos <= len(value.encode("utf-16-le")) // 2 for pos, _ in tags), name)
        require(tokens(en) == tokens(value) or (name == "TEXT_GUI_MENU_RECALL" and en == "[Recall]" and value == "Retomar"),
                f"Control mismatch {name}: {tokens(en)} vs {tokens(value)}")
        require(value.strip() and not any(ord(c) > 0x2100 or c == "\0" for c in value), f"Invalid glyph {name}")
        tagged += bool(tags)
        moved += tags != original["tags"]
        applied[name] = original | dict(content=value, tags=tags)
        xbox.set_text(name, text=value, tags=tags)
    require(not pending, str(pending[:8]))
    rebuilt = xbox.rebuild()
    test = out / "candidate.big"
    test.write_bytes(rebuilt)
    check = TextBank(test)
    require(check.rebuild() == rebuilt, "Round-trip failed")
    for src, dst in zip(xbox.entries, check.entries, strict=True):
        name = src["name"]
        require(all(dst[k] == v for k, v in src.items() if k not in {"offset", "size", "rec_off"}), name)
        if name in applied:
            require(check.decode(name) == applied[name], f"Payload mismatch {name}")
        else:
            require(xbox.payload(src) == check.payload(dst), f"Unexpected edit {name}")
    blob = b"biz!" + struct.pack("<I", len(rebuilt)) + zlib.compress(rebuilt, 9)
    require(zlib.decompress(blob[8:]) == rebuilt, "BIZ integrity")
    test.replace(out / "text.big")
    (out / "text.biz").write_bytes(blob)
    report = dict(records=len(check.entries), changed=len(applied), recovered=recovered,
                  manual=len(edits), tagged=tagged, repositioned=moved, big=sha(rebuilt), biz=sha(blob))
    (out / "manifest.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(report)
    source.unlink()


if __name__ == "__main__":
    main()
