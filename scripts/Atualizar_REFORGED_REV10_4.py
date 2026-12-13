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
  (ou --chave-pk8 chave.pk8 --certificado cert.x509.pem; ver docs/REV10_4_ASSINATURA_LOCAL.md)

Sem --keystore o script entrega um APK alinhado e NAO assinado, pronto para
assinatura local. A senha da keystore e pedida pelo apksigner; nunca e lida,
gravada ou registrada por este script.

Modulos (todos ativos por padrao, desative com --pular):
  cao_verde   Nome GREEN_DOG em PT-BR (Cao Verde Falante)
  brasao      Solliga deixa de reutilizar flag23 (Whitetower) e passa a flag14;
              Lamis deixa de reutilizar flag24 (Rhoneis) e passa a flag25
  comercio    Comerciantes itinerantes especializados por faixa de nivel,
              dois especialistas novos e nomes PT-BR desses especialistas
  nomes       Traducao PT-BR de nomes de NPC/locais ainda em ingles
  itens       Nomes e descricoes PT-BR dos produtos vendidos (ortografia e efeito)

Assinatura: com --keystore o atualizador exige o mesmo certificado da REV10E2 e
interrompe (sem deixar APK assinado) se ele divergir ou nao puder ser validado.
--chave-teste libera outra chave e marca o arquivo como CHAVE_TESTE.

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
# Lamis (Ilmara, codigo 21, entrou depois de Rhoneis) reutilizava flag24 de Rhoneis.
# flag25 e o mesmo desenho de flag24 em verde e nao tinha uso. Aprovado para a REV10.4.
LAMIS_OLD = "town_lamis\t21\t101,102,103,108\tflag24"
LAMIS_FLAG = "flag25"
RHONEIS_LINE = "town_rhoneis\t8\t101,102,103,108\tflag24"
FLAGS_LIVRES = ("flag11", "flag14")  # flag25 passa a ser de Lamis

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
# espaco na loja (20 espacos). Chance segue o formato nativo ID#chance.
# G (0) grava o ID sem "#": o motor o inclui sempre. Cada faixa tem 1 ou 2 itens
# basicos garantidos, o que elimina loja vazia. Itens basicos uteis aparecem no
# fim das faixas avancadas: sao os primeiros descartados se a loja lotar.
G = 0
ARMORER = [
    (1, 9, "", [  # Aprendiz de estrada: couro reforcado, malha, aco
        (523, G), (110, 40), (111, 40), (112, 40), (113, 40), (114, 40), (121, 45),
        (105, 35), (106, 35), (107, 35), (108, 35), (109, 35),
        (521, 40), (522, 40), (525, 40), (526, 35), (524, 35), (529, 30), (527, 30),
        (601, 35), (602, 30), (120, 30), (401, 20), (701, 12), (702, 12), (705, 12), (703, 10)]),
    (10, 17, "1.05", [  # Veterano: floresta, abencoada, assassino, aco azul, prata
        (533, G), (122, G),
        (123, 35), (124, 35), (125, 35), (126, 35),
        (127, 28), (128, 28), (129, 28), (130, 28), (131, 28),
        (146, 25), (147, 25), (148, 25), (149, 25), (150, 25), (184, 40), (193, 20),
        (531, 35), (532, 35), (535, 35), (536, 35), (538, 35), (534, 28), (537, 28), (539, 28),
        (703, 25), (704, 25), (603, 30), (700, 20), (406, 20), (582, 15), (584, 15), (604, 15),
        (110, 20), (111, 20), (114, 20), (121, 25), (523, 25), (602, 20)]),
    (18, 999, "1.10", [  # Mestre: placa, malha de gelo e dos veleiros, placa abencoada e thurami, elementais
        (115, G), (184, G),
        (116, 45), (117, 45), (118, 45), (119, 45),
        (163, 30), (164, 30), (165, 30), (157, 25), (158, 25), (159, 25),
        (142, 15), (144, 15), (145, 15), (233, 15), (235, 15), (236, 15), (155, 12), (10283, 18),
        (580, 22), (581, 22), (583, 22), (709, 15), (710, 12), (716, 15), (593, 12), (587, 10), (728, 10),
        (531, 25), (533, 25), (535, 25), (534, 20), (703, 18), (704, 18), (603, 20), (700, 20), (122, 15), (127, 15)]),
]
ALCHEMIST = [
    (1, 9, "", [
        (5000, G), (5020, G), (5001, 60), (5002, 50), (5003, 45), (5004, 45),
        (5008, 40), (5009, 40), (5010, 40), (5011, 40), (5012, 40), (5014, 35),
        (6001, 45), (6002, 35), (5005, 30), (5006, 25), (5007, 25), (1005, 18), (1006, 18), (1007, 18)]),
    (10, 17, "", [
        (5001, G), (5021, G), (5016, 55), (5003, 50), (5005, 45), (5006, 40), (5007, 40),
        (5024, 30), (5023, 25), (5015, 25), (5030, 25), (5031, 25), (5032, 25), (5033, 25), (5034, 25),
        (1005, 30), (1006, 30), (1007, 30), (6001, 40), (6002, 35), (6006, 25), (6007, 20), (6010, 20),
        (5000, 60), (5020, 50), (5014, 25), (5008, 25), (5009, 25)]),
    (18, 999, "1.05", [
        (5016, G), (5052, G), (5023, 45), (5024, 45), (5050, 25), (10151, 20),
        (10307, 20), (10363, 15), (10804, 15), (10805, 15), (5030, 20), (5031, 20), (5033, 20),
        (5032, 15), (5034, 15), (6009, 20), (6011, 20), (6008, 15), (6012, 15), (6013, 15),
        (5001, 60), (5021, 55), (5003, 40), (5005, 35), (5006, 30), (5007, 35),
        (6001, 40), (6002, 35), (1005, 20), (1006, 20), (1007, 20)]),
]
SHADY = [
    (1, 12, "0.8", [
        (5014, G), (5015, 30), (5006, 40), (5007, 35), (582, 15), (604, 15), (584, 12),
        (1005, 30), (1006, 30), (1007, 30), (3003, 25), (3004, 25), (3010, 20), (3001, 20),
        (6001, 25), (6002, 30), (6003, 12), (5016, 25)]),
    (13, 999, "0.8", [
        (5015, G), (5017, 12), (10362, 18), (580, 18), (581, 18), (583, 18), (576, 10),
        (3005, 30), (3007, 30), (3008, 30), (3024, 12), (5006, 35), (5007, 40), (5016, 45),
        (6001, 25), (6002, 25), (6004, 12), (15300, 18), (5014, 25), (1005, 20), (1006, 20), (1007, 20)]),
]
CAVIST = [(1, 999, "", [  # Hidromel Gigante garantido
    (5029, G), (5026, 95), (5037, 95), (5082, 60), (5083, 50), (5084, 40), (5080, 50),
    (10114, 70), (5038, 10), (10115, 1)])]
