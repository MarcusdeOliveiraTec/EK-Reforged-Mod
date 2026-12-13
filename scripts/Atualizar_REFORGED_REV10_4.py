#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Atualizar_REFORGED_REV10_4.py  -  Exiled Kingdoms Reforged 1.5.5 PT-BR
Gera a REV10.4 a partir do APK REV10E2 local, sem embutir recursos do jogo.

Uso no Termux (exemplos):
  python Atualizar_REFORGED_REV10_4.py Reforged_REV10E2_TESTE.apk --verificar
  python Atualizar_REFORGED_REV10_4.py Reforged_REV10E2_TESTE.apk
  python Atualizar_REFORGED_REV10_4.py Reforged_REV10E2_TESTE.apk \
      --keystore ~/reforged.jks --alias reforged

Sem --keystore o script entrega um APK alinhado e NAO assinado, pronto para
assinatura local. A senha da keystore e pedida pelo apksigner; nunca e lida,
gravada ou registrada por este script.

Modulos (todos ativos por padrao, desative com --pular):
  cao_verde   Nome GREEN_DOG em PT-BR (Cao Verde Falante)
  brasao      Solliga deixa de reutilizar flag23 (Whitetower) e passa a flag14
  comercio    Comerciantes itinerantes especializados por faixa de nivel,
              dois especialistas raros novos e nomes PT-BR desses especialistas

