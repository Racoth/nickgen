#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Генератор никнеймов по мотивам Толкина, Мартина и Сандерсона.

Имена собираются процедурно из морфем: словарь каждой фракции задаёт корни,
окончания и правила их склейки, поэтому на выходе получаются новые слова,
звучащие как язык своего мира, а не перетасованные имена персонажей.

    python nickgen.py -u tolkien -f elf -n 20
    python nickgen.py --list
    python nickgen.py --parts        # показать, из чего собрано имя
"""

import argparse
import random
import re
import sys

from lexicon import BLOCKED, CANON, DIGRAPHS, UNIVERSES, VOWELS

MIN_WORD = 3
MAX_WORD = 16
MAX_NAME = 26

# Внутри морфемы кластер вроде "str" допустим, четыре согласных подряд — уже нет.
_TOO_MANY_CONSONANTS = re.compile(r"[^" + VOWELS + r"]{4}")
_TOO_MANY_VOWELS = re.compile(r"[" + VOWELS + r"]{4}")


# --------------------------------------------------------------------- фонетика

def _fold(word):
    """Свернуть диграфы в один символ, чтобы "th" считалось одним звуком."""
    folded = word.lower()
    for digraph in DIGRAPHS:
        folded = folded.replace(digraph, "\x01")
    return folded


def _run(folded, from_end, vowels):
    """Длина цепочки гласных (vowels=True) или согласных на краю слова."""
    count = 0
    for char in (reversed(folded) if from_end else folded):
        if (char in VOWELS) != vowels:
            break
        count += 1
    return count


def _attach(segments, morph, slot, lect, rng):
    """Приклеить морфему к основе, сгладив стык.

    Основа хранится списком сегментов ({"text", "slot"}), а не строкой: так
    видно, из чего собрано имя, — это показывает и веб-страница, и --parts.
    """
    if not segments:
        return [{"text": morph, "slot": slot}]

    left = "".join(part["text"] for part in segments)
    tail = left[-1].lower()

    if morph and tail == morph[0].lower():
        doubled_ok = (tail + tail) in lect.get("doubles", ())
        if tail in VOWELS or not doubled_ok:
            morph = morph[1:]           # gilo + oth -> giloth, thar + ras -> tharas

    # Три и больше согласных на стыке — вставляем гласную-связку.
    link = ""
    tail_consonants = _run(_fold(left), True, False)
    if morph and tail_consonants and tail_consonants + _run(_fold(morph), False, False) > 2:
        link = rng.choice(lect.get("links", "ae"))

    # Зияние из трёх и больше гласных подряд — срезаем начало морфемы.
    while len(morph) > 1 and not link and \
            _run(_fold(left), True, True) + _run(_fold(morph), False, True) > 2:
        morph = morph[1:]

    if link:
        segments.append({"text": link, "slot": "link"})
    if morph:
        segments.append({"text": morph, "slot": slot})
    return segments


# ------------------------------------------------------------------- генерация

def _weighted(rng, options):
    """Выбрать значение из списка пар (вес, значение)."""
    total = sum(weight for weight, _ in options)
    roll = rng.uniform(0, total)
    upto = 0.0
    for weight, value in options:
        upto += weight
        if roll <= upto:
            return value
    return options[-1][1]


def _build_morphemes(rng, lect):
    """Основа из морфем: корень + (срединная часть) + окончание."""
    segments = []
    for slot in _weighted(rng, lect["patterns"]):
        segments = _attach(segments, rng.choice(lect[slot]), slot, lect, rng)
    return segments


def _build_symmetric(rng, lect):
    """Алетийская основа: каркас согласных зеркален (n-v-n, sh-l-l-sh)."""
    size = _weighted(rng, lect["frames"])
    first = rng.choice(lect["onsets"])
    second = rng.choice([c for c in lect["onsets"] if c != first])
    frame = [first, second, first] if size == 3 else [first, second, second, first]

    segments = [{"text": c + rng.choice(lect["vowels"]), "slot": "frame"}
                for c in frame[:-1]]
    last = frame[-1]
    if rng.random() < lect.get("final_vowel", 0.5):
        last += rng.choice(lect["vowels"])
    segments.append({"text": last, "slot": "frame"})
    return segments


def _compound(rng, spec):
    """Составное слово для фамилии или прозвища: black + mere -> Blackmere."""
    left = rng.choice(spec["prefix"])
    right = rng.choice(spec["suffix"])
    if left[-1] == right[0]:
        right = right[1:]
    return [{"text": left, "slot": "prefix"}, {"text": right, "slot": "suffix"}]


def _as_word(segments):
    """Собрать слово из сегментов, подняв первую букву."""
    segments = [dict(part) for part in segments]
    segments[0]["text"] = segments[0]["text"].capitalize()
    return {"text": "".join(part["text"] for part in segments), "segments": segments}


def _render(rng, lect):
    """Собрать имя целиком по одному из шаблонов говора."""
    form = _weighted(rng, lect["forms"])
    words = {}
    if "{core}" in form:
        builder = _build_symmetric if lect.get("kind") == "symmetric" else _build_morphemes
        words["core"] = builder(rng, lect)
    if "{house}" in form:
        words["house"] = _compound(rng, lect["house"])
    if "{epithet}" in form:
        words["epithet"] = _compound(rng, lect["epithet"])
    if "{title}" in form:
        words["title"] = [{"text": rng.choice(lect["titles"]), "slot": "title"}]

    return [_as_word(words[token.strip("{}")]) for token in form.split()]


def _acceptable(name):
    """Отбраковать неудобопроизносимое и совпадения с именами персонажей."""
    if len(name) > MAX_NAME or name.lower() in CANON:
        return False
    for word in name.split():
        if not (MIN_WORD <= len(word) <= MAX_WORD) or not word.isalpha():
            return False
        if word.lower() in CANON:
            return False
        if any(bad in word.lower() for bad in BLOCKED):
            return False
        folded = _fold(word)
        if _TOO_MANY_CONSONANTS.search(folded) or _TOO_MANY_VOWELS.search(folded):
            return False
    return True


# --------------------------------------------------------------- публичное API

def list_factions():
    """[(вселенная, фракция, подпись), ...] — всё, что умеет генератор."""
    return [
        (universe, faction, data["label"])
        for universe, world in UNIVERSES.items()
        for faction, data in world["factions"].items()
    ]


def catalog():
    """Каталог для интерфейсов: вселенные, их подписи и фракции."""
    return [
        {
            "id": universe,
            "label": world["label"],
            "factions": [{"id": faction, "label": data["label"]}
                         for faction, data in world["factions"].items()],
        }
        for universe, world in UNIVERSES.items()
    ]


def _pool(universe, faction):
    """Говоры, из которых будем брать имена, с их весами."""
    if universe is not None and universe not in UNIVERSES:
        raise ValueError(
            "Неизвестная вселенная: %s. Доступны: %s"
            % (universe, ", ".join(sorted(UNIVERSES)))
        )

    worlds = {universe: UNIVERSES[universe]} if universe else UNIVERSES

    if faction is not None:
        available = {f for world in worlds.values() for f in world["factions"]}
        if faction not in available:
            raise ValueError(
                "Неизвестная фракция: %s. Доступны: %s"
                % (faction, ", ".join(sorted(available)))
            )

    pool = []
    for universe_id, world in worlds.items():
        for faction_id, data in world["factions"].items():
            if faction and faction_id != faction:
                continue
            for lect in data["lects"]:
                pool.append((lect.get("weight", 1), (universe_id, faction_id, lect)))
    return pool


def generate_detailed(count=10, universe=None, faction=None, seed=None):
    """Как generate(), но каждое имя — словарь с разбором на морфемы.

    {"name", "universe", "faction", "lect", "words": [{"text", "segments"}]}
    """
    if count < 1:
        raise ValueError("Количество никнеймов должно быть больше нуля")

    rng = random.Random(seed)
    pool = _pool(universe, faction)

    names, seen = [], set()
    for _ in range(count * 200):
        universe_id, faction_id, lect = _weighted(rng, pool)
        words = _render(rng, lect)
        name = " ".join(word["text"] for word in words)
        if not _acceptable(name) or name.lower() in seen:
            continue

        seen.add(name.lower())
        names.append({
            "name": name,
            "universe": universe_id,
            "faction": faction_id,
            "lect": lect.get("name", ""),
            "words": words,
        })
        if len(names) == count:
            return names

    raise RuntimeError(
        "Не удалось набрать %d уникальных имён — словарь фракции слишком мал" % count
    )


def generate(count=10, universe=None, faction=None, seed=None):
    """Вернуть count неповторяющихся никнеймов.

    universe/faction — фильтры (None означает «все»); seed делает выдачу
    воспроизводимой.
    """
    return [item["name"] for item in
            generate_detailed(count=count, universe=universe, faction=faction, seed=seed)]


def explain(item):
    """Разбор имени строкой: gil + orn, связки в скобках."""
    return " | ".join(
        " + ".join("(%s)" % part["text"] if part["slot"] == "link" else part["text"]
                   for part in word["segments"])
        for word in item["words"]
    )


# ---------------------------------------------------------------------- запуск

def _print_catalog():
    for universe, world in UNIVERSES.items():
        print("%-10s %s" % (universe, world["label"]))
        for faction, data in world["factions"].items():
            print("  %-10s %s" % (faction, data["label"]))


def main(argv=None):
    # Подписи фракций и справка — по-русски, а консоль Windows по умолчанию
    # живёт в однобайтовой кодировке и роняет их в мусор.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(
        description="Генератор никнеймов по мотивам Толкина, Мартина и Сандерсона.",
        epilog="Примеры: nickgen.py -u martin -f essos -n 15 | nickgen.py --seed 42",
    )
    parser.add_argument("-u", "--universe", help="tolkien, martin, sanderson")
    parser.add_argument("-f", "--faction", help="elf, dwarf, westeros, roshar, ...")
    parser.add_argument("-n", "--count", type=int, default=10, help="сколько имён (по умолчанию 10)")
    parser.add_argument("--seed", help="зерно для воспроизводимой выдачи")
    parser.add_argument("--parts", action="store_true", help="показать разбор имени на морфемы")
    parser.add_argument("--list", action="store_true", help="показать вселенные и фракции")

    args = parser.parse_args(argv)

    if args.list:
        _print_catalog()
        return 0

    try:
        names = generate_detailed(
            count=args.count,
            universe=args.universe,
            faction=args.faction,
            seed=args.seed,
        )
    except (ValueError, RuntimeError) as error:
        print("Ошибка: %s" % error, file=sys.stderr)
        return 1

    for item in names:
        if args.parts:
            print("%-26s %s [%s]" % (item["name"], explain(item), item["faction"]))
        else:
            print(item["name"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