HERBALIST = [(1, 999, "", [  # Pocao Menor de Cura garantida
    (5000, G), (2100, 95), (2101, 95), (2102, 95), (2103, 95), (2104, 70), (2105, 65), (10359, 55),
    (5040, 30)])]

# Especialistas novos. Mod do mascate garante margem contra revenda a NPC.
PEDDLER = [(1, 999, "1.25", [
    (1003, G), (2001, G),
    (2003, 45), (2002, 40), (2004, 40), (2014, 25), (2012, 25), (2013, 20), (2015, 15),
    (1004, 40), (1014, 40), (10308, 35), (10309, 35), (1016, 25), (10417, 15), (1011, 12),
    (3002, 30), (3010, 25), (4000, 18), (10357, 12)])]
SCRIBE = [
    (1, 11, "1.10", [
        (6001, G), (6002, 60), (6003, 40), (6006, 40), (6007, 30), (6010, 25), (6014, 15),
        (15300, 30), (15115, 10),
        (15212, 25), (15213, 25), (15200, 25), (15226, 20), (15232, 20), (15236, 20), (15240, 20),
        (15244, 20), (15248, 20), (15256, 15), (450, 12), (452, 12)]),
    (12, 19, "1.10", [
        (6001, G), (6004, G), (6002, 40), (6011, 35), (6009, 25), (6008, 25), (6012, 25), (6013, 25),
        (6005, 18), (15115, 20), (15116, 12), (15117, 6), (15300, 25),
        (15201, 18), (15202, 18), (15203, 18), (15204, 15), (15214, 15), (15216, 15),
        (15227, 15), (15228, 15), (15233, 12), (15237, 12), (15241, 12), (15245, 12), (15249, 12),
        (15257, 12), (15252, 12), (15221, 12), (15222, 12),
        (15205, 8), (15206, 8), (15207, 8), (15215, 8), (15217, 8)]),
    (20, 999, "1.10", [  # Arcano avancado: series 15xxx superiores, cintos e orbes de mago
        (6004, G), (6001, G), (6002, 40), (6011, 35), (6009, 30), (6005, 30),
        (15115, 20), (15116, 15), (15117, 8), (15300, 25), (6012, 20), (6013, 20),
        (15205, 15), (15206, 15), (15207, 15), (15215, 15), (15217, 15),
        (15208, 12), (15209, 12), (15218, 12), (15229, 15), (15230, 10), (15234, 15), (15238, 15),
        (15239, 8), (15242, 15), (15243, 8), (15246, 15), (15250, 10), (15253, 15), (15254, 10),
        (15258, 15), (15223, 15), (15224, 10), (7011, 10), (7012, 6), (368, 8),
        (15100, 4), (15101, 4), (15102, 3),
        (15201, 10), (15202, 10), (15203, 10)]),
]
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
# Frequencia ampliada dos especialistas com mecanismo nativo: linhas extras de
# raridade "un" so nas faixas em que a tabela tem de 7 a 12 linhas incomuns.
# Ali cada especialista soma 28%/(n+2) aos 3% da fatia rara, ficando entre ~5% e
# ~7,7%; fora delas o custo para os demais encontros seria alto demais
# (ver relatorio). (tabela: [(chave, raridade, nivel_min, nivel_max)])
FREQ_EXTRA = {
    "world/spawntables/roads_varsilia.txt": [("peddler", "un", 8, 15), ("scribe", "un", 8, 15)],
    "world/spawntables/roads_sorrowland.txt": [("peddler", "un", 16, 17), ("scribe", "un", 16, 17)],
}
BANDS = {"armorer": ARMORER, "alchemist": ALCHEMIST, "shady": SHADY, "cavist": CAVIST, "herbalist": HERBALIST}

def slice_bands(bands, lo, hi):
    out = []
    for mn, mx, md, en in bands:
        a, b = max(mn, lo), min(mx, hi)
        if a <= b:
            out.append((a, b, md, en))
    return out

