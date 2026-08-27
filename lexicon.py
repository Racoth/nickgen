# -*- coding: utf-8 -*-
"""Морфемы и правила сборки имён.

Данные отделены от логики: чтобы расширить словарь или добавить фракцию,
правится только этот файл, nickgen.py трогать не нужно.

Структура:
    UNIVERSES[universe]["factions"][faction]["lects"] -> список говоров.

Говор (lect) — набор морфем плюс правила их склейки. Все морфемы хранятся
в нижнем регистре, заглавная буква ставится при выводе.

Ключи говора:
    kind        "morphemes" (сборка из частей) или "symmetric" (алетийские
                имена с зеркальным каркасом согласных)
    weight      относительная частота говора внутри фракции
    prefix/medial/suffix   морфемы по позициям
    patterns    (вес, кортеж слотов) — из каких слотов собирается основа
    links       гласные-связки, вставляемые в тяжёлый стык согласных
    doubles     удвоения согласных, разрешённые на стыке
    forms       (вес, шаблон) — что выводится: {core}, {house}, {title}, {epithet}
    house/epithet   {"prefix": [...], "suffix": [...]} для второго слова
    titles      слова-титулы для шаблона {title}
"""

VOWELS = "aeiouy"

# Диграфы считаются одним звуком: иначе "th" в "Thalion" выглядит как кластер
# из двух согласных и правила стыка срабатывают там, где не надо.
DIGRAPHS = ("th", "dh", "sh", "ch", "kh", "gh", "zh", "ph", "ng", "qu")

# Имена персонажей: генератор не должен их выдавать — иначе это не генерация,
# а цитирование. Список неполный по определению, он ловит частые совпадения.
CANON = frozenset("""
aragorn arwen balin beregond bilbo bombur boromir celeborn celebrimbor denethor
dwalin elendil elrond eomer eowyn eorl faramir feanor fingolfin fingon finrod
frodo galadriel gandalf gimli gloin glorfindel gollum grima haldir hurin isildur
legolas luthien maedhros maeglin melkor meriadoc morgoth nienna pippin radagast
samwise saruman sauron shelob smaug thengel theoden thingol thorin thranduil
turgon turin ungoliant ugluk shagrat gorbag grishnakh azog bolg lugburz
arya bran brienne bronn catelyn cersei daenerys davos drogo eddard gendry gregor
hodor jaime joffrey jojen jon jorah loras lyanna margaery melisandre missandei
mance meera myrcella oberyn olenna petyr podrick quaithe renly rhaegar rickon
robb robert roose samwell sandor sansa shae stannis theon tommen tyrion tywin
varys viserys walder yara ygritte tormund orell styr karsi dalla rattleshirt
adolin dalinar elhokar eshonai jasnah kaladin moash navani renarin rlain
rysn sadeas shallan shallash sigzil szeth taravangian teft venli
breeze clubs demoux dockson elend hammond kelsier marsh sazed spook straff
tindwyl vaht wayne steris marasi harmony ruin preservation
""".split())


# Случайная склейка морфем изредка выдаёт грубость (sh- + -ithesh), а никнейм
# с ней не годится ни для игры, ни для форума.
BLOCKED = (
    "shit", "fuck", "fuk", "cunt", "cock", "dick", "piss", "rape", "slut",
    "whore", "nigg", "nigr", "fagg", "penis", "vagin", "turd", "puss",
)


