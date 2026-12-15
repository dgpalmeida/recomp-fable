"""Build a local PT-BR text bank for the verified European Xbox disc."""

import argparse
from collections import Counter
import hashlib
import os
from pathlib import Path
import re
import shutil
import struct
import sys
import tempfile
import zlib


ROOT = Path(__file__).resolve().parents[1]
XRECOMP = ROOT / "references" / "Xrecomp-c34529a56a6ebc0fae2ab7c5d7122e1a30b77918"
FABLE_DECOMP = (
    ROOT / "references" / "src" / "FableDecomp-3a03a83e406951c6c3d87b0ba03946b02676ad71"
)
BANK_DIRECTORY = "Data/lang/English"
BANK_SHA256 = "511f64270740b2291c4e76a4ec0b2c798537d47c67973fad1521b6924e406d3b"
XBE_SHA256 = "631de20a7a2a52556a9e25bafc460c6583380ce87bde65f00082edb4c8010358"
SUBTITLES = {
    "TEXT_FRESCO_1_INTRO_30": "Um garoto que sonhava com a grandeza. Sonhava em um dia ser um herói.",
    "TEXT_QST_048_DAD_DONE_NOTHING_YET": (
        "Se me contarem que você se comportou bem, vou lhe dar dinheiro "
        "para o presente de aniversário da sua irmã."
    ),
}
PLACEHOLDER = re.compile(r"\[[^\[\]]+\]|\{[^{}]+\}|<[^<>]+>|%(?:\d+\$)?[\w%]")


def text_prefix(payload):
    for index in range(0, len(payload) - 1, 2):
        if payload[index:index + 2] == b"\0\0":
            return payload[:index].decode("utf-16-le")
    raise ValueError("Texto sem terminador UTF-16.")


def import_pc_strings(xbox, original, translated):
    changes = {}
    counts = Counter()
    for name, entry in original.by_name.items():
        if entry["type"] != 0:
            continue
        targets = (translated.by_name.get(name), xbox.by_name.get(name))
        if any(not target or target["id"] != entry["id"] or target["type"] != 0 for target in targets):
            counts["revisar_id"] += 1
            continue
        translated_entry, xbox_entry = targets
        try:
            english = text_prefix(original.payload(entry))
            brazilian = text_prefix(translated.payload(translated_entry))
            if english == brazilian:
                continue
            brazilian = brazilian.rstrip(" ") + english[len(english.rstrip(" ")):]
            if english == brazilian:
                counts["so_espacos"] += 1
                continue
            if xbox.payload(xbox_entry) == b"" or text_prefix(xbox.payload(xbox_entry)) != english:
                counts["revisar_texto_xbox"] += 1
                continue
            if xbox.decode(name)["tags"]:
                counts["revisar_marcas"] += 1
                continue
        except (ValueError, struct.error):
            counts["revisar_formato"] += 1
            continue
        if PLACEHOLDER.findall(english) != PLACEHOLDER.findall(brazilian):
            counts["revisar_marcadores"] += 1
            continue
        changes[name] = brazilian
    for reason, count in sorted(counts.items()):
        print(f"{reason}: {count}")
    return changes


def build_test_bank(image_path, pc_original, pc_translation):
    sys.path.insert(0, str(XRECOMP))
    sys.path.insert(0, str(FABLE_DECOMP / "tools"))
    from tools.xiso.xdvdfs import Xiso
    from text_build import TextBank

    with Xiso(image_path) as image:
        xbe = image.find("default.xbe")
        entry = image.find("text.biz", BANK_DIRECTORY)
        if xbe is None or entry is None:
            raise ValueError("O executável ou o banco inglês não foi encontrado na imagem.")
        if hashlib.sha256(image.read(xbe)).hexdigest() != XBE_SHA256:
            raise ValueError("O executável não corresponde à revisão europeia do Jogo 4.")
        compressed = image.read(entry)

    if compressed[:4] != b"biz!":
        raise ValueError("O banco de texto deve estar no formato BIZ.")
    original = zlib.decompress(compressed[8:])
    if len(original) != struct.unpack_from("<I", compressed, 4)[0]:
        raise ValueError("O tamanho descompactado do banco não confere.")
    if hashlib.sha256(original).hexdigest() != BANK_SHA256:
        raise ValueError("O banco inglês não corresponde à revisão validada.")

    with tempfile.TemporaryDirectory() as temporary:
        source = Path(temporary) / "source.big"
        source.write_bytes(original)
        bank = TextBank(source)
        if bank.rebuild() != original:
            raise ValueError("A remontagem sem edições alterou o banco original.")
        changes = SUBTITLES
        if pc_original and pc_translation:
            changes = import_pc_strings(bank, TextBank(pc_original), TextBank(pc_translation))
            if not changes:
                raise ValueError("A comparação não encontrou textos compatíveis para importar.")
        for name, text in changes.items():
            if bank.decode(name)["tags"]:
                raise ValueError(f"A entrada {name} exige remapeamento das marcas de diálogo.")
            bank.set_text(name, text=text)

        rebuilt = bank.rebuild()
        check_path = Path(temporary) / "check.big"
        check_path.write_bytes(rebuilt)
        check = TextBank(check_path)
        if len(bank.entries) != len(check.entries):
            raise ValueError("A quantidade de registros mudou durante a remontagem.")
        for entry, result in zip(bank.entries, check.entries, strict=True):
            name = entry["name"]
            for field, value in entry.items():
                if field not in {"offset", "size", "rec_off"} and result[field] != value:
                    raise ValueError(f"A remontagem mudou os metadados de {name}.")
            if name in changes:
                if check.decode(name) != (bank.decode(name) | {"content": changes[name]}):
                    raise ValueError(f"A tradução ou os metadados de {name} não conferem.")
            elif bank.payload(entry) != check.payload(result):
                raise ValueError(f"Uma entrada fora do teste foi alterada: {name}.")

    packed = b"biz!" + struct.pack("<I", len(rebuilt)) + zlib.compress(rebuilt, level=9)
    if zlib.decompress(packed[8:]) != rebuilt:
        raise ValueError("A embalagem BIZ não preservou o banco editado.")
    return packed, len(changes)