# --------------------------------------------------------------------------
# Modulo nomes: chaves de ui/strings/names*.txt sem coluna PT cujo texto ingles
# contem termos comuns. Nomes proprios, titulos latinos (Magister), "Lady"/"Sir"
# (convencao ja usada no PT do mod) e entradas identicas em PT ficam como estao.
# Convencoes seguidas das traducoes existentes: Barqueiro, Comerciante,
# Armeiro/Armeira, Ferreiro (weaponsmith), Capitao/Capita, Pretor, Pousada.
# Nomes ja usados nos dialogos PT foram reaproveitados (Cervo Sorridente,
# Cauda de Pato, Will, o Caolho, Tres Garras, Lua Cacadora).
# Genero conferido pelo spawn do bestiario quando havia referencia no TMX.
# chave: (ingles esperado ou tupla de variantes, portugues). Chaves duplicadas
# entre names.txt e names2.txt (DRUNKEN, INNKEEPER, VARESSA_GOLEM) sao traduzidas
# em todas as ocorrencias; o motor usa a primeira.
# --------------------------------------------------------------------------
NOMES_PT = {
    "DRUNKEN": ("Dead Drunk", "Bêbado Desmaiado"),
    "BOATMAN_LEBEDINSKIJ": ("Boatman Lebedinskij", "Barqueiro Lebedinskij"),
    "CAPTAIN_SEAWORTH": ("Captain Seaworth", "Capitão Seaworth"),
    "CAPTAIN_GREEDY": ("Captain Greedy", "Capitão Greedy"),
    "TRADER_SIDOR": ("Trader Sidor", "Comerciante Sidor"),
    "BLACKSMITH_TURNER": ("Blacksmith Turner", "Ferreiro Turner"),
    "FS_INN": ("The Prancing Llamas", "As Lhamas Saltitantes"),
    "FS2_INN": ("The Cast-Iron Head", "A Cabeça de Ferro Fundido"),
    "INN": ("Inn", "Pousada"),
    "ELDER": ("Elder", "Ancião"),
    "LADY_NEGLIGEE": ("Lady in Negligee", "Dama de Camisola"),
    "MAGE_RONALD": ("Mage Ronald", "Mago Ronald"),
    "ARMORER_BRICK": ("Armorer Brick", "Armeiro Brick"),
    "ALCHEMIST_JEANNE": ("Alchemist Jeanne", "Alquimista Jeanne"),
    "TRADER_GREEK": ("Trader Greek", "Comerciante Greek"),
    "HANDMAIDEN": ("Handmaiden", "Criada"),
    "WIZARD": ("Wizard", "Mago"),
    "COACHMAN": ("Coachman", "Cocheiro"),
    "J8_2_INN": ("Islet of Tranquility", "Ilhota da Tranquilidade"),
    "TRADER_TRANSPARENT": ("Trader Transparent", "Comerciante Transparent"),
    "DEAD_BOATMAN": ("Dead Boatman", "Barqueiro Morto"),
    "BOATMAN_HADOR": ("Boatman Hador", "Barqueiro Hador"),
    "CAPTAIN_BLOODSILVER": ("Captain Bloodsilver", "Capitão Bloodsilver"),
    "BOATMAN_GERASIM": ("Boatman Gerasim", "Barqueiro Gerasim"),
    "INNKEEPER": (("Innkeeper", "Inn Keeper"), "Estalajadeiro"),  # duplicada em names.txt e names2.txt
    "VISITOR": ("Visitor", "Visitante"),
    "ANIMALLOVER": ("Animal Lover", "Amante dos Animais"),
    "TRADER_CAMILLA": ("Trader Camilla", "Comerciante Camilla"),
    "CAPTAIN_RIBBONHAIR": ("Captain Ribbonhair", "Capitã Ribbonhair"),
    "LIGHTHOUSE_KEEPER": ("Lighthouse Keeper", "Faroleiro"),
    "J8_12_INN": ("Old Barge", "Velha Barcaça"),
    "ALCHEMIST_RUSLAN": ("Alchemist Ruslan", "Alquimista Ruslan"),
    "ARMORER_GRETA": ("Armorer Greta", "Armeira Greta"),
    "TRADER_NORIS": ("Trader Noris", "Comerciante Noris"),
    "SORCERESS_MAGNOLIA": ("Sorceress Magnolia", "Feiticeira Magnolia"),
    "SORCERESS_BEATRICE": ("Sorceress Beatrice", "Feiticeira Beatrice"),
    "WEAPONSMITH_HILT": ("Weaponsmith Hilt", "Ferreiro Hilt"),
    "CAPTAIN_WINTERCALM": ("Captain Wintercalm", "Capitã Wintercalm"),
    "IRMA_PROINT": ("Supreme Priestess Irma Proint", "Sacerdotisa Suprema Irma Proint"),
    "PRIEST_MASTAF": ("Supreme Priest Mastaf Proint", "Sacerdote Supremo Mastaf Proint"),
    "GEDEON_HUMBLE": ("Highest Priest Gedeon Humble", "Sumo Sacerdote Gedeon Humble"),
    "SERGEANT_WINTERCALM": ("Sergeant Wintercalm", "Sargento Wintercalm"),
    "CAPTAIN_DOOMALONE": ("Captain Doomalone", "Capitão Doomalone"),
    "RANGER_HUGHINGE": ("High Ranger Hughinge", "Explorador Chefe Hughinge"),
    "RANGER": ("Ranger", "Explorador"),
    "FOREST_RANGER": ("Forest Ranger", "Guarda Florestal"),
    "J8_14_INN": ("Warm Hearth", "Lareira Acolhedora"),
    "J8_14_INN2": ("Crystal Cup", "Taça de Cristal"),
    "GOOD_PARASITE": ("Good Parasite", "Parasita Bom"),
    "FREEPORT_INN": ("Sea Rose", "Rosa do Mar"),
    "TRADER_USMAN": ("Trader Usman", "Comerciante Usman"),
    "WEAPONSMITH_MARYAM": ("Armorer Maryam", "Armeira Maryam"),
    "LEGIONNAIRE_GHALIB": ("Legionnaire Ghalib", "Legionário Ghalib"),
    "LEGIONNAIRE_DARIA": ("Legionnaire Daria", "Legionária Daria"),
    "LEGIONNAIRE_SALMA": ("Legionnaire Salma", "Legionária Salma"),
    "BOATMAN_ZEID": ("Boatman Zeid", "Barqueiro Zeid"),
    "LEGIONNAIRE_ALIA": ("Legionnaire Alia", "Legionária Alia"),
    "PRAETOR_ZAFIRA": ("Praetor Zafira", "Pretora Zafira"),
    "ELL": ("Sorceress Ellery", "Feiticeira Ellery"),
    "SHOWCASE": ("Showcase", "Vitrine"),
    "ARTISAN_JEANNE": ("Artisan Jeanne", "Artesã Jeanne"),
    "BANDIT": ("Bandit", "Bandido"),
    "ONEEYED_WILL": ("One-eyed Will", "Will, o Caolho"),
    "HUCKSTER_MARTY": ("Huckster Marty", "Vendedor Ambulante Marty"),
    "TRADER_OLIVIA": ("Trader Olivia", "Comerciante Olivia"),
    "RENTED_ROOM": ("Rented Room", "Quarto Alugado"),
    "MUSHROOMER": ("Mushroomer", "Coletor de Cogumelos"),
    "BRIDGE": ("Bridge", "Ponte"),
    "CLEFT": ("Cleft", "Fenda"),
    "PILE_MUD": ("Pile mud", "Monte de Lama"),
    "MAGIC_SEAL": ("Magic Seal", "Selo Mágico"),
    "PIRATE": ("Pirate", "Pirata"),
    "MAID": ("Maid", "Criada"),
    "COOK": ("Cook", "Cozinheiro"),
    "BUTLER": ("butler", "Mordomo"),
    "GUARDMASTER": ("Guardmaster", "Chefe da Guarda"),
    "HIGHLANDER": ("Highlander", "Montanhesa"),
    "ELDER_HIGHLANDER": ("Elder Highlander", "Montanhês Ancião"),
    "LEORIC": ("Poet Leoric", "Poeta Leoric"),
    "HERMIT_WIZARD": ("Hermit wizard", "Mago Eremita"),
    "FLOWERS": ("Flowers", "Flores"),
    "HONORARY_GUARDIAN": ("Honorary Guardian", "Guardião Honorário"),
    "DISCIPLE_HANK": ("Disciple Hank", "Discípulo Hank"),
    "RUINS": ("Ruins", "Ruínas"),
    "R9_INN": ("Forest Shelter", "Abrigo da Floresta"),
    "TRADER_MARIOTTA": ("Trader Mariotta", "Comerciante Mariotta"),
    "SAILOR_BO": ("Sailor Bo", "Marinheiro Bo"),
    "VOCALIST": ("Flame-Fueled Vocalist", "Vocalista Movido a Chamas"),
    "COMMANDANT": ("Commandant", "Comandante"),
    "DUCK_TAIL": ("Duck Tail", "Cauda de Pato"),
    "TILE": ("Tile", "Azulejo"),
    "DRAGON_SHENRON": ("Dragon Shenron", "Dragão Shenron"),
    "INTERPRISE": ("Baron Enterprise", "Barão Enterprise"),
    "HARLOT_GUIDE": ("Harlot Guide", "Guia Cortesã"),
    "SLAVE": ("Slave", "Escravo"),
    "OVERSEER": ("Overseer", "Capataz"),
    "WEAPONSMITH_ALMA": ("Armorer Alma", "Armeiro Alma"),
    "ALCHEMIST_KALISSA": ("Alchemist Kalissa", "Alquimista Kalissa"),
    "LEGIONNAIRE_KILLET": ("Legionnaire Killet", "Legionário Killet"),
    "PRAETOR_NAZIRA": ("Praetor Nazira", "Pretora Nazira"),
    "C7_INN": ("Last Tide", "Última Maré"),
    "FISHERMAN": ("Fisherman", "Pescador"),
    "SAILOR": ("Sailor", "Marinheiro"),
    "FENDRICK": ("Captain Fendrick", "Capitão Fendrick"),
    "GHOST": ("Ghost", "Fantasma"),
    "TRADER_LADONNA": ("Trader Ladonna", "Comerciante Ladonna"),
    "HUNT_MOON": ("Hunting Moon", "Lua Caçadora"),
    "PRIEST": ("Priest", "Sacerdote"),
    "GHOSTLY": ("Ghostly Operaplayer", "Músico de Ópera Fantasmagórico"),
    "DRUID": ("Druid", "Druida"),
    "STUFFED_WOLF": ("Stuffed Wolf", "Lobo Empalhado"),
    "WSTUFFED_WOLF": ("Stuffed Wolf", "Lobo Empalhado"),
    "CITIZEN": ("Citizen", "Cidadão"),
    "ASABER": ("Sabercat", "Tigre"),
    "ABEER": ("Beer", "Urso"),
    "ARBOSS": ("Manager", "Administrador"),
    "ARWOLF": ("Wolf", "Lobo"),
    "GARDEN": ("Garden", "Jardineiro"),
    "CAPTAIN_BALADIS": ("Captain Baladis", "Capitão Baladis"),
    "TRADER_GLYPHAX": ("Trader Glyphax", "Comerciante Glyphax"),
    "CAPTAIN_SOROM": ("Captain Sorom", "Capitão Sorom"),
    "K11_INN": ("The Grumpy Elemental", "O Elemental Rabugento"),
    "FOREMAN_DALLIS": ("Foreman Dallis", "Capataz Dallis"),
    "GOLEM_TRADER": ("Golem Trader", "Golem Comerciante"),
    "THREE_CLAWS": ("Three Claws", "Três Garras"),
    "STAR_SHADOW": ("Starshadow", "Sombra Estelar"),
    "LAUGHING_DEER": ("Laughing Deer", "Cervo Sorridente"),
    "QUARTERMASTER": ("Quartermaster", "Intendente"),
    "VARESSA_GOLEM": ("Varessa's Golem", "Golem de Varessa"),
    "BLAFARNE_PET": ("Blafarne's Pet", "Mascote de Blafarne"),
    "HERBALIST": ("herbalist", "Herborista"),
    "ASSIST": ("Assistant", "Assistente"),
    "CABBAGE": ("Cabbage", "Repolho"),
    "PUMPKINO": ("Pumpkin", "Abóbora"),
    "PUMPKINY": ("Pumpkin", "Abóbora"),
    "GREAT_ALTAR": ("Great Altar", "Grande Altar"),
}

