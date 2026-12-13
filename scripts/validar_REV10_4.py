#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
validar_REV10_4.py  -  testes estaticos da REV10.4 contra a base REV10E2.

  python validar_REV10_4.py BASE_REV10E2.apk REV10_4.apk [--json saida.json]

Verifica: entradas preservadas byte a byte, somente os 6 arquivos previstos
alterados, parse das tabelas reproduzindo o motor (SpawnTableEntry, Shop.a,
WorldFaction, GameText), chaves de texto unicas, IDs e icones existentes,
faixas de nivel sem sobreposicao, alinhamento de entradas armazenadas.
Nao substitui teste em aparelho.
"""
import argparse, collections, hashlib, json, re, struct, sys, zipfile

D = "assets/data/"
EXPECTED = {D + p for p in ("ui/strings/names.txt", "ui/strings/names2.txt", "world/factions.txt",
                            "world/spawntables/roads_varsilia.txt", "world/spawntables/roads_sorrowland.txt",
                            "world/spawntables/lannegar.txt", "world/spawntables/night_varsilia.txt",
                            "rules/items_text.txt")}
SIG = re.compile(r"^META-INF/([^/]+\.(SF|RSA|DSA|EC)|MANIFEST\.MF)$", re.I)

results = []
def check(name, ok, detail=""):
    results.append(dict(teste=name, ok=bool(ok), detalhe=detail))
    print(("OK   " if ok else "FALHA") + " " + name + (f"  [{detail}]" if detail else ""))

def text(z, n):
    return z.read(n).decode("utf-8-sig")

def engine_lines(t):
    # SpawnTable: String.split("\n") do Java descarta vazios finais; depois remove \r
    parts = t.split("\n")
    while parts and parts[-1] == "":
        parts.pop()
    return [l.replace("\r", "") for l in parts]

def spawn_entry(line):
    """Porta de SpawnTableEntry(String): levanta excecao onde o Java levantaria."""
    s = line.replace('"', "").split("\t")
    e = dict(spawn=s[0], name=s[1])
    e["wander"] = -1 if s[3] == "" else int(s[3])
    e["portrait"] = 0 if s[4] == "" else int(s[4])
    e["conv"], e["shop"], e["mod"], e["tag"] = s[5], s[6].strip(), s[7].strip(), s[8]
    r = s[9].lower()
    e["rarity"] = "ur" if "ur" in r else "ra" if "ra" in r else "un" if "un" in r else "co"
    e["cond"], e["faction"] = s[11], s[10]
    e["min"] = int(s[13]) if s[13] != "" else 1
    e["max"] = int(s[14]) if s[14] != "" else 999
    if len(s) >= 16 and s[15].strip():
        int(s[15])
    if len(s) >= 21 and s[20].strip():
        int(s[20])
    if len(s) >= 24 and s[23].strip():
        int(s[23].strip())
    if e["mod"]:
        float(e["mod"])
    if e["shop"]:
        for tok in e["shop"].split(","):
            if "#" in tok:
                a, b = tok.split("#")
                int(a), int(b)
            else:
                int(tok)
    if e["cond"]:
        for c in [x for x in e["cond"].split(";") if x.strip()]:
            c.split("#", -1)[1]
    return e

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("base"); ap.add_argument("novo"); ap.add_argument("--json")
    a = ap.parse_args()
    zb, zn = zipfile.ZipFile(a.base), zipfile.ZipFile(a.novo)
    nb = {i.filename: i for i in zb.infolist() if not SIG.match(i.filename)}
    nn = {i.filename: i for i in zn.infolist() if not SIG.match(i.filename)}
    check("mesmo conjunto de entradas (sem assinatura)", set(nb) == set(nn), f"{len(nb)} x {len(nn)}")
    changed = [n for n in nb if n in nn and (nb[n].CRC != nn[n].CRC or nb[n].file_size != nn[n].file_size)]
    check("somente arquivos previstos alterados", set(changed) == EXPECTED, ", ".join(sorted(changed)))
    same_method = all(nb[n].compress_type == nn[n].compress_type for n in nb if n in nn)
    check("metodo de compressao preservado por entrada", same_method)
    check("integridade CRC do APK novo", zn.testzip() is None)
    # alinhamento
    bad = []
    with open(a.novo, "rb") as f:
        for i in zn.infolist():
            if i.compress_type == 0:
                f.seek(i.header_offset + 26)
                x, y = struct.unpack("<HH", f.read(4))
                if (i.header_offset + 30 + x + y) % 4:
                    bad.append(i.filename)
    check("entradas armazenadas alinhadas em 4 bytes", not bad, ", ".join(bad[:5]))

    # itens e icones
    items = {}
    for l in text(zn, D + "rules/items.txt").split("\n")[1:]:
        c = l.rstrip("\r").split("\t")
        if c and c[0].isdigit():
            items[int(c[0])] = c
    regions = set()
    for n in zn.namelist():
        if n.startswith(D + "graphics/") and n.endswith(".pack") and "_linear" not in n:
            for l in zn.read(n).decode("utf-8", "ignore").splitlines():
                if l and not l.startswith(" ") and ":" not in l and not l.endswith(".png"):
                    regions.add(l.strip())

    # spawntables
    for t in ("roads_varsilia", "roads_sorrowland", "lannegar"):
        n = D + f"world/spawntables/{t}.txt"
        lines = engine_lines(text(zn, n))
        ok, err, shops = True, "", []
        try:
            ents = [spawn_entry(l) for l in lines[1:]]
        except Exception as e:
            ok, err, ents = False, repr(e), []
        check(f"{t}: todas as linhas passam pelo parser do motor", ok, err)
        before = [spawn_entry(l) for l in engine_lines(text(zb, n))[1:]]
        check(f"{t}: linhas sem loja preservadas", [x for x in before if not x["shop"]] == [x for x in ents if not x["shop"]])
        groups = collections.defaultdict(list)
        missing, noicon = [], []
        for e in ents:
            if e["shop"]:
                groups[(e["spawn"], e["name"], e["rarity"])].append((e["min"], e["max"]))
                for tok in e["shop"].split(","):
                    i = int(tok.split("#")[0])
                    if i not in items:
                        missing.append(i)
                    elif items[i][9] not in regions:
                        noicon.append(i)
                cnt = len(e["shop"].split(","))
        check(f"{t}: IDs de loja existem em items.txt", not missing, str(missing[:10]))
        sem_garantido = [f"{e['name'] or e['spawn']}[{e['min']}-{e['max']}]" for e in ents if e["shop"]
                         and not any("#" not in tok for tok in e["shop"].split(","))]
        check(f"{t}: toda loja tem ao menos um item garantido (sem loja vazia)", not sem_garantido, ",".join(sem_garantido))
        check(f"{t}: icones de loja existem nos atlas", not noicon, str(noicon[:10]))
        overlap = []
        for k, bands in groups.items():
            bands.sort()
            for (a1, b1), (a2, b2) in zip(bands, bands[1:]):
                if a2 <= b1:
                    overlap.append(k)
        check(f"{t}: faixas de nivel sem sobreposicao (frequencia preservada)", not overlap, str(overlap))
        # cobertura de niveis: comerciante original continua existindo em todo nivel
        for x in before:
            if x["shop"]:
                k = (x["spawn"], x["name"], x["rarity"])
                cov = all(any(a1 <= L <= b1 for a1, b1 in groups.get(k, [])) for L in range(1, 41))
                check(f"{t}: {x['name']} presente em todos os niveis 1..40", cov)

    # faccoes
    fl = [l.replace("\r", "").replace('"', "").split("\t") for l in text(zn, D + "world/factions.txt").split("\n")[1:] if l.strip()]
    flags = {c[0]: c[3] for c in fl}
    packs = zn.read(D + "graphics/flags.pack").decode()
    check("Solliga usa brasao proprio", flags.get("town_solliga") not in (None, "flag23"), flags.get("town_solliga", ""))
    check("Whitetower preservado em flag23", flags.get("town_whitetower") == "flag23")
    check("Lamis usa flag25", flags.get("town_lamis") == "flag25", flags.get("town_lamis", ""))
    check("Rhoneis preservado em flag24", flags.get("town_rhoneis") == "flag24")
    check("flag25 existe em flags.pack", "\nflag25\n" in packs)
    check("brasao de Solliga existe em flags.pack", ("\n" + flags.get("town_solliga", "?") + "\n") in packs)
    dup = [f for f, c in collections.Counter(flags.values()).items() if c > 1]
    check("brasoes duplicados restantes (informativo)", True, ",".join(dup) or "nenhum")

    # textos
    tags = collections.Counter()
    for f in ("names", "names2"):
        for l in text(zn, D + f"ui/strings/{f}.txt").split("\n"):
            c = l.replace("\r", "").split("\t")
            tags[c[0].lower().strip()] += 1
    for f in ("names", "names2"):
        lb = text(zb, D + f"ui/strings/{f}.txt").split("\n")
        ln = text(zn, D + f"ui/strings/{f}.txt").split("\n")
        new_keys = {"travelling_peddler", "travelling_scribe"}
        ln_cmp = [l for l in ln if l.split("\t")[0].lower() not in new_keys]
        same = len(lb) == len(ln_cmp) and all(a.split("\t")[0] == b.split("\t")[0] and a.count("\t") == b.count("\t")
                                               and a.split("\t")[:4] == b.split("\t")[:4] for a, b in zip(lb, ln_cmp))
        check(f"{f}.txt: ordem, chaves, colunas e textos EN/ES/RU preservados", same)
        def nopt(lines):
            return sum(1 for l in lines[1:] if l.count("\t") >= 4 and l.split("\t")[0].strip() and not l.split("\t")[4].strip())
        check(f"{f}.txt: linhas sem PT (antes -> depois)", nopt(ln) <= nopt(lb), f"{nopt(lb)} -> {nopt(ln)}")
    gd = [l for l in text(zn, D + "ui/strings/names.txt").split("\n") if l.startswith("GREEN_DOG\t")]
    check("GREEN_DOG unico e em PT-BR", len(gd) == 1 and gd[0].split("\t")[4] == "Cão Verde Falante",
          gd[0].split("\t")[4] if gd else "")
    for k in ("travelling_peddler", "travelling_scribe"):
        check(f"chave {k} unica", tags[k] == 1)
    used_names = set()
    for t in ("roads_varsilia", "roads_sorrowland", "lannegar"):
        for l in engine_lines(text(zn, D + f"world/spawntables/{t}.txt"))[1:]:
            c = l.split("\t")
            if len(c) > 6 and c[6].strip() and c[1]:
                used_names.add(c[1].lower())
    check("nomes de comerciantes resolvem em names*.txt", all(tags[n] >= 1 for n in used_names),
          ",".join(n for n in used_names if not tags[n]))
    # fora da lei noturno
    nl = engine_lines(text(zn, D + "world/spawntables/night_varsilia.txt"))
    nb_ = engine_lines(text(zb, D + "world/spawntables/night_varsilia.txt"))
    ok_parse = True
    try:
        ents = [spawn_entry(l) for l in nl[1:]]
    except Exception:
        ok_parse = False
    check("night_varsilia: todas as linhas passam pelo parser do motor", ok_parse)
    rick = [l for l in nl if l.startswith("bandit_rick\t") and "\tnight_outlaw2\t" in l]
    toks = rick[0].split("\t")[6].split(",") if rick else []
    check("Fora da lei noturno sem Pele de Urso (1014)", rick and all(t.split("#")[0] != "1014" for t in toks))
    check("night_varsilia: demais linhas e itens preservados",
          len(nl) == len(nb_) and sum(a != b for a, b in zip(nl, nb_)) == 1 and len(toks) == 19)
    # textos de itens
    ib = text(zb, D + "rules/items_text.txt").split("\n")
    inn = text(zn, D + "rules/items_text.txt").split("\n")
    hd = ib[0].split("\t")
    pt_cols = {hd.index("name_PT"), hd.index("desc_PT")}
    struct_ok = len(ib) == len(inn) and all(
        a.count("\t") == b.count("\t") and all(x == y for k, (x, y) in enumerate(zip(a.split("\t"), b.split("\t"))) if k not in pt_cols)
        for a, b in zip(ib, inn))
    check("items_text.txt: IDs e idiomas exceto PT preservados", struct_ok)
    bad_words = ("Invisbilidade", "Sumonar", "Undead", "Condece", "Anél", "Faíscante", "parece de aço", "randômicamente")
    vend = set()
    for t in ("roads_varsilia", "roads_sorrowland", "lannegar", "night_varsilia"):
        for l in engine_lines(text(zn, D + f"world/spawntables/{t}.txt"))[1:]:
            c = l.split("\t")
            if len(c) > 6 and c[6].strip():
                vend |= {int(x.split("#")[0]) for x in c[6].split(",")}
    restos = []
    for l in inn[1:]:
        c = l.replace("\r", "").split("\t")
        if c and c[0].isdigit() and int(c[0]) in vend:
            txt = c[hd.index("name_PT")] + " " + c[hd.index("desc_PT")]
            restos += [f"{c[0]}:{w}" for w in bad_words if w in txt]
            if not c[hd.index("name_PT")].strip():
                restos.append(f"{c[0]}:sem nome PT")
    check("produtos vendidos sem erros conhecidos de grafia/traducao no PT", not restos, ",".join(restos[:10]))
    h = hashlib.sha256(open(a.novo, "rb").read()).hexdigest()
    print("SHA-256 APK testado:", h)
    if a.json:
        json.dump(dict(apk=a.novo, sha256=h, resultados=results), open(a.json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    sys.exit(0 if all(r["ok"] for r in results) else 1)

if __name__ == "__main__":
    main()