def build_test_image(image_path, output_path, packed):
    from tools.xiso.xdvdfs import SECTOR, Xiso

    with Xiso(image_path) as image:
        directory = image.find("English", "Data/lang")
        entry = image.find("text.biz", BANK_DIRECTORY)
        allocated = (entry.size + SECTOR - 1) // SECTOR * SECTOR
        bank_sector = entry.sector
        if len(packed) > allocated:
            # Keep this revision's disc layout. The last MiB is left intact.
            sectors = (image_path.stat().st_size - image.base) // SECTOR
            required = (len(packed) + SECTOR - 1) // SECTOR
            bank_sector = sectors - 512 - required
            paths = [""]
            end = image.root_sector + (image.root_size + SECTOR - 1) // SECTOR
            while paths:
                path = paths.pop()
                for item in image.listdir(path):
                    end = max(end, item.sector + (item.size + SECTOR - 1) // SECTOR)
                    if item.is_dir:
                        paths.append(f"{path}/{item.name}".lstrip("/"))
            with image_path.open("rb") as stream:
                if bank_sector < end:
                    raise ValueError("A imagem não tem espaço livre suficiente no final do disco.")
                stream.seek(image.base + bank_sector * SECTOR)
                if stream.read(required * SECTOR) != bytes(required * SECTOR):
                    raise ValueError("A região reservada para o banco precisa conter apenas preenchimento zero.")
        filename = entry.name.encode("ascii")
        record = struct.pack("<IIBB", entry.sector, entry.size, entry.attributes, len(filename)) + filename
        entries = image.read(directory)
        record_offset = entries.find(record)
        if (
            record_offset < 4
            or record_offset % 4 != 0
            or entries.find(record, record_offset + 1) != -1
        ):
            raise ValueError("O registro do banco não pôde ser localizado de forma inequívoca.")
        entry_offset = image.base + directory.sector * SECTOR + record_offset
        bank_offset = image.base + bank_sector * SECTOR

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output_path.parent) as temporary:
        copied = Path(temporary) / "subtitle-test.iso"
        shutil.copyfile(image_path, copied)
        with copied.open("r+b") as stream:
            stream.seek(bank_offset)
            stream.write(packed)
            stream.seek(entry_offset)
            stream.write(struct.pack("<II", bank_sector, len(packed)))
        with Xiso(copied) as image:
            if image.read(image.find("text.biz", BANK_DIRECTORY)) != packed:
                raise ValueError("A imagem de teste não contém o banco editado.")
            if hashlib.sha256(image.read(image.find("default.xbe"))).hexdigest() != XBE_SHA256:
                raise ValueError("O executável mudou durante a preparação da imagem.")
        if os.name == "nt":
            copied.rename(output_path)
        else:
            os.link(copied, output_path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path, help="XISO europeia limpa")
    parser.add_argument("output", type=Path, help="arquivo text.biz de destino")
    parser.add_argument("--xiso-output", type=Path, help="cópia opcional para rodar no xemu")
    parser.add_argument("--pc-original", type=Path, help="text.big original de Windows")
    parser.add_argument("--pc-translation", type=Path, help="text.big traduzido de Windows")
    args = parser.parse_args()
    if bool(args.pc_original) != bool(args.pc_translation):
        parser.error("Informe --pc-original e --pc-translation juntos.")
    packed, changed = build_test_bank(args.image, args.pc_original, args.pc_translation)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    if args.output.exists():
        if args.output.read_bytes() != packed:
            raise FileExistsError(f"Já existe um banco diferente em {args.output}.")
    else:
        with args.output.open("xb") as stream:
            stream.write(packed)
    print(f"{changed} textos alterados em {args.output}")
    if args.xiso_output:
        if args.xiso_output.exists():
            raise FileExistsError(f"Já existe uma imagem em {args.xiso_output}.")
        build_test_image(args.image, args.xiso_output, packed)
        print(f"XISO de teste em {args.xiso_output}")


if __name__ == "__main__":
    main()