# Fora da lei noturno de Nova Garand (night_varsilia, conversa night_outlaw2, mod 0,8):
# a Pele de Urso custava 145 a 160 e Arius (G10_arius) paga 180. Sai do catalogo;
# continua no Mascate (mod 1,25) e nos compradores especializados.
OUTLAW_TABLE = "world/spawntables/night_varsilia.txt"
OUTLAW_ORIG = ("bandit_rick", "night_outlaw2", "580#15,583#15,604#15,581#15,584#15,582#15,1012#10,1014#30,1018#5,3005#30,3007#30,3008#30,5003#20,5006#30,5007#40,5016#40,5021#25,6001#20,6002#20,6003#20", "0.8")
OUTLAW_REMOVE = "1014#30"

# --------------------------------------------------------------------------
# Modulo itens: nomes e descricoes PT-BR dos produtos vendidos pelos comerciantes
# desta revisao (rules/items_text.txt, colunas name_PT e desc_PT). Corrige
# ortografia, traducoes incompletas e descricoes que contradiziam o efeito real
# (5014: 15 s no ingles e no OnUse; 6010: TurnUndead paralisa 3 s no DEX;
# 10151: nome e descricao copiados de outra pocao, efeito real +90 por 2 min).
# --------------------------------------------------------------------------
ITENS_PT = {  # id: {coluna: (PT atual na REV10E2, PT corrigido)}
    142: {"nome": ('Couraça de Placa Abençoado', 'Couraça de Placa Abençoada')},
    155: {"descricao": ('Placas Mercianas é considerada a melhor; Julgando por essa peça, realmente é.', 'A placa merciana é considerada a melhor. Julgando por esta peça, realmente é.')},
    184: {"descricao": ('Nada como uma parece de aço entre você e o mal.', 'Nada como uma parede de aço entre você e o mal.')},
    233: {"descricao": ('Criado nas Forjas Arcanas de Icemist.', 'Criadas nas Forjas Arcanas de Icemist.')},
    235: {"descricao": ('Criado nas Forjas Arcanas de Icemist.', 'Criadas nas Forjas Arcanas de Icemist.')},
    534: {"descricao": ('Magistralmente elaborada, leve e afiada lâmina de duas mãos.', 'Lâmina de duas mãos magistralmente elaborada, leve e afiada.')},
    538: {"descricao": ('Magistralmente elaboradora, leve e afiado.', 'Magistralmente elaborado, leve e afiado.')},
    539: {"descricao": ('Magistralmente elaborado, leve e afiado grande machado de duas mãos', 'Grande machado de duas mãos, magistralmente elaborado, leve e afiado.')},
    576: {"nome": ('Adaga venenosa de Aço Azul', 'Adaga Venenosa de Aço Azul')},
    716: {"descricao": ('Provavelmente não é a mais arma mais honrosa do mundo.', 'Provavelmente não é a arma mais honrosa do mundo.')},
    1007: {"nome": ('Pó Faíscante', 'Pó Faiscante')},
    2103: {"descricao": ('Uma raíz bulbosa.', 'Uma raiz bulbosa.')},
    3002: {"descricao": ('Anél antigo, provavelmente dos dias do Império.', 'Anel antigo, provavelmente dos dias do Império.')},
    3024: {"nome": ('Anél Maior de Resistência', 'Anel Maior de Resistência')},
    5006: {"nome": ('Poção da Invisbilidade', 'Poção da Invisibilidade')},
    5008: {"descricao": ('Concede um bônus +25 por 1 minuto.', 'Concede +25 de resistência a fogo por 1 minuto.')},
    5009: {"descricao": ('Concede um bônus +25 por 1 minuto.', 'Concede +25 de resistência a frio por 1 minuto.')},
    5010: {"descricao": ('Concede um bônus +20 por 1 minuto. O rótulo diz que protege de fantasmas, mas fantasmas não existem, certo?', 'Concede +20 de resistência à morte por 1 minuto. O rótulo diz que protege de fantasmas, mas fantasmas não existem, certo?')},
    5011: {"descricao": ('Concede um bônus +25 por 1 minuto.', 'Concede +25 de resistência a choque por 1 minuto.')},
    5012: {"descricao": ('Concede um bônus +25 por 1 minuto.', 'Concede +25 de resistência a toxinas por 1 minuto.')},
    5014: {"descricao": ('Cubra sua lâmina com isso para +4 dano tóxico (10 segundos).', 'Cubra sua lâmina com isto para +4 de dano tóxico (15 segundos).')},
    5015: {"descricao": ('cubra sua lâmina com isso para +7 dano tóxico (10 segundos).', 'Cubra sua lâmina com isto para +7 de dano tóxico (10 segundos).')},
    5026: {"descricao": ('O café da manhã básico do corsário. Cura randômicamente até 60hp, mas pode ter efeitos colaterais.', 'O café da manhã básico do corsário. Cura aleatoriamente até 60 HP, mas pode ter efeitos colaterais.')},
    5030: {"descricao": ('Concede um bônus +40 por 1 minuto.', 'Concede +40 de resistência a fogo por 1 minuto.')},
    5031: {"descricao": ('Concede um bônus +40 por 1 minuto.', 'Concede +40 de resistência a frio por 1 minuto.')},
    5032: {"descricao": ('Concede um bônus +40 por 1 minuto. O rótulo diz que protege de fantasmas, mas fantasmas não existem, certo?', 'Concede +40 de resistência à morte por 1 minuto. O rótulo diz que protege de fantasmas, mas fantasmas não existem, certo?')},
    5033: {"descricao": ('Condece um bônus +40 por 1 minuto.', 'Concede +40 de resistência a choque por 1 minuto.')},
    5034: {"descricao": ('Condece um bônus +40 por 1 minuto.', 'Concede +40 de resistência a toxinas por 1 minuto.')},
    5050: {"descricao": ('Concede um bônus +80 pra Resistência à morte por 1 minuto. Use com sabedoria!', 'Concede +80 de resistência à morte por 1 minuto. Use com sabedoria!')},
    5082: {"nome": ('Pedaço de pão', 'Pedaço de Pão')},
    5084: {"nome": ('Pedaço de carne', 'Pedaço de Carne')},
    6003: {"descricao": ('Ganha +7% XP bonus por 2 dias', 'Concede +7% de bônus de XP por 2 dias.')},
    6004: {"descricao": ('Ganha +10% XP bonus por 2 dias.', 'Concede +10% de bônus de XP por 2 dias.')},
    6005: {"descricao": ('Ganha +15% XP bonus por 2 dias.', 'Concede +15% de bônus de XP por 2 dias.')},
    6006: {"nome": ('Pergaminho: Sumonar Lobo', 'Pergaminho: Conjurar Lobo')},
    6010: {"nome": ('Pergaminho: Parar Undead', 'Pergaminho: Paralisar Mortos-Vivos'), "descricao": ('Paraliza por 4 segundos todos mortos-vivos inimigos num raio de 4 metros.', 'Paralisa por 3 segundos todos os mortos-vivos inimigos num raio de 4 metros.')},
    10151: {"nome": ('Poção Maior de Resistir Choque', 'Explorador de Energia'), "descricao": ('Condece um bônus +40 por 1 minuto.', 'O meio de proteção mais poderoso contra descargas: concede +90 de resistência a choque por 2 minutos.')},
    10283: {"descricao": ('Esta arma foi abençoada no templo dos deuses do Norte.', 'Este escudo foi abençoado no templo dos deuses do Norte.')},
    15115: {"descricao": ('Ganha +50% XP bonus por 2 dias.', 'Concede +50% de bônus de XP por 2 dias.')},
    15116: {"descricao": ('Ganha +60% XP bonus por 2 dias.', 'Concede +60% de bônus de XP por 2 dias.')},
    15117: {"descricao": ('Ganha +80% XP bonus por 2 dias.', 'Concede +80% de bônus de XP por 2 dias.')},
    15300: {"descricao": ('O efeito é sorteado ao usar. Pode beneficiar ou prejudicar. Abaixo do nível 11, resultados perigosos dão cura; em encontros protegidos não produz efeito. Não pode ser usado em encontros protegidos.', 'O efeito é sorteado ao usar e pode beneficiar ou prejudicar. Abaixo do nível 11, resultados perigosos viram cura. Não produz efeito em encontros protegidos.')},
}