UNIVERSES = {
    # ------------------------------------------------------------------ Толкин
    "tolkien": {
        "label": "Толкин — Средиземье (Сильмариллион, Властелин колец)",
        "factions": {
            "elf": {
                "label": "Эльфы (синдарин, квенья)",
                "lects": [
                    {
                        "name": "sindarin",
                        "weight": 6,
                        "links": "aeio",
                        "doubles": ("ll", "nn", "rr", "ss"),
                        "prefix": [
                            "ael", "aeg", "amar", "amon", "an", "ar", "bel", "bere",
                            "cel", "celeb", "cir", "cur", "dae", "dor", "ecth", "edr",
                            "el", "elen", "ered", "fal", "fim", "fin", "gal", "gil",
                            "glor", "hal", "hir", "ith", "lin", "lith", "mae", "mel",
                            "mith", "nim", "nel", "orod", "ost", "pel", "rian", "rom",
                            "sil", "tal", "thal", "thar", "thin", "tir", "tur", "ur",
                            "val", "vor",
                        ],
                        "medial": [
                            "ad", "ael", "an", "ar", "edh", "el", "en", "eth", "ia",
                            "il", "in", "ir", "on", "or", "ui", "uin",
                        ],
                        "suffix": [
                            "bor", "dir", "dor", "dring", "duin", "eth", "gal", "gil",
                            "iel", "ion", "lad", "las", "lin", "mir", "nor", "orn",
                            "ost", "rain", "ras", "riel", "rond", "thel", "thil",
                            "thien", "uil", "wen", "weth",
                        ],
                        "patterns": [(6, ("prefix", "suffix")),
                                     (4, ("prefix", "medial", "suffix"))],
                        "forms": [(1, "{core}")],
                    },
                    {
                        "name": "quenya",
                        "weight": 4,
                        "links": "aei",
                        "doubles": ("ll", "ss", "nn", "rr", "tt"),
                        "prefix": [
                            "al", "ambar", "anar", "ar", "cal", "curu", "ea", "el",
                            "elen", "fea", "finw", "hyar", "il", "ing", "isil", "lom",
                            "lor", "mal", "man", "mel", "nar", "nen", "num", "ol",
                            "orme", "osto", "quen", "sil", "sul", "tar", "tel", "tin",
                            "val", "var", "yav",
                        ],
                        "medial": ["ai", "an", "ar", "en", "il", "in", "ta", "va", "ya"],
                        "suffix": [
                            "cano", "dil", "dur", "mir", "ndil", "ndur", "nen", "no",
                            "quen", "rin", "rion", "sse", "tar", "tur", "vane", "wen",
                            "ya", "ion", "ndo", "wine",
                        ],
                        "patterns": [(5, ("prefix", "suffix")),
                                     (5, ("prefix", "medial", "suffix"))],
                        "forms": [(1, "{core}")],
                    },
                ],
            },
            "man": {
                "label": "Люди (Рохан, Гондор)",
                "lects": [
                    {
                        "name": "rohan",
                        "weight": 5,
                        "links": "ae",
                        "doubles": ("ll", "nn", "ff", "rr"),
                        "prefix": [
                            "aeld", "beorn", "ceorl", "deor", "eo", "ercen", "elf",
                            "fast", "frea", "gam", "grim", "guth", "hama", "heor",
                            "heru", "hild", "leof", "ord", "sig", "theod", "wid",
                            "wine", "wul", "aed", "brego", "folc", "hare",
                        ],
                        "medial": ["a", "e", "wi", "he", "el"],
                        "suffix": [
                            "bald", "burg", "drad", "fast", "gar", "gils", "helm",
                            "herd", "laf", "mund", "red", "ric", "stan", "thain",
                            "wine", "wyn", "wold", "gyth", "hild",
                        ],
                        "patterns": [(8, ("prefix", "suffix")),
                                     (2, ("prefix", "medial", "suffix"))],
                        "forms": [(1, "{core}")],
                    },
                    {
                        "name": "gondor",
                        "weight": 5,
                        "links": "aei",
                        "doubles": ("ll", "nn", "rr", "ss"),
                        "prefix": [
                            "ana", "ara", "bara", "bel", "cast", "cir", "dene",
                            "ecthe", "elend", "ereg", "falas", "faram", "hallas",
                            "hur", "imra", "isil", "mal", "min", "orome", "pelar",
                            "tarost", "turgo", "vor", "beleg", "hallo",
                        ],
                        "medial": ["la", "be", "ri", "do", "tha", "va", "no"],
                        "suffix": [
                            "dil", "dur", "gorn", "hil", "hir", "mir", "ndil", "ndur",
                            "nel", "rion", "ras", "thor", "tir", "wen", "thil", "gon",
                        ],
                        "patterns": [(6, ("prefix", "suffix")),
                                     (4, ("prefix", "medial", "suffix"))],
                        "forms": [(1, "{core}")],
                    },
                ],
            },
            "dwarf": {
                "label": "Гномы (кхуздул)",
                "lects": [
                    {
                        "name": "khuzdul",
                        "weight": 1,
                        "links": "aui",
                        "doubles": ("kk", "zz", "rr", "nn", "dd", "bb"),
                        "prefix": [
                            "bar", "baraz", "bund", "dol", "dur", "fund", "gab",
                            "gim", "grum", "khaz", "khel", "kib", "mah", "nar", "naz",
                            "nul", "sig", "tharkh", "thrak", "thor", "uzb", "vig",
                            "zir", "zur", "dwal", "bof", "bif",
                        ],
                        "medial": ["ad", "ak", "dum", "in", "ib", "ok", "ul", "un", "uz"],
                        "suffix": [
                            "ain", "ar", "bar", "brok", "din", "dul", "dum", "fur",
                            "gar", "gath", "in", "kar", "li", "nar", "oin", "orin",
                            "rin", "thek", "tor", "ul", "um", "undin", "ur", "zad",
                        ],
                        "patterns": [(7, ("prefix", "suffix")),
                                     (3, ("prefix", "medial", "suffix"))],
                        "forms": [(1, "{core}")],
                    },
                ],
            },
            "orc": {
                "label": "Орки (чёрное наречие)",
                "lects": [
                    {
                        "name": "black-speech",
                        "weight": 1,
                        "links": "uao",
                        "doubles": ("kk", "gg", "zz", "rr", "nn"),
                        "prefix": [
                            "bol", "ghash", "gor", "grish", "guld", "krak", "lag",
                            "lug", "mau", "mor", "muz", "nar", "rad", "shag", "shar",
                            "sna", "thrug", "ug", "uf", "ur", "yag", "zog", "gash",
                            "murz", "skab",
                        ],
                        "medial": ["ag", "ak", "bu", "na", "ol", "uk", "ur", "uz"],
                        "suffix": [
                            "bag", "buz", "dush", "gash", "ghul", "gnak", "grat",
                            "hai", "luk", "mak", "nak", "rat", "shak", "snaga",
                            "thrak", "uk", "ush", "zug", "durb", "gul",
                        ],
                        "patterns": [(7, ("prefix", "suffix")),
                                     (3, ("prefix", "medial", "suffix"))],
                        "forms": [(7, "{core}"), (3, "{core} {epithet}")],
                        "epithet": {
                            "prefix": ["blood", "skull", "bone", "fang", "ash", "iron",
                                       "black", "gut", "eye", "throat"],
                            "suffix": ["splitter", "gnawer", "breaker", "licker",
                                       "biter", "ripper", "crusher", "eater", "taker"],
                        },
                    },
                ],
            },
        },
    },

    # ------------------------------------------------------------------ Мартин
    "martin": {
        "label": "Мартин — Песнь Льда и Пламени",
        "factions": {
            "westeros": {
                "label": "Вестерос (имя и дом)",
                "lects": [
                    {
                        "name": "northern",
                        "weight": 5,
                        "links": "ae",
                        "doubles": ("ll", "nn", "rr", "tt", "dd"),
                        "prefix": [
                            "ar", "beny", "berr", "bran", "cregg", "dona", "edd",
                            "gawe", "hall", "har", "hos", "jor", "karl", "lya",
                            "mord", "ond", "rick", "rodr", "serv", "tor", "torr",
                            "wal", "wyl", "bene", "cass", "jonn",
                        ],
                        "medial": ["e", "a", "o", "en", "el"],
                        "suffix": [
                            "ard", "arn", "dan", "ell", "en", "gar", "ick", "ik",
                            "in", "is", "ley", "mund", "on", "or", "ric", "rick",
                            "ryn", "wyn", "ah", "eth",
                        ],
                        "patterns": [(8, ("prefix", "suffix")),
                                     (2, ("prefix", "medial", "suffix"))],
                        "forms": [(8, "{core} {house}"), (2, "{core}")],
                        "house": {
                            "prefix": ["ash", "black", "bry", "cald", "corb", "dray",
                                       "fen", "grey", "har", "hight", "kest", "lyd",
                                       "marb", "mor", "rav", "red", "ryd", "stone",
                                       "storm", "thorn", "vale", "west", "wyn"],
                            "suffix": ["bane", "brook", "crest", "ford", "gate",
                                       "hall", "hollow", "marsh", "mere", "mont",
                                       "moor", "ridge", "water", "well", "wood",
                                       "worth", "mark", "holt", "fell"],
                        },
                    },
                    {
                        "name": "andal",
                        "weight": 5,
                        "links": "aei",
                        "doubles": ("ll", "nn", "rr", "ss", "tt"),
                        "prefix": [
                            "aeg", "alli", "bael", "cort", "dael", "elyn", "gerol",
                            "hos", "joff", "lore", "lyon", "mala", "myr", "ott",
                            "perr", "quen", "ral", "rob", "serr", "tyw", "val",
                            "wyll", "mer", "cely", "dess",
                        ],
                        "medial": ["a", "i", "an", "el", "ri", "os"],
                        "suffix": [
                            "ana", "ard", "elle", "ery", "essa", "in", "is", "ion",
                            "mar", "mund", "nor", "os", "rion", "ryn", "sander",
                            "tor", "wyn", "yce", "ella", "ise",
                        ],
                        "patterns": [(7, ("prefix", "suffix")),
                                     (3, ("prefix", "medial", "suffix"))],
                        "forms": [(8, "{core} {house}"), (2, "{core}")],
                        "house": {
                            "prefix": ["ash", "black", "bry", "cald", "corb", "dray",
                                       "fen", "grey", "har", "hight", "kest", "lyd",
                                       "marb", "mor", "rav", "red", "ryd", "stone",
                                       "storm", "thorn", "vale", "west", "wyn"],
                            "suffix": ["bane", "brook", "crest", "ford", "gate",
                                       "hall", "hollow", "marsh", "mere", "mont",
                                       "moor", "ridge", "water", "well", "wood",
                                       "worth", "mark", "holt", "fell"],
                        },
                    },
                ],
            },
            "essos": {
                "label": "Эссос (валирийцы, дотракийцы, браавосцы)",
                "lects": [
                    {
                        "name": "valyrian",
                        "weight": 4,
                        "links": "aey",
                        "doubles": ("ll", "ss", "rr", "nn"),
                        "prefix": [
                            "aeg", "aer", "bael", "dae", "dara", "elae", "gael",
                            "hae", "jae", "lae", "mael", "nae", "rhae", "saer",
                            "vae", "val", "vise", "vhag", "zae", "aemo", "baelo",
                        ],
                        "medial": ["ga", "ly", "na", "ri", "se", "ne", "mo", "no"],
                        "suffix": [
                            "gar", "gon", "lla", "lys", "mion", "mon", "nys", "nyra",
                            "rax", "rion", "rys", "sar", "sys", "tor", "xes", "ys",
                            "nor", "mar", "nyx",
                        ],
                        "patterns": [(6, ("prefix", "suffix")),
                                     (4, ("prefix", "medial", "suffix"))],
                        "forms": [(6, "{core}"), (4, "{core} {house}")],
                        "house": {
                            "prefix": ["targ", "velar", "cela", "belae", "qohor",
                                       "vaela", "maeg", "tyra", "aeri", "dracar"],
                            "suffix": ["yen", "ion", "ys", "aryen", "oth", "ax",
                                       "aryon", "ael"],
                        },
                    },
                    {
                        "name": "dothraki",
                        "weight": 3,
                        "links": "aoi",
                        "doubles": ("zz", "qq", "rr", "ll", "nn", "kk"),
                        "prefix": [
                            "aggo", "chal", "cohol", "dhaz", "dro", "haggo", "irr",
                            "jhak", "jhaq", "jom", "kov", "mago", "moro", "ogo",
                            "qot", "rakh", "rhog", "vez", "zek", "zho", "khor",
                        ],
                        "medial": ["aq", "azh", "ha", "qo", "zh", "os"],
                        "suffix": [
                            "go", "kho", "nno", "qo", "rro", "sso", "ven", "zo",
                            "zzo", "dan", "thar", "kar", "nak", "vi",
                        ],
                        "patterns": [(7, ("prefix", "suffix")),
                                     (3, ("prefix", "medial", "suffix"))],
                        "forms": [(5, "{title} {core}"), (5, "{core}")],
                        "titles": ["khal", "ko", "jaqqa", "kho", "khalakka", "rakh"],
                    },
                    {
                        "name": "braavosi",
                        "weight": 3,
                        "links": "aei",
                        "doubles": ("ll", "zz", "ss", "rr", "tt"),
                        "prefix": [
                            "ari", "bella", "ferre", "gio", "luco", "mero", "neste",
                            "orbe", "pren", "sala", "syr", "tere", "uman", "vale",
                            "zorse", "tycho", "fera", "moro",
                        ],
                        "medial": ["a", "i", "en", "ol", "ta"],
                        "suffix": [
                            "dane", "ella", "io", "ino", "ora", "oro", "ris", "sio",
                            "tessa", "tio", "zzo", "dro", "mo", "nis", "vio",
                        ],
                        "patterns": [(7, ("prefix", "suffix")),
                                     (3, ("prefix", "medial", "suffix"))],
                        "forms": [(1, "{core}")],
                    },
                ],
            },
            "wildling": {
                "label": "Одичалые (имя и прозвище)",
                "lects": [
                    {
                        "name": "free-folk",
                        "weight": 1,
                        "links": "ae",
                        "doubles": ("ll", "rr", "nn", "tt", "gg"),
                        "prefix": [
                            "bar", "craw", "dal", "gar", "harl", "ig", "kar", "lob",
                            "mag", "munn", "orr", "ryk", "sig", "sty", "torm", "var",
                            "ygr", "wull", "hal", "sken", "brog",
                        ],
                        "medial": ["a", "o", "en", "ar"],
                        "suffix": [
                            "itte", "und", "ell", "si", "la", "ba", "ig", "nar",
                            "rik", "sk", "tha", "ver", "wyn", "ash", "ga", "orn",
                        ],
                        "patterns": [(8, ("prefix", "suffix")),
                                     (2, ("prefix", "medial", "suffix"))],
                        "forms": [(6, "{core} {epithet}"), (4, "{core}")],
                        "epithet": {
                            "prefix": ["bear", "bone", "crow", "frost", "ice",
                                       "night", "rattle", "snow", "stone", "thorn",
                                       "weeping", "wolf", "winter", "elk", "spear"],
                            "suffix": ["claw", "killer", "fang", "tongue", "walker",
                                       "hand", "eye", "shirt", "tooth", "breaker",
                                       "howler", "born", "singer"],
                        },
                    },
                ],
            },
        },
    },

    # --------------------------------------------------------------- Сандерсон
    "sanderson": {
        "label": "Сандерсон — Космер (Архив Буресвета, Рождённый туманом)",
        "factions": {
            "roshar": {
                "label": "Рошар (алетийцы, тайленцы)",
                "lects": [
                    {
                        # Алетийцы ценят симметрию: каркас согласных читается
                        # одинаково с обеих сторон (Navani: n-v-n).
                        "name": "alethi",
                        "kind": "symmetric",
                        "weight": 6,
                        "onsets": ["n", "v", "l", "sh", "d", "r", "k", "t", "m", "h",
                                   "j", "s", "b", "z", "g", "th"],
                        "vowels": "aeiou",
                        "frames": [(6, 3), (4, 4)],
                        "final_vowel": 0.55,
                        "forms": [(5, "{core}"), (5, "{core} {house}")],
                        "house": {
                            "prefix": ["kho", "sad", "tan", "vam", "bet", "rus",
                                       "ala", "sen", "dav", "hat", "ris", "ven",
                                       "roi", "thal"],
                            "suffix": ["lin", "eas", "ath", "ari", "adh", "avar",
                                       "ar", "an", "esh", "aran"],
                        },
                    },
                    {
                        "name": "thaylen",
                        "weight": 4,
                        "links": "aeu",
                        "doubles": ("ll", "nn", "ss", "zz"),
                        "prefix": [
                            "ash", "chana", "fen", "gaz", "kaz", "nan", "nikl",
                            "rys", "shu", "tho", "vst", "yez", "zawf", "hal", "vor",
                            "tez", "aza",
                        ],
                        "medial": ["a", "i", "u", "el", "ka"],
                        "suffix": [
                            "adin", "ali", "dan", "ini", "na", "nar", "ok", "olo",
                            "rah", "ta", "tha", "vi", "zar", "im", "en",
                        ],
                        "patterns": [(6, ("prefix", "suffix")),
                                     (4, ("prefix", "medial", "suffix"))],
                        "forms": [(1, "{core}")],
                    },
                ],
            },
            "scadrial": {
                "label": "Скадриал (терисийцы, скаа, знать)",
                "lects": [
                    {
                        "name": "terris",
                        "weight": 3,
                        "links": "aei",
                        "doubles": ("ll", "nn", "ss", "dd"),
                        "prefix": [
                            "bala", "fara", "goro", "haddek", "jaff", "kwa", "naze",
                            "rash", "saze", "tath", "vedl", "yoma", "vasi", "tenn",
                            "kest",
                        ],
                        "medial": ["a", "e", "i", "ul", "ar"],
                        "suffix": [
                            "ed", "en", "ek", "ith", "or", "ur", "an", "eth", "in",
                            "aan", "ish", "ad",
                        ],
                        "patterns": [(6, ("prefix", "suffix")),
                                     (4, ("prefix", "medial", "suffix"))],
                        "forms": [(1, "{core}")],
                    },
                    {
                        "name": "skaa",
                        "weight": 4,
                        "links": "aeo",
                        "doubles": ("ll", "tt", "nn", "ss"),
                        "prefix": [
                            "bre", "cla", "dem", "ham", "ors", "ped", "ren", "sput",
                            "tin", "tuk", "dock", "clu", "gor", "hazek", "mistr",
                        ],
                        "medial": ["a", "o", "en", "ir"],
                        "suffix": [
                            "eze", "in", "ley", "on", "ser", "ton", "ver", "ig",
                            "ock", "us", "an", "ith",
                        ],
                        "patterns": [(8, ("prefix", "suffix")),
                                     (2, ("prefix", "medial", "suffix"))],
                        "forms": [(1, "{core}")],
                    },
                    {
                        "name": "noble",
                        "weight": 3,
                        "links": "aei",
                        "doubles": ("ll", "nn", "ss", "tt"),
                        "prefix": [
                            "ana", "cett", "elar", "hast", "jast", "lek", "mar",
                            "rade", "ten", "val", "yom", "cala", "dema", "erik",
                        ],
                        "medial": ["a", "i", "el", "or", "ri"],
                        "suffix": [
                            "ana", "elle", "iel", "ine", "ius", "ora", "ren", "sin",
                            "ter", "eau", "on",
                        ],
                        "patterns": [(6, ("prefix", "suffix")),
                                     (4, ("prefix", "medial", "suffix"))],
                        "forms": [(8, "{core} {house}"), (2, "{core}")],
                        "house": {
                            "prefix": ["casu", "deve", "elar", "erik", "haught",
                                       "lek", "reno", "teki", "urbe", "ven", "hast",
                                       "sure"],
                            "suffix": ["iel", "aux", "ell", "ure", "ony", "ir",
                                       "or", "ain", "eux"],
                        },
                    },
                ],
            },
        },
    },
}