Requisitos: Python 3.8+. Para assinar: pkg install apksigner (ou openjdk-17 +
apksigner.jar). Nenhuma dependencia pip.
"""
import argparse, binascii, collections, csv, getpass, hashlib, io, json, os, random
import re, shutil, struct, subprocess, sys, time, zlib, zipfile
from pathlib import Path

REV = "REV10.4"
BASE_SHA256 = "e7d18b553f9792f46b3089d6c70457ae76a35c94beb158da91a21b9bb4d8370f"
BASE_SIZE = 338050882
D = "assets/data/"

# --------------------------------------------------------------------------
# Modulo cao_verde
# --------------------------------------------------------------------------
GREEN_DOG_OLD_PREFIX = "GREEN_DOG\tTalking green dog\tPerro Verde Parlante\t"
GREEN_DOG_PT = "Cão Verde Falante"

# --------------------------------------------------------------------------
# Modulo brasao
# Evidencia: town_solliga e town_whitetower usam flag23; flag11, flag14 e flag25
# existem em flags.pack e nao sao usados por nenhuma faccao. flag14 e a variante
# de flor de lis (mesmo motivo de flag23, cor invertida), por isso e a escolha
# padrao. Pode ser trocada com --brasao-solliga flagNN apos inspecao visual.
# --------------------------------------------------------------------------
SOLLIGA_OLD = "town_solliga\t23\t101,102,103,108\tflag23"
SOLLIGA_FLAG_DEFAULT = "flag14"
FLAGS_LIVRES = ("flag11", "flag14", "flag25")

# --------------------------------------------------------------------------
# Modulo comercio
# Motor (classes.dex REV10E2, analise estatica):
#  - SpawnTable escolhe raridade (co 66%, un 28%, ra 5%, ur 1%; ur->ra->un->co
#    quando nao ha entrada) e sorteia uniformemente entre linhas elegiveis por
#    nivel (minLevel/maxLevel) e condicoes. Faixas de nivel disjuntas mantem a
#    frequencia de cada comerciante identica a original.
#  - Shop(String,String) sorteia cada ID#chance uma vez, na criacao do encontro:
#    incluido se random(1..100) < chance  => probabilidade (chance-1)/100.
#  - Loja tem 20 espacos; itens alem disso sao descartados na ordem da lista.
#  - Compra nao remove o item da loja; venda nao adiciona. Estoque = catalogo
#    sorteado, persistido no save com GameLevelData/MonsterSpawn.
#  - Preco de compra = int(int(valor*mod)*gossip), gossip 1.00..0.91.
#    Venda ao comerciante = int(valor*mod)/4 (inteiro).
# --------------------------------------------------------------------------
# chave: (spawn_id, name_tag, shop_items, shop_modifier, raridade) exatamente como na REV10E2
ORIG = {
    "armorer": ("villager_male_red", "TRAVELLING_ARMORER", "110#30,111#30,112#30,113#30,114#30,121#30,521#30,522#30,523#30,524#30,525#30,531#30,532#30,533#30,534#30,535#30,604#15,703#15,704#15,582#15,122#15,123#15,124#15,125#15,126#15,127#15,128#15,129#15,130#15,131#15,115#10,116#10,117#10,118#10,119#10,580#7,583#7,584#7", "", "co"),
    "alchemist": ("villager_male_blue", "TRAVELLING_ALCHEMIST", "1005#15,1006#15,1007#15,3007#20,3005#20,5016#50,6001#40,6002#40,5001#50,5003#50,5004#50,5005#50,5006#50,5007#50,5008#50,5009#50,5010#50,5011#50,5012#50", "", "un"),
    "shady": ("bandit_male", "SHADY_TRAVELLER", "580#15,583#15,604#15,581#15,584#15,582#15,1005#30,1006#30,1007#30,3005#30,3007#30,5006#30,5007#40,5016#40,6001#20,6002#20", "0.8", "un"),
    "cavist": ("villager_male_blue", "TRAVELLING_CAVIST", "5026#95,5029#95,5037#95,5038#10,10114#70,10115#1", "", "co"),
    "herbalist": ("villager_male_green", "HERBALIST", "2100#95,2101#95,2102#95,2103#95,2104#70,2105#65,10359#55", "", "co"),
}
TABLES = {
    "world/spawntables/roads_varsilia.txt": ["armorer", "alchemist", "shady"],
    "world/spawntables/roads_sorrowland.txt": ["armorer", "alchemist"],
    "world/spawntables/lannegar.txt": ["cavist", "herbalist"],
}

# Faixas: (minLevel, maxLevel, modificador, [(id, chance)]). Ordem = prioridade de
# espaco na loja. Chance segue o formato nativo ID#chance.
ARMORER = [
    (1, 9, "", [  # Aprendiz de estrada: couro reforcado, malha, aco
        (110, 35), (111, 35), (112, 35), (113, 35), (114, 35), (121, 40),
        (105, 30), (106, 30), (107, 30), (108, 30), (109, 30),
        (521, 35), (522, 35), (523, 35), (525, 35), (526, 30), (524, 30), (529, 25), (527, 25),
        (601, 30), (602, 25), (401, 20), (701, 10), (702, 10), (705, 10), (703, 8)]),
    (10, 17, "1.05", [  # Veterano: floresta, abencoada, assassino, aco azul, prata
        (122, 25), (123, 25), (124, 25), (125, 25), (126, 25),
        (127, 20), (128, 20), (129, 20), (130, 20), (131, 20),
        (146, 18), (147, 18), (148, 18), (149, 18), (150, 18), (184, 30), (193, 15),
        (531, 25), (532, 25), (533, 25), (535, 25), (536, 25), (538, 25), (534, 20), (537, 20), (539, 20),
        (703, 20), (704, 20), (603, 25), (700, 15), (406, 15), (582, 12), (584, 12), (604, 12)]),
    (18, 999, "1.10", [  # Mestre: placa, malha de gelo, placa abencoada e thurami, elementais
        (115, 40), (116, 40), (117, 40), (118, 40), (119, 40),
        (163, 25), (164, 25), (165, 25), (157, 20), (158, 20), (159, 20),
        (142, 12), (144, 12), (145, 12), (233, 12), (235, 12), (236, 12), (155, 10), (10283, 15),
        (580, 18), (581, 18), (583, 18), (709, 12), (710, 10), (716, 12), (593, 10), (587, 8), (728, 8)]),
]
ALCHEMIST = [
    (1, 9, "", [
        (5000, 90), (5020, 80), (5001, 60), (5002, 50), (5003, 40), (5004, 40),
        (5008, 35), (5009, 35), (5010, 35), (5011, 35), (5012, 35), (5014, 30),
        (6001, 40), (6002, 30), (5005, 25), (5006, 20), (5007, 20), (1005, 15), (1006, 15), (1007, 15)]),
    (10, 17, "", [
        (5001, 90), (5021, 70), (5016, 50), (5003, 45), (5005, 40), (5006, 35), (5007, 35),
        (5024, 25), (5023, 20), (5015, 20), (5030, 20), (5031, 20), (5032, 20), (5033, 20), (5034, 20),
        (1005, 25), (1006, 25), (1007, 25), (6001, 35), (6002, 30), (6006, 20), (6007, 15), (6010, 15)]),
    (18, 999, "1.05", [
        (5016, 90), (5052, 60), (5023, 40), (5024, 40), (5021, 40), (5050, 20), (10151, 15),
        (10307, 15), (10363, 10), (10804, 10), (10805, 10), (5030, 15), (5031, 15), (5033, 15),
        (6009, 15), (6011, 15), (6008, 12), (6012, 12), (6013, 12), (6001, 30)]),
]
SHADY = [
    (1, 12, "0.8", [
        (5014, 40), (5015, 25), (5006, 35), (5007, 30), (582, 12), (604, 12), (584, 10),
        (1005, 25), (1006, 25), (1007, 25), (3003, 20), (3004, 20), (3010, 15), (3001, 15),
        (6001, 20), (6002, 25), (6003, 10), (5016, 20)]),
    (13, 999, "0.8", [
        (5015, 35), (5017, 10), (10362, 15), (580, 15), (581, 15), (583, 15), (576, 8),
        (3005, 25), (3007, 25), (3008, 25), (3024, 10), (5006, 30), (5007, 35), (5016, 40),
        (6001, 20), (6002, 20), (6004, 10), (15300, 15)]),
]
CAVIST = [(1, 999, "", [
    (5026, 95), (5029, 95), (5037, 95), (5082, 60), (5083, 50), (5084, 40), (5080, 50),
    (10114, 70), (5038, 10), (10115, 1)])]
HERBALIST = [(1, 999, "", [
    (2100, 95), (2101, 95), (2102, 95), (2103, 95), (2104, 70), (2105, 65), (10359, 55),
    (5000, 40), (5040, 30)])]

# Especialistas raros novos (raridade ra: herdam a fatia rara de 5%, mais o 1%
# ultra-raro, que antes caia nas linhas incomuns; sem linhas ra o jogo ja
# rebaixava a escolha). Modificador do mascate garante margem contra revenda a NPC.
PEDDLER = [(1, 999, "1.25", [
    (2001, 40), (2003, 40), (2002, 35), (2004, 35), (2014, 20), (2012, 20), (2013, 16), (2015, 12),
    (1003, 35), (1004, 30), (1014, 30), (10308, 30), (10309, 30), (1016, 20), (10417, 12), (1011, 10),
    (3002, 25), (3010, 20), (4000, 15), (10357, 10)])]
SCRIBE = [
    (1, 11, "1.10", [
        (6001, 60), (6002, 50), (6003, 35), (6006, 35), (6007, 25), (6010, 20), (6014, 12),
        (15300, 25), (15115, 8),
        (15212, 20), (15213, 20), (15200, 20), (15226, 15), (15232, 15), (15236, 15), (15240, 15),
        (15244, 15), (15248, 15), (15256, 12)]),
    (12, 999, "1.10", [
        (6004, 40), (6011, 30), (6009, 20), (6008, 20), (6012, 20), (6013, 20), (6005, 15),
        (15115, 15), (15116, 10), (15117, 5), (15300, 20),
        (15201, 12), (15202, 12), (15203, 12), (15204, 10), (15214, 10), (15216, 10),
        (15227, 10), (15228, 10), (15233, 8), (15237, 8), (15241, 8), (15245, 8), (15249, 8),
        (15257, 8), (15252, 8), (15221, 8), (15222, 8),
        (15205, 5), (15206, 5), (15207, 5), (15215, 5), (15217, 5)]),
]
# Opcional (--incluir-caos-destino): Caos (10% ponto de habilidade) e Destino
# (9% talento) viram progressao compravel. Fora do padrao por decisao economica.
OPT_CAOS_DESTINO = [(15305, 6), (15310, 3)]

NEW_NAMES = {  # tag: (EN, ES, PT)
    "TRAVELLING_PEDDLER": ("Travelling peddler", "Buhonero viajante", "Mascate Viajante"),
    "TRAVELLING_SCRIBE": ("Travelling scribe", "Escriba viajante", "Escriba Viajante"),
}
# Linhas novas: spawn, nome, wander, retrato, conversa, raridade. Usa NPC e retrato
# existentes e a conversa nativa road_merchant (OpenShop#).
NEW_ROWS = {
    "peddler": ("villager_male_purple", "TRAVELLING_PEDDLER", "1", "67", "road_merchant", "ra", PEDDLER),
    "scribe": ("villager_male_green", "TRAVELLING_SCRIBE", "1", "181", "road_merchant", "ra", SCRIBE),
}
NEW_IN_TABLE = {
    "world/spawntables/roads_varsilia.txt": ["peddler", "scribe"],
    "world/spawntables/roads_sorrowland.txt": ["peddler", "scribe"],
}
BANDS = {"armorer": ARMORER, "alchemist": ALCHEMIST, "shady": SHADY, "cavist": CAVIST, "herbalist": HERBALIST}

# Itens que nunca podem entrar em catalogos itinerantes
FORBIDDEN_ONUSE = re.compile(r"GainItem|GainGold|GainTrait|GainSkillPoint|LoseHP#5000|OpenWorldContainer|Travel#", re.I)
FORBIDDEN_IDS = {3039}
RANDOM_POWER = re.compile(r"GainTrait|GainSkillPoint", re.I)
ALLOW_RANDOM_POWER = False  # Anel do Comerciante: +2 gossip, reduz precos de compra
MARGEM_REVENDA = 1.10   # compra minima >= 110% do maior pagamento em conversa
GOSSIP_MIN = 0.91
SHOP_SLOTS = 20

# --------------------------------------------------------------------------
# Utilidades
# --------------------------------------------------------------------------
def log(msg=""):
    print(msg, flush=True)

def sha256_file(p, chunk=1 << 20):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(chunk), b""):
            h.update(b)
    return h.hexdigest()

def sha(b):
    return hashlib.sha256(b).hexdigest()

class TextFile:
    """Texto com BOM e fim de linha preservados linha a linha (a base mistura CRLF e LF)."""
    def __init__(self, raw):
        self.bom = raw.startswith(b"\xef\xbb\xbf")
        text = (raw[3:] if self.bom else raw).decode("utf-8")
        parts = re.split(r"(\r?\n)", text)
        self.lines = parts[0::2]
        self.eols = parts[1::2] + [""]
        crlf = sum(1 for e in self.eols if e == "\r\n")
        self.default_eol = "\r\n" if crlf >= len(self.eols) / 2 else "\n"

    def find(self, content):
        return [k for k, l in enumerate(self.lines) if l == content]

    def replace(self, k, new_lines):
        eol = self.eols[k]
        self.lines[k:k + 1] = new_lines
        self.eols[k:k + 1] = [eol if eol else self.default_eol] * (len(new_lines) - 1) + [eol]

    def append(self, line):
        # insere antes de uma eventual linha vazia final
        k = len(self.lines) - 1 if self.lines[-1] == "" else len(self.lines)
        if k == len(self.lines):
            self.eols[-1] = self.eols[-1] or self.default_eol
            self.lines.append(line); self.eols.append("")
        else:
            if k > 0 and not self.eols[k - 1]:
                self.eols[k - 1] = self.default_eol
            self.lines.insert(k, line); self.eols.insert(k, self.default_eol)

    def encode(self):
        return (b"\xef\xbb\xbf" if self.bom else b"") + "".join(l + e for l, e in zip(self.lines, self.eols)).encode("utf-8")

    def rows(self):
        return [l.split("\t") for l in self.lines[1:] if l.strip()]

def fmt_catalog(entries):
    return ",".join(f"{i}#{c}" for i, c in entries)

# --------------------------------------------------------------------------
# Leitura da base
# --------------------------------------------------------------------------
class Base:
    def __init__(self, apk):
        self.apk = apk
        self.z = zipfile.ZipFile(apk)
        self.names = set(self.z.namelist())

    def read(self, rel):
        return self.z.read(D + rel)

    def items(self):
        rows = self.read("rules/items.txt").decode("utf-8-sig").split("\n")
        it = {}
        for line in rows[1:]:
            c = line.rstrip("\r").split("\t")
            if c and c[0].strip().isdigit():
                c += [""] * (25 - len(c))
                it[int(c[0])] = dict(id=int(c[0]), name=c[1], type=c[2].lower(), value=int(c[8] or 0),
                                     icon=c[9], ontake=c[18], onuse=c[20], classes=c[23], stack=c[24])
        for line in self.read("rules/items_text.txt").decode("utf-8-sig").split("\n")[1:]:
            c = line.rstrip("\r").split("\t")
            if c and c[0].isdigit() and int(c[0]) in it and len(c) > 7:
                it[int(c[0])]["name_pt"] = c[7] or c[1]
        return it

    def atlas_regions(self):
        regs = set()
        for n in self.names:
            if n.startswith(D + "graphics/") and n.endswith(".pack") and "_linear" not in n:
                for line in self.z.read(n).decode("utf-8", "ignore").splitlines():
                    if line and not line.startswith(" ") and ":" not in line and not line.endswith(".png"):
                        regs.add(line.strip())
        return regs

    def conversation_payouts(self):
        """Maior ouro pago por unidade de item em conversas (LoseItem + GainGold)."""
        pay = collections.defaultdict(float)
        pat = re.compile(r'(LoseItems?)#([0-9]+)(?:,([0-9]+))?', re.I)
        for n in self.names:
            if not (n.startswith(D + "conversations/") and n.endswith(".txt")):
                continue
            for line in self.z.read(n).decode("utf-8", "ignore").splitlines():
                g = re.findall(r'GainGold#(\d+)', line, re.I)
                if not g:
                    continue
                gold = max(int(x) for x in g)
                for m in pat.finditer(line):
                    units = int(m.group(3) or 1) if m.group(1).lower() == "loseitems" else 1
                    pay[int(m.group(2))] = max(pay[int(m.group(2))], gold / max(units, 1))
        return pay

    def quest_checked(self):
        ids = set()
        pat = re.compile(r'(playerhasitems?|playerhasntitem|loseitems?)#([0-9][0-9,;: ]*)', re.I)
        for n in self.names:
            if n.startswith(D) and (n.endswith(".txt") or n.endswith(".tmx")):
                for m in pat.finditer(self.z.read(n).decode("utf-8", "ignore")):
                    ids |= set(map(int, re.findall(r"\d+", m.group(2))))
        return ids

    def fixed_shops(self):
        res = []
        for n in self.names:
            if n.startswith(D + "tmx/") and n.endswith(".tmx"):
                t = self.z.read(n).decode("utf-8", "ignore")
                for m in re.finditer(r'<object[^>]*>(.*?)</object>', t, re.S):
                    s = re.search(r'name="shop_items" value="([^"]*)"', m.group(1))
                    if s and s.group(1).strip():
                        md = re.search(r'name="shop_modifier" value="([^"]*)"', m.group(1))
                        ids = [int(x.split("#")[0]) for x in s.group(1).split(",") if x.split("#")[0].strip().isdigit()]
                        res.append(dict(map=n.split("/")[-1], ids=ids, mod=float(md.group(1)) if md and md.group(1).strip() else 1.0))
        return res

    def spawn_shops(self):
        res = []
        for n in sorted(self.names):
            if n.startswith(D + "world/spawntables/") and n.endswith(".txt"):
                for ln, line in enumerate(self.z.read(n).decode("utf-8-sig").split("\n")[1:], 2):
                    c = line.rstrip("\r").split("\t")
                    if len(c) > 7 and c[6].strip():
                        res.append(dict(table=n.split("/")[-1], line=ln, spawn=c[0], name=c[1], mod=c[7].strip(),
                                        rarity=c[9], minL=c[13] if len(c) > 13 else "", maxL=c[14] if len(c) > 14 else "",
                                        entries=[(int(t.split("#")[0]), int(t.split("#")[1]) if "#" in t else 100)
                                                 for t in c[6].strip().split(",")]))
        return res

# --------------------------------------------------------------------------
# Geracao das linhas
# --------------------------------------------------------------------------
def find_orig(tf, k):
    sp, nm, cat, md, rr = ORIG[k]
    return [n for n, l in enumerate(tf.lines) if l.split("\t")[:2] == [sp, nm] and len(l.split("\t")) > 9
            and l.split("\t")[6] == cat and l.split("\t")[7] == md and l.split("\t")[9] == rr]

def band_row(orig_line, minl, maxl, mod, entries):
    c = orig_line.split("\t")
    if len(c) < 15:
        raise SystemExit("linha de spawntable com colunas insuficientes")
    c[6] = fmt_catalog(entries)
    c[7] = mod
    c[13] = str(minl) if minl > 1 else ""
    c[14] = str(maxl) if maxl < 999 else ""
    return "\t".join(c)

def new_row(template_len, spawn, name, wander, portrait, conv, rarity, minl, maxl, mod, entries):
    c = [""] * template_len
    c[0], c[1], c[3], c[4], c[5] = spawn, name, wander, portrait, conv
    c[6], c[7], c[9], c[10] = fmt_catalog(entries), mod, rarity, "neutral"
    c[13] = str(minl) if minl > 1 else ""
    c[14] = str(maxl) if maxl < 999 else ""
    return "\t".join(c)

def all_merchant_specs():
    """Lista (tabela, chave, faixas) de todos os catalogos gerados."""
    out = []
    for t, keys in TABLES.items():
        for k in keys:
            out.append((t, k, BANDS[k]))
    for t, keys in NEW_IN_TABLE.items():
        for k in keys:
            out.append((t, k, NEW_ROWS[k][6]))
    return out

# --------------------------------------------------------------------------
# Validacao economica e de integridade
# --------------------------------------------------------------------------
def validate(base, report):
    items = base.items()
    regions = base.atlas_regions()
    payouts = base.conversation_payouts()
    qchk = base.quest_checked()
    fixed = base.fixed_shops()
    orig_spawn = base.spawn_shops()
    already_sold = set(i for s in fixed for i in s["ids"]) | set(i for s in orig_spawn for i, _ in s["entries"])
    max_mod_any = max([s["mod"] for s in fixed] + [float(s["mod"] or 1) for s in orig_spawn] +
                      [float(b[2] or 1) for _, _, bands in all_merchant_specs() for b in bands])
    errors, warns = [], []
    whitelist_commodities = set(i for i, _ in PEDDLER[0][3]) | {15300}
    orig_items = {}
    for table, keys in TABLES.items():
        for k in keys:
            orig_items[(table, k)] = set(int(t.split("#")[0]) for t in ORIG[k][2].split(","))
    for table, key, bands in all_merchant_specs():
        prev_max = 0
        for (mn, mx, mod, entries) in bands:
            m = float(mod or 1)
            if mn <= prev_max:
                errors.append(f"{table}:{key}: faixas sobrepostas ({mn}<={prev_max})")
            prev_max = mx
            seen = set()
            for i, ch in entries:
                tag = f"{table}:{key}[{mn}-{mx}] item {i}"
                if i in seen:
                    errors.append(tag + ": duplicado na mesma faixa")
                seen.add(i)
                if not (1 < ch <= 100):
                    (warns if i in orig_items.get((table, key), set()) else errors).append(tag + f": chance {ch} nunca sorteia (random 1..100 < chance)")
                it = items.get(i)
                if not it:
                    errors.append(tag + ": ID inexistente em items.txt"); continue
                if it["value"] <= 0:
                    errors.append(tag + ": valor <= 0 (item de missao/chave)")
                if it["type"] == "key":
                    errors.append(tag + ": tipo KEY")
                if it["ontake"].strip():
                    errors.append(tag + ": possui OnTake (script de missao)")
                pre = i in orig_items.get((table, key), set())
                sink = warns if pre else errors
                if it["onuse"].startswith("Particle#RANDOM"):
                    ev = random_scroll_gold_ev(it["onuse"])
                    if RANDOM_POWER.search(it["onuse"]) and not ALLOW_RANDOM_POWER:
                        sink.append(tag + ": pergaminho aleatorio concede talento/ponto de habilidade")
                    if int(int(it["value"] * m) * GOSSIP_MIN) < ev * MARGEM_REVENDA:
                        sink.append(tag + f": ouro esperado {ev:.0f} supera o preco")
                elif FORBIDDEN_ONUSE.search(it["onuse"]) or i in FORBIDDEN_IDS:
                    sink.append(tag + ": efeito proibido (" + it["onuse"][:40] + ")")
                if it["icon"] not in regions:
                    errors.append(tag + f": icone '{it['icon']}' ausente nos atlas")
                if i in qchk and i not in already_sold and i not in whitelist_commodities:
                    sink.append(tag + ": verificado por missao e nunca vendido na base")
                buy_min = int(int(it["value"] * m) * GOSSIP_MIN)
                if buy_min < 1:
                    sink.append(tag + ": sairia de graca")
                if i in payouts and buy_min < payouts[i] * MARGEM_REVENDA:
                    sink.append(tag + f": revenda a NPC lucrativa (compra {buy_min} < {payouts[i]:.0f}x{MARGEM_REVENDA})")
                sell_max = int(it["value"] * max_mod_any) // 4
                if buy_min <= sell_max:
                    sink.append(tag + f": arbitragem entre lojas (compra {buy_min} <= venda {sell_max})")
    report["validacao"] = dict(erros=errors, avisos=warns, maior_modificador_de_loja=max_mod_any,
                               itens_com_pagamento_em_conversa=len(payouts))
    return errors

def random_scroll_gold_ev(onuse):
    """Ouro esperado de pergaminhos Particle#RANDOM (204 acoes; sorteio de pares
    2..200; abaixo do nivel 11 os indices >= 122 viram o par 202). Retorna o pior caso."""
    acts = onuse.split(";")
    if len(acts) != 204:
        return float("inf")
    def gold(k):
        g = 0
        for x in (acts[k], acts[k + 1]):
            m = re.match(r"(Gain|Lose)Gold#(\d+)", x)
            if m:
                g += int(m.group(2)) * (1 if m.group(1) == "Gain" else -1)
        return g
    hi = sum(gold(k) for k in range(2, 202, 2)) / 100
    lo = sum(gold(k if k < 122 else 202) for k in range(2, 202, 2)) / 100
    return max(hi, lo)

def simulate(entries, n=20000, seed=104):
    rnd = random.Random(seed)
    counts = collections.Counter(); sizes = []; trunc = 0
    for _ in range(n):
        got = []
        for i, ch in entries:
            if rnd.randint(1, 100) < ch:
                got.append(i)
        if len(got) > SHOP_SLOTS:
            trunc += 1
            got = got[:SHOP_SLOTS]
        sizes.append(len(got))
        counts.update(got)
    sizes.sort()
    return dict(media_itens=round(sum(sizes) / n, 2), p10=sizes[n // 10], p90=sizes[9 * n // 10],
                vazia_pct=round(100 * sizes.count(0) / n, 2), truncada_pct=round(100 * trunc / n, 3),
                prob={i: round(counts[i] / n, 3) for i, _ in entries})

# --------------------------------------------------------------------------
# Patches
# --------------------------------------------------------------------------
def patch_green_dog(files, report):
    rel = "ui/strings/names.txt"
    tf = TextFile(files[rel])
    lines = tf.lines
    hits = [k for k, l in enumerate(lines) if l.startswith("GREEN_DOG\t")]
    if len(hits) != 1 or not lines[hits[0]].startswith(GREEN_DOG_OLD_PREFIX):
        raise SystemExit("cao_verde: linha GREEN_DOG nao confere com a REV10E2")
    c = lines[hits[0]].split("\t")
    before = c[4]
    c[4] = GREEN_DOG_PT
    lines[hits[0]] = "\t".join(c)
    files[rel] = tf.encode()
    report["modulos"]["cao_verde"] = dict(arquivo=D + rel, linha=hits[0] + 1, pt_antes=before, pt_depois=GREEN_DOG_PT,
                                          observacao="H11_halluc.tmx: objeto dog, spawn wolf_glowing, conversa H11_dog, name=@GREEN_DOG")

def patch_brasao(files, report, flag):
    rel = "world/factions.txt"
    tf = TextFile(files[rel])
    lines = tf.lines
    hits = tf.find(SOLLIGA_OLD)
    if len(hits) != 1:
        raise SystemExit("brasao: linha town_solliga nao confere com a REV10E2")
    used = [l.split("\t")[3] for l in lines[1:] if l.count("\t") >= 3]
    if flag != "flag23" and flag in used:
        raise SystemExit(f"brasao: {flag} ja e usado por outra faccao")
    lines[hits[0]] = SOLLIGA_OLD.rsplit("\t", 1)[0] + "\t" + flag
    files[rel] = tf.encode()
    wt = [l for l in lines if l.startswith("town_whitetower\t")]
    report["modulos"]["brasao"] = dict(arquivo=D + rel, linha=hits[0] + 1, antes="flag23", depois=flag,
                                       whitetower=wt[0].split("\t")[3] if wt else None,
                                       flags_livres_na_base=list(FLAGS_LIVRES),
                                       outra_duplicidade_nao_alterada="town_rhoneis e town_lamis usam flag24 (flag25 livre)")

def patch_comercio(files, report):
    mod = report["modulos"].setdefault("comercio", dict(tabelas={}))
    for rel, keys in TABLES.items():
        tf = TextFile(files[rel])
        width = len(tf.lines[0].split("\t"))
        changes = []
        for k in keys:
            hits = find_orig(tf, k)
            if len(hits) != 1:
                raise SystemExit(f"comercio: linha original de {k} nao encontrada exatamente uma vez em {rel}")
            line = tf.lines[hits[0]]
            if line.split("\t")[13:15] != ["", ""]:
                raise SystemExit(f"comercio: {k} ja possui faixa de nivel na base")
            new = [band_row(line, mn, mx, md, en) for (mn, mx, md, en) in BANDS[k]]
            tf.replace(hits[0], new)
            changes.append(dict(comerciante=k, linha_original=hits[0] + 1, linhas_novas=len(new)))
        for k in NEW_IN_TABLE.get(rel, []):
            sp, nm, wd, pt, cv, rr, bands = NEW_ROWS[k]
            for (mn, mx, md, en) in bands:
                tf.append(new_row(width, sp, nm, wd, pt, cv, rr, mn, mx, md, en))
            changes.append(dict(comerciante=k, novo=True, linhas_novas=len(bands), raridade=rr))
        files[rel] = tf.encode()
        mod["tabelas"][D + rel] = changes
    # nomes PT-BR dos especialistas novos
    rel = "ui/strings/names2.txt"
    tf = TextFile(files[rel])
    head = tf.lines[0].split("\t")
    existing = set(l.split("\t")[0].lower() for l in tf.lines)
    for tag, (en, es, pt) in NEW_NAMES.items():
        if tag.lower() in existing or tag.lower() in files["_names_tags"].decode().split("\n"):
            raise SystemExit(f"comercio: chave {tag} ja existe")
        c = [""] * len(head)
        c[0], c[1], c[2], c[head.index("PT")] = tag, en, es, pt
        tf.append("\t".join(c))
    files[rel] = tf.encode()
    mod["nomes_novos"] = {k: v[2] for k, v in NEW_NAMES.items()}

# --------------------------------------------------------------------------
# Inventario comercial
# --------------------------------------------------------------------------
def frequency(lines_by_table):
    """Participacao de cada comerciante nos sorteios por nivel (1, 5, 10, 15, 20, 25)."""
    out = {}
    for table, rows in lines_by_table.items():
        res = {}
        for lvl in (1, 5, 10, 15, 20, 25):
            elig = collections.defaultdict(list)
            for c in rows:
                if len(c) < 15:
                    continue
                mn = int(c[13]) if c[13].strip() else 1
                mx = int(c[14]) if c[14].strip() else 999
                if mn <= lvl <= mx:
                    r = c[9].lower()
                    r = "ur" if "ur" in r else "ra" if "ra" in r else "un" if "un" in r else "co"
                    elig[r].append(c)
            share = collections.Counter()
            mass = {"co": 0.66, "un": 0.28, "ra": 0.05, "ur": 0.01}
            # cadeia de rebaixamento ur->ra->un->co
            order = ["ur", "ra", "un", "co"]
            for k, r in enumerate(order):
                target = next((x for x in order[k:] if elig[x]), None)
                if not target:
                    continue
                for c in elig[target]:
                    if c[6].strip():
                        share[c[1] or c[0]] += mass[r] / len(elig[target])
            res[lvl] = {k: round(100 * v, 2) for k, v in share.items()}
        out[table] = res
    return out

def catalog_report(rows_by_table, items):
    out = {}
    for rel, rows in rows_by_table.items():
        lst = []
        for c in rows:
            if len(c) > 7 and c[6].strip():
                ent = [(int(x.split("#")[0]), int(x.split("#")[1]) if "#" in x else 100) for x in c[6].split(",")]
                sim = simulate(ent)
                lst.append(dict(nome=c[1], spawn=c[0], raridade=c[9], nivel=f"{c[13] or 1}-{c[14] or 'max'}",
                                modificador=c[7] or "1.0", itens=[dict(id=i, chance=ch, prob_real=sim["prob"][i],
                                nome=items.get(i, {}).get("name_pt", "?"), tipo=items.get(i, {}).get("type", "?"),
                                valor=items.get(i, {}).get("value", 0)) for i, ch in ent],
                                simulacao={k: v for k, v in sim.items() if k != "prob"}))
        out[rel] = lst
    return out

# --------------------------------------------------------------------------
# Escrita do APK (copia bruta das entradas nao alteradas, alinhamento 4 bytes
# para entradas armazenadas, sem assinatura v1 antiga)
# --------------------------------------------------------------------------
SIG_RE = re.compile(r"^META-INF/([^/]+\.(SF|RSA|DSA|EC)|MANIFEST\.MF)$", re.I)

def write_apk(base_apk, out_apk, replaced):
    zin = zipfile.ZipFile(base_apk)
    src = open(base_apk, "rb")
    out = open(out_apk, "wb")
    central = []
    for info in zin.infolist():
        name = info.filename
        if SIG_RE.match(name):
            continue
        nb = name.encode("utf-8")
        if name in replaced:
            data = replaced[name]
            crc = binascii.crc32(data) & 0xFFFFFFFF
            if info.compress_type == zipfile.ZIP_STORED:
                comp, method = data, 0
            else:
                co = zlib.compressobj(9, zlib.DEFLATED, -15)
                comp, method = co.compress(data) + co.flush(), 8
            usize = len(data)
        else:
            src.seek(info.header_offset)
            lh = src.read(30)
            n, m = struct.unpack("<HH", lh[26:30])
            src.seek(info.header_offset + 30 + n + m)
            comp = src.read(info.compress_size)
            crc, method, usize = info.CRC, info.compress_type, info.file_size
        offset = out.tell()
        extra = b""
        if method == 0:
            align = 4096 if name.endswith(".so") else 4
            pad = (-(offset + 30 + len(nb))) % align
            extra = b"\x00" * pad
        flag = 0x0800 if any(ord(ch) > 127 for ch in name) else 0
        dt = info.date_time
        dosdate = ((dt[0] - 1980) << 9) | (dt[1] << 5) | dt[2]
        dostime = (dt[3] << 11) | (dt[4] << 5) | (dt[5] // 2)
        out.write(struct.pack("<IHHHHHIIIHH", 0x04034B50, 20, flag, method, dostime, dosdate, crc,
                              len(comp), usize, len(nb), len(extra)) + nb + extra)
        out.write(comp)
        central.append(struct.pack("<IHHHHHHIIIHHHHHII", 0x02014B50, 20, 20, flag, method, dostime, dosdate,
                                   crc, len(comp), usize, len(nb), 0, 0, 0, 0, info.external_attr, offset) + nb)
    cd_off = out.tell()
    for c in central:
        out.write(c)
    cd_size = out.tell() - cd_off
    out.write(struct.pack("<IHHHHIIH", 0x06054B50, 0, 0, len(central), len(central), cd_size, cd_off, 0))
    out.close(); src.close()
    # verificacao
    with zipfile.ZipFile(out_apk) as z:
        bad = z.testzip()
        if bad:
            raise SystemExit("APK gerado corrompido em " + bad)
        for n, data in replaced.items():
            if z.read(n) != data:
                raise SystemExit("Conteudo divergente em " + n)
        for i in z.infolist():
            if i.compress_type == 0:
                with open(out_apk, "rb") as f:
                    f.seek(i.header_offset + 26)
                    n, m = struct.unpack("<HH", f.read(4))
                    if (i.header_offset + 30 + n + m) % 4:
                        raise SystemExit("Alinhamento invalido em " + i.filename)
    return len(central)

def inventory_md(inv):
    out = [f"# Inventario comercial {REV}", "",
           "Probabilidade real = (chance-1)/100, simulada com o limite de 20 espacos. Preco = int(valor x modificador),",
           "antes do desconto de Fofoca (ate -9%). Venda ao comerciante = preco/4.", ""]
    for fase, titulo in (("antes", "Antes (REV10E2)"), ("depois", f"Depois ({REV})")):
        out += [f"## {titulo}", ""]
        for t, lst in inv[fase].items():
            out += [f"### {t.split('/')[-1]}", ""]
            for sh in lst:
                sim = sh["simulacao"]; m = float(sh["modificador"] or 1)
                out += [f"**{sh['nome']}** | raridade {sh['raridade']} | nivel {sh['nivel']} | modificador {sh['modificador']} | "
                        f"media {sim['media_itens']} itens (p10 {sim['p10']}, p90 {sim['p90']}), loja vazia {sim['vazia_pct']}%", "",
                        "| ID | Item | Tipo | Valor | Preco | Chance | Prob. real |", "|---|---|---|---|---|---|---|"]
                for it in sh["itens"]:
                    out.append(f"| {it['id']} | {it['nome']} | {it['tipo']} | {it['valor']} | {int(it['valor'] * m)} | {it['chance']} | {round(100 * it['prob_real'], 1)}% |")
                out.append("")
    out += ["## Participacao nos sorteios da tabela (%) por nivel do jogador", ""]
    for fase in ("frequencia_antes", "frequencia_depois"):
        out += [f"### {fase.replace('_', ' ')}", ""]
        for t, d in inv[fase].items():
            names = sorted({n for v in d.values() for n in v})
            out += [f"{t.split('/')[-1]}", "", "| Nivel | " + " | ".join(names) + " |", "|---" * (len(names) + 1) + "|"]
            for lvl, v in d.items():
                out.append(f"| {lvl} | " + " | ".join(str(v.get(n, 0)) for n in names) + " |")
            out.append("")
    return "\n".join(out) + "\n"

def find_apksigner():
    for c in ("apksigner",):
        p = shutil.which(c)
        if p:
            return [p]
    jar = os.environ.get("APKSIGNER_JAR")
    if jar and Path(jar).exists() and shutil.which("java"):
        return ["java", "-jar", jar]
    return None

def cert_digests(signer, apk):
    try:
        # min-sdk 24 apenas para ler o certificado: a REV10E2 usa v1 SHA-256, rejeitada pelo verificador em API 16-17
        r = subprocess.run(signer + ["verify", "--print-certs", "-v", "--min-sdk-version", "24", str(apk)],
                           capture_output=True, text=True)
    except Exception as e:
        return None, str(e)
    d = re.findall(r"certificate SHA-256 digest: ([0-9a-f]+)", r.stdout)
    return sorted(set(d)), r.stdout + r.stderr

# --------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description="Gera Reforged " + REV + " a partir da REV10E2")
    ap.add_argument("apk", type=Path, help="APK REV10E2 original")
    ap.add_argument("--saida", type=Path, default=None, help="pasta de saida (padrao: REFORGED_REV10_4 ao lado do APK)")
    ap.add_argument("--pular", nargs="*", default=[], choices=["cao_verde", "brasao", "comercio"])
    ap.add_argument("--brasao-solliga", default=SOLLIGA_FLAG_DEFAULT, choices=list(FLAGS_LIVRES) + ["flag23"])
    ap.add_argument("--keystore", type=Path, help="keystore local do mantenedor (opcional)")
    ap.add_argument("--alias", help="alias da chave na keystore")
    ap.add_argument("--incluir-caos-destino", action="store_true",
                    help="adiciona Caos (6%%) e Destino (3%%) ao Escriba nivel 12+; torna talento/ponto compravel")
    ap.add_argument("--verificar", action="store_true", help="apenas valida base e catalogos, sem gerar APK")
    ap.add_argument("--ignorar-hash", action="store_true", help="NAO recomendado: aceita base diferente")
    a = ap.parse_args()

    t0 = time.time()
    log(f"Reforged {REV} | base: {a.apk}")
    if not a.apk.exists():
        raise SystemExit("APK nao encontrado")
    size = a.apk.stat().st_size
    h = sha256_file(a.apk)
    log(f"  tamanho {size}  sha256 {h}")
    if (h != BASE_SHA256 or size != BASE_SIZE) and not a.ignorar_hash:
        raise SystemExit("Base diferente da REV10E2 aprovada. Nada foi alterado.")
    global ALLOW_RANDOM_POWER
    if a.incluir_caos_destino:
        ALLOW_RANDOM_POWER = True
        SCRIBE[1][3].extend(OPT_CAOS_DESTINO)
    base = Base(a.apk)
    report = dict(revisao=REV, opcoes=dict(pular=a.pular, brasao_solliga=a.brasao_solliga, incluir_caos_destino=a.incluir_caos_destino), gerado_em=time.strftime("%Y-%m-%d %H:%M:%S"), base=dict(arquivo=a.apk.name, sha256=h, tamanho=size),
                  modulos={}, arquivos_alterados={})
    items = base.items()
    errors = validate(base, report)
    for w in report["validacao"]["avisos"]:
        log("  aviso (preexistente na REV10E2) " + w)
    if errors:
        for e in errors:
            log("  ERRO " + e)
        raise SystemExit(f"Validacao economica falhou ({len(errors)} erros). Nada foi gerado.")
    log("  validacao de catalogos: OK")

    targets = ["ui/strings/names.txt", "ui/strings/names2.txt", "world/factions.txt"] + list(TABLES)
    files = {rel: base.read(rel) for rel in targets}
    orig = dict(files)
    files["_names_tags"] = "\n".join(l.split("\t")[0].lower() for l in TextFile(files["ui/strings/names.txt"]).lines).encode()

    if "cao_verde" not in a.pular:
        patch_green_dog(files, report); log("  modulo cao_verde: aplicado")
    if "brasao" not in a.pular:
        patch_brasao(files, report, a.brasao_solliga); log(f"  modulo brasao: Solliga -> {a.brasao_solliga}")
    if "comercio" not in a.pular:
        patch_comercio(files, report); log("  modulo comercio: aplicado")
    files.pop("_names_tags")

    # inventario antes/depois
    before_rows = {rel: TextFile(orig[rel]).rows() for rel in TABLES}
    after_rows = {rel: TextFile(files[rel]).rows() for rel in TABLES}
    inv = dict(antes=catalog_report(before_rows, items), depois=catalog_report(after_rows, items),
               frequencia_antes=frequency(before_rows), frequencia_depois=frequency(after_rows))

    changed = {D + rel: data for rel, data in files.items() if data != orig[rel]}
    for n, data in changed.items():
        report["arquivos_alterados"][n] = dict(sha256_antes=sha(orig[n[len(D):]]), sha256_depois=sha(data),
                                               bytes_antes=len(orig[n[len(D):]]), bytes_depois=len(data))
    out_dir = a.saida or a.apk.resolve().parent / "REFORGED_REV10_4"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "inventario_comercial_REV10_4.json").write_text(json.dumps(inv, ensure_ascii=False, indent=1), encoding="utf-8")
    (out_dir / "inventario_comercial_REV10_4.md").write_text(inventory_md(inv), encoding="utf-8")
    if a.verificar:
        (out_dir / "relatorio_REV10_4.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
        log(f"Verificacao concluida. Relatorios em {out_dir}")
        return

    unsigned = out_dir / "Reforged_REV10_4_nao_assinado.apk"
    log("  gravando APK (copia bruta + alinhamento)...")
    n = write_apk(a.apk, unsigned, changed)
    report["apk_nao_assinado"] = dict(arquivo=unsigned.name, entradas=n, sha256=sha256_file(unsigned), tamanho=unsigned.stat().st_size)
    log(f"  {unsigned.name}: {n} entradas, sha256 {report['apk_nao_assinado']['sha256']}")

    signer = find_apksigner()
    if a.keystore:
        if not signer:
            raise SystemExit("apksigner nao encontrado. Termux: pkg install apksigner. APK nao assinado mantido.")
        if not a.alias:
            raise SystemExit("Informe --alias")
        signed = out_dir / "Reforged_REV10_4_assinado.apk"
        log("  assinando localmente (o apksigner pedira a senha)...")
        r = subprocess.run(signer + ["sign", "--ks", str(a.keystore), "--ks-key-alias", a.alias,
                                     "--v1-signing-enabled", "true", "--v2-signing-enabled", "true",
                                     "--out", str(signed), str(unsigned)])
        if r.returncode:
            raise SystemExit("Falha na assinatura.")
        new_d, _ = cert_digests(signer, signed)
        old_d, _ = cert_digests(signer, a.apk)
        report["apk_assinado"] = dict(arquivo=signed.name, sha256=sha256_file(signed), tamanho=signed.stat().st_size,
                                      certificado_sha256=new_d, certificado_base=old_d,
                                      mesmo_certificado_da_base=bool(new_d) and new_d == old_d)
        if report["apk_assinado"]["mesmo_certificado_da_base"]:
            log("  certificado identico ao da REV10E2: instala por cima e preserva saves")
        else:
            log("  ATENCAO: certificado diferente da REV10E2. Instalar exigiria desinstalar e apagaria os saves.")
    else:
        log("  sem --keystore: APK alinhado e NAO assinado. Assine com sua chave antes de instalar.")
        if signer:
            log(f"  exemplo: {' '.join(signer)} sign --ks SUA.jks --ks-key-alias ALIAS --out assinado.apk {unsigned}")
    (out_dir / "relatorio_REV10_4.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    log(f"Concluido em {time.time() - t0:.0f}s. Saida: {out_dir}")

if __name__ == "__main__":
    main()