# Itens que nunca podem entrar em catalogos itinerantes
FORBIDDEN_ONUSE = re.compile(r"GainItem|GainGold|GainTrait|GainSkillPoint|LoseHP#5000|OpenWorldContainer|Travel#", re.I)
FORBIDDEN_IDS = {3039}  # Anel do Comerciante: +2 gossip, reduz precos de compra
# Pergaminhos aleatorios que concedem talento ou ponto de habilidade (Caos, Destino)
# ficam exclusivos dos drops: com estoque comercial ilimitado virariam progressao comprada.
RANDOM_POWER = re.compile(r"GainTrait|GainSkillPoint", re.I)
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
    return ",".join(str(i) if c == 0 else f"{i}#{c}" for i, c in entries)

def parse_catalog(text):
    """ID sem '#' = garantido (chance 0 nesta representacao)."""
    return [(int(t.split("#")[0]), int(t.split("#")[1]) if "#" in t else 0) for t in text.strip().split(",") if t.strip()]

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

    @property
    def atlas_regions_cache(self):
        if not hasattr(self, "_regs"):
            self._regs = self.atlas_regions()
        return self._regs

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
                if ch != 0 and not (1 < ch <= 100):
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
                    if RANDOM_POWER.search(it["onuse"]):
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
            if ch == 0 or rnd.randint(1, 100) < ch:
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
    hl = tf.find(LAMIS_OLD)
    if len(hl) != 1 or len(tf.find(RHONEIS_LINE)) != 1:
        raise SystemExit("brasao: linhas de Lamis/Rhoneis nao conferem com a REV10E2")
    if LAMIS_FLAG in used:
        raise SystemExit(f"brasao: {LAMIS_FLAG} ja e usado por outra faccao")
    lines[hl[0]] = LAMIS_OLD.rsplit("\t", 1)[0] + "\t" + LAMIS_FLAG
    files[rel] = tf.encode()
    wt = [l for l in lines if l.startswith("town_whitetower\t")]
    report["modulos"]["brasao"] = dict(arquivo=D + rel, linha=hits[0] + 1, antes="flag23", depois=flag,
                                       whitetower=wt[0].split("\t")[3] if wt else None,
                                       flags_livres_na_base=list(FLAGS_LIVRES),
                                       lamis=dict(linha=hl[0] + 1, antes="flag24", depois=LAMIS_FLAG), rhoneis="flag24 (preservado)")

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
        for k, rr, lo, hi in FREQ_EXTRA.get(rel, []):
            sp, nm, wd, pt, cv, _, bands = NEW_ROWS[k]
            sl = slice_bands(bands, lo, hi)
            for (mn, mx, md, en) in sl:
                tf.append(new_row(width, sp, nm, wd, pt, cv, rr, mn, mx, md, en))
            changes.append(dict(comerciante=k, frequencia_extra=True, raridade=rr, niveis=f"{lo}-{hi}", linhas_novas=len(sl)))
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

def patch_nomes(files, report):
    feitos, por_arquivo, achadas = [], {}, set()
    for rel in ("ui/strings/names.txt", "ui/strings/names2.txt"):
        tf = TextFile(files[rel])
        pt_col = tf.lines[0].split("\t").index("PT")
        n = 0
        for k, line in enumerate(tf.lines):
            c = line.split("\t")
            tag = c[0].strip()
            if tag in NOMES_PT and len(c) > pt_col:
                en, pt = NOMES_PT[tag]
                ens = en if isinstance(en, tuple) else (en,)
                if c[1] not in ens:
                    raise SystemExit(f"nomes: {tag} tem ingles '{c[1]}', esperado {ens}")
                if c[pt_col].strip():
                    raise SystemExit(f"nomes: {tag} ja tem PT '{c[pt_col]}'")
                c[pt_col] = pt
                tf.lines[k] = "\t".join(c)
                feitos.append(dict(chave=tag, arquivo=D + rel, linha=k + 1, en=c[1], pt=pt))
                achadas.add(tag)
                n += 1
        files[rel] = tf.encode()
        por_arquivo[D + rel] = n
    faltam = set(NOMES_PT) - achadas
    if faltam:
        raise SystemExit("nomes: chaves nao encontradas: " + ", ".join(sorted(faltam)))
    report["modulos"]["nomes"] = dict(chaves=len(achadas), linhas_alteradas=len(feitos), por_arquivo=por_arquivo, itens=feitos)

def patch_outlaw(files, report):
    tf = TextFile(files[OUTLAW_TABLE])
    sp, conv, cat, md = OUTLAW_ORIG
    hits = [k for k, l in enumerate(tf.lines) if l.split("\t")[:1] == [sp] and len(l.split("\t")) > 7
            and l.split("\t")[5] == conv and l.split("\t")[6] == cat and l.split("\t")[7] == md]
    if len(hits) != 1:
        raise SystemExit("comercio: linha do fora da lei noturno nao confere com a REV10E2")
    c = tf.lines[hits[0]].split("\t")
    c[6] = ",".join(t for t in cat.split(",") if t != OUTLAW_REMOVE)
    tf.lines[hits[0]] = "\t".join(c)
    files[OUTLAW_TABLE] = tf.encode()
    report["modulos"]["comercio"]["fora_da_lei_noturno"] = dict(arquivo=D + OUTLAW_TABLE, linha=hits[0] + 1, removido=OUTLAW_REMOVE)

def patch_itens(files, report):
    rel = "rules/items_text.txt"
    tf = TextFile(files[rel])
    head = tf.lines[0].split("\t")
    col = {"nome": head.index("name_PT"), "descricao": head.index("desc_PT")}
    feitos, pend = [], dict(ITENS_PT)
    for k, line in enumerate(tf.lines):
        c = line.split("\t")
        if c and c[0].isdigit() and int(c[0]) in pend:
            for campo, (antes, depois) in pend.pop(int(c[0])).items():
                if c[col[campo]] != antes:
                    raise SystemExit(f"itens: {c[0]} {campo} nao confere com a REV10E2")
                c[col[campo]] = depois
                feitos.append(dict(id=int(c[0]), campo=campo, antes=antes, depois=depois))
            tf.lines[k] = "\t".join(c)
    if pend:
        raise SystemExit("itens: IDs nao encontrados: " + ", ".join(map(str, pend)))
    files[rel] = tf.encode()
    report["modulos"]["itens"] = dict(arquivo=D + rel, itens=len(ITENS_PT), alteracoes=len(feitos), lista=feitos)

def audit_untranslated(files):
    """Chaves de names*.txt ainda sem PT apos os patches (nomes proprios, em geral)."""
    res = {}
    for rel in ("ui/strings/names.txt", "ui/strings/names2.txt"):
        tf = TextFile(files[rel])
        pt_col = tf.lines[0].split("\t").index("PT")
        for line in tf.lines[1:]:
            c = line.split("\t")
            if len(c) > pt_col and c[0].strip() and not c[pt_col].strip():
                res[c[0].strip()] = dict(arquivo=rel, en=c[1], es=c[2])
    return res

AUDIT_TABLES = ["h13_trader", "night_varsilia", "sky_trader", "g10house", "roads_test"]

def audit_other_merchants(base, items, payouts, qchk, max_mod):
    """Somente leitura: comerciantes com loja em spawntables nao alterados por esta revisao."""
    usage = collections.defaultdict(list)
    for n in base.names:
        if n.startswith(D + "tmx/") and n.endswith(".tmx"):
            t = base.z.read(n).decode("utf-8", "ignore")
            for tb in set(re.findall(r'name="spawntable" value="([^"]+)"', t)):
                usage[tb].append(n.split("/")[-1])
    out = []
    for tb in AUDIT_TABLES:
        rel = D + f"world/spawntables/{tb}.txt"
        if rel not in base.names:
            continue
        tf = TextFile(base.z.read(rel))
        head = tf.lines[0].split("\t")
        for ln, line in enumerate(tf.lines[1:], 2):
            c = line.split("\t")
            if len(c) < 8 or not c[6].strip():
                continue
            ent = parse_catalog(c[6])
            m = float(c[7] or 1)
            achados, verif = [], []
            for i, ch in ent:
                it = items.get(i)
                if not it:
                    achados.append(f"{i}: ID inexistente"); continue
                if it["icon"] not in base.atlas_regions_cache:
                    achados.append(f"{i}: icone ausente")
                if ch == 1:
                    achados.append(f"{i}: chance 1 nunca sorteia")
                if ch == 100:
                    achados.append(f"{i}: #100 equivale a 99% (garantido exige ID sem #)")
                buy = int(int(it["value"] * m) * GOSSIP_MIN)
                if i in payouts and buy < payouts[i] * MARGEM_REVENDA:
                    achados.append(f"{i}: revenda a NPC ({buy} contra {payouts[i]:.0f})")
                if buy <= int(it["value"] * max_mod) // 4:
                    achados.append(f"{i}: arbitragem entre lojas")
                if RANDOM_POWER.search(it["onuse"]) or FORBIDDEN_ONUSE.search(it["onuse"]):
                    achados.append(f"{i}: efeito de progressao/ouro ({it['name_pt'] if 'name_pt' in it else it['name']})")
                if i in qchk:
                    verif.append(i)
            sim = simulate(ent)
            out.append(dict(tabela=tb, linha=ln, mapas=sorted(usage.get(tb, [])), spawn=c[0], nome=c[1],
                            conversa=c[5], modificador=c[7] or "1.0", raridade=c[9] if len(c) > 9 else "",
                            itens=len(ent), media_itens=sim["media_itens"], vazia_pct=sim["vazia_pct"],
                            truncada_pct=sim["truncada_pct"], achados=achados, ids_citados_em_missoes=verif))
    return out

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
                    share[(c[1] or c[0]) if c[6].strip() else "_outros_encontros"] += mass[r] / len(elig[target])
            res[lvl] = {k: round(100 * v, 2) for k, v in share.items()}
        out[table] = res
    return out

def catalog_report(rows_by_table, items):
    out = {}
    for rel, rows in rows_by_table.items():
        lst = []
        for c in rows:
            if len(c) > 7 and c[6].strip():
                ent = parse_catalog(c[6])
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
           "Probabilidade real = (chance-1)/100; 'garantido' = ID sem '#', sempre incluido. Simulado com o limite de 20 espacos. Preco = int(valor x modificador),",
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
                    out.append(f"| {it['id']} | {it['nome']} | {it['tipo']} | {it['valor']} | {int(it['valor'] * m)} | {'garantido' if it['chance'] == 0 else it['chance']} | {round(100 * it['prob_real'], 1)}% |")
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
    """SHA-256 dos certificados de assinatura. Retorna (lista, saida, verificado)."""
    try:
        # min-sdk 24 apenas para ler o certificado: a REV10E2 usa v1 SHA-256, rejeitada pelo verificador em API 16-17
        r = subprocess.run(signer + ["verify", "--print-certs", "-v", "--min-sdk-version", "24", str(apk)],
                           capture_output=True, text=True)
    except Exception as e:
        return [], str(e), False
    d = sorted(set(re.findall(r"certificate SHA-256 digest: ([0-9a-f]+)", r.stdout)))
    return d, r.stdout + r.stderr, r.returncode == 0

def keytool_digests(apk):
    kt = shutil.which("keytool")
    if not kt:
        return []
    try:
        r = subprocess.run([kt, "-printcert", "-jarfile", str(apk)], capture_output=True, text=True)
    except Exception:
        return []
    return sorted(set(x.replace(":", "").lower() for x in re.findall(r"SHA256:\s*([0-9A-Fa-f:]{95})", r.stdout)))

class AssinaturaRecusada(SystemExit):
    pass

def sign_compatible(signer, a, unsigned, out_dir, report):
    """Assina e exige o certificado da REV10E2, salvo --chave-teste. Nunca deixa
    APK assinado incompativel na pasta de saida sem a marca CHAVE_TESTE."""
    final_ok = out_dir / "Reforged_REV10_4_assinado.apk"
    final_teste = out_dir / "Reforged_REV10_4_CHAVE_TESTE.apk"
    tmp = out_dir / "Reforged_REV10_4_assinando.tmp.apk"
    for f in (final_ok, final_teste, tmp, Path(str(final_ok) + ".idsig"), Path(str(final_teste) + ".idsig"), Path(str(tmp) + ".idsig")):
        if f.exists():
            f.unlink()
    base_d, _, _ = cert_digests(signer, a.apk)
    fonte = "apksigner"
    if not base_d:
        base_d, fonte = keytool_digests(a.apk), "keytool"
    st = dict(certificado_base=base_d, fonte_certificado_base=fonte if base_d else None, modo="chave_teste" if a.chave_teste else "compativel")
    report["assinatura"] = st
    def recusar(msg):
        for f in (tmp, Path(str(tmp) + ".idsig")):
            if f.exists():
                f.unlink()
        st["status"] = "RECUSADO"; st["motivo"] = msg
        (out_dir / "relatorio_REV10_4.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
        log("  ASSINATURA RECUSADA: " + msg)
        log("  Nenhum APK assinado foi mantido. O APK nao assinado continua disponivel.")
        raise AssinaturaRecusada(3)
    if not base_d and not a.chave_teste:
        recusar("nao foi possivel ler o certificado da REV10E2; compatibilidade nao pode ser validada")
    log("  assinando localmente (o apksigner pedira a senha)...")
    cred = (["--key", str(a.chave_pk8), "--cert", str(a.certificado)] if a.chave_pk8
            else ["--ks", str(a.keystore), "--ks-key-alias", a.alias])
    r = subprocess.run(signer + ["sign"] + cred + ["--v1-signing-enabled", "true", "--v2-signing-enabled", "true",
                                                   "--out", str(tmp), str(unsigned)])
    if r.returncode or not tmp.exists():
        recusar("o apksigner falhou ao assinar")
    new_d, _, verificado = cert_digests(signer, tmp)
    st.update(certificado_novo=new_d, verificacao_apksigner=verificado)
    if not verificado or len(new_d) != 1:
        recusar("o APK assinado nao passou no apksigner verify ou tem numero inesperado de assinantes")
    st["mesmo_certificado_da_base"] = bool(base_d) and new_d == base_d
    if st["mesmo_certificado_da_base"]:
        tmp.rename(final_ok)
        alvo = final_ok
        log("  certificado identico ao da REV10E2: instala por cima e preserva saves")
    elif a.chave_teste:
        tmp.rename(final_teste)
        alvo = final_teste
        log("  CHAVE DE TESTE: certificado diferente da REV10E2. Nao instala por cima; desinstalar apaga os saves.")
    else:
        recusar(f"certificado {new_d[0][:16]}... difere do da REV10E2 {base_d[0][:16]}...")
    idsig = Path(str(tmp) + ".idsig")
    if idsig.exists():
        idsig.unlink()
    st.update(status="OK", arquivo=alvo.name, sha256=sha256_file(alvo), tamanho=alvo.stat().st_size)

# --------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description="Gera Reforged " + REV + " a partir da REV10E2")
    ap.add_argument("apk", type=Path, help="APK REV10E2 original")
    ap.add_argument("--saida", type=Path, default=None, help="pasta de saida (padrao: REFORGED_REV10_4 ao lado do APK)")
    ap.add_argument("--pular", nargs="*", default=[], choices=["cao_verde", "brasao", "comercio", "nomes", "itens"])
    ap.add_argument("--brasao-solliga", default=SOLLIGA_FLAG_DEFAULT, choices=list(FLAGS_LIVRES) + ["flag23"])
    ap.add_argument("--keystore", type=Path, help="keystore local do mantenedor (opcional)")
    ap.add_argument("--alias", help="alias da chave na keystore")
    ap.add_argument("--chave-pk8", type=Path, help="alternativa a keystore: chave privada .pk8 (formato apksigner --key)")
    ap.add_argument("--certificado", type=Path, help="certificado .x509.pem/.der correspondente a --chave-pk8")
    ap.add_argument("--chave-teste", action="store_true",
                    help="homologacao com chave diferente da REV10E2 (nao instala por cima; desinstalar apaga saves)")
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
    base = Base(a.apk)
    report = dict(revisao=REV, opcoes=dict(pular=a.pular, brasao_solliga=a.brasao_solliga, chave_teste=a.chave_teste), gerado_em=time.strftime("%Y-%m-%d %H:%M:%S"), base=dict(arquivo=a.apk.name, sha256=h, tamanho=size),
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

    targets = ["ui/strings/names.txt", "ui/strings/names2.txt", "world/factions.txt", "rules/items_text.txt", OUTLAW_TABLE] + list(TABLES)
    files = {rel: base.read(rel) for rel in targets}
    orig = dict(files)
    files["_names_tags"] = "\n".join(l.split("\t")[0].lower() for l in TextFile(files["ui/strings/names.txt"]).lines).encode()

    if "cao_verde" not in a.pular:
        patch_green_dog(files, report); log("  modulo cao_verde: aplicado")
    if "brasao" not in a.pular:
        patch_brasao(files, report, a.brasao_solliga); log(f"  modulo brasao: Solliga -> {a.brasao_solliga}")
    if "comercio" not in a.pular:
        patch_comercio(files, report); log("  modulo comercio: aplicado")
    if "comercio" not in a.pular:
        patch_outlaw(files, report); log("  modulo comercio: Pele de Urso fora do fora da lei noturno")
    if "itens" not in a.pular:
        patch_itens(files, report); log(f"  modulo itens: {report['modulos']['itens']['alteracoes']} correcoes em {report['modulos']['itens']['itens']} produtos")
    if "itens" not in a.pular:  # inventario usa os nomes ja corrigidos
        for i, campos in ITENS_PT.items():
            if "nome" in campos and i in items:
                items[i]["name_pt"] = campos["nome"][1]
    if "nomes" not in a.pular:
        patch_nomes(files, report); log(f"  modulo nomes: {report['modulos']['nomes']['chaves']} chaves, {report['modulos']['nomes']['linhas_alteradas']} linhas")
    files.pop("_names_tags")

    # inventario antes/depois
    inv_tables = list(TABLES) + [OUTLAW_TABLE]
    before_rows = {rel: TextFile(orig[rel]).rows() for rel in inv_tables}
    after_rows = {rel: TextFile(files[rel]).rows() for rel in inv_tables}
    inv = dict(antes=catalog_report(before_rows, items), depois=catalog_report(after_rows, items),
               frequencia_antes=frequency(before_rows), frequencia_depois=frequency(after_rows))

    restantes = audit_untranslated(files)
    (out_dir_pre := (a.saida or a.apk.resolve().parent / "REFORGED_REV10_4")).mkdir(parents=True, exist_ok=True)
    (out_dir_pre / "auditoria_nomes_sem_PT.json").write_text(json.dumps(restantes, ensure_ascii=False, indent=1), encoding="utf-8")
    report["auditoria_nomes_restantes"] = len(restantes)
    report["auditoria_outros_comerciantes"] = audit_other_merchants(
        base, items, base.conversation_payouts(), base.quest_checked(), report["validacao"]["maior_modificador_de_loja"])
    changed = {D + rel: data for rel, data in files.items() if data != orig[rel]}
    for n, data in changed.items():
        report["arquivos_alterados"][n] = dict(sha256_antes=sha(orig[n[len(D):]]), sha256_depois=sha(data),
                                               bytes_antes=len(orig[n[len(D):]]), bytes_depois=len(data))
    out_dir = a.saida or a.apk.resolve().parent / "REFORGED_REV10_4"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "inventario_comercial_REV10_4.json").write_text(json.dumps(inv, ensure_ascii=False, indent=1), encoding="utf-8")
    (out_dir / "inventario_comercial_REV10_4.md").write_text(inventory_md(inv), encoding="utf-8")
    if a.chave_teste and not (a.keystore or a.chave_pk8):
        raise SystemExit("--chave-teste exige --keystore ou --chave-pk8")
    if a.keystore and a.chave_pk8:
        raise SystemExit("Use --keystore ou --chave-pk8, nao os dois")
    for f in (a.keystore, a.chave_pk8, a.certificado):
        if f and not f.exists():
            raise SystemExit(f"Arquivo nao encontrado: {f}")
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
    if a.keystore or a.chave_pk8:
        if not signer:
            raise SystemExit("apksigner nao encontrado. Termux: pkg install apksigner. APK nao assinado mantido.")
        if a.keystore and not a.alias:
            raise SystemExit("Informe --alias")
        if a.chave_pk8 and not a.certificado:
            raise SystemExit("--chave-pk8 exige --certificado")
        sign_compatible(signer, a, unsigned, out_dir, report)
    else:
        log("  sem --keystore: APK alinhado e NAO assinado. Assine com sua chave antes de instalar.")
        if signer:
            log(f"  exemplo: {' '.join(signer)} sign --ks SUA.jks --ks-key-alias ALIAS --out assinado.apk {unsigned}")
    (out_dir / "relatorio_REV10_4.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    log(f"Concluido em {time.time() - t0:.0f}s. Saida: {out_dir}")

if __name__ == "__main__":
    main()
