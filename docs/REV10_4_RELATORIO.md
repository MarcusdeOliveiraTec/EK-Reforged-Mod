# REV10.4 — relatório técnico de implementação

13/12/2026. **Versão candidata à homologação final** (revisão complementar e ajustes finais incluídos). Base: `Reforged_REV10E2_TESTE.apk`, 338050882 bytes, SHA-256 `e7d18b553f9792f46b3089d6c70457ae76a35c94beb158da91a21b9bb4d8370f`. Pacote `net.ralexander.reforged`, minSdk 16, targetSdk 29, assinatura original somente v1 (alias `REFORGED`, certificado SHA-256 `ecf8e2d03d6021d43360e782a6e293791d2778b299cdfbcb43a30228ba99c6b5`).

Situação: **candidata à homologação; validada estaticamente (50/50), não testada em aparelho**. Nenhuma alteração no DEX.

## Entregáveis no repositório

| Arquivo | Função |
|---|---|
| `scripts/Atualizar_REFORGED_REV10_4.py` | Atualizador Termux. Confere hash da base, aplica os módulos, valida a economia, grava APK alinhado, assina localmente via `apksigner` e **recusa** certificado diferente do da REV10E2. Sem dependências pip. |
| `scripts/validar_REV10_4.py` | Testes estáticos base × APK gerado, reproduzindo o parser do motor. |
| `docs/REV10_4_HOMOLOGACAO.md` | Checklist de teste no Android. |
| `docs/REV10_4_ASSINATURA_LOCAL.md` | Como assinar com a chave original no próprio aparelho, sem enviá-la a ninguém. |

Nenhum APK, DEX, recurso extraído, save ou chave foi versionado.

## Módulos

| Módulo | Arquivos | Resumo |
|---|---|---|
| `cao_verde` | `ui/strings/names.txt` | `GREEN_DOG` → Cão Verde Falante |
| `brasao` | `world/factions.txt` | Solliga `flag23` → `flag14`; Lamis `flag24` → `flag25`; Whitetower e Rhoneis preservados |
| `comercio` | `roads_varsilia.txt`, `roads_sorrowland.txt`, `lannegar.txt`, `night_varsilia.txt`, `names2.txt` | Comerciantes por faixa de nível, especialistas, garantidos, proteções econômicas; Pele de Urso fora do Fora da lei noturno |
| `nomes` | `names.txt`, `names2.txt` | 136 chaves traduzidas (139 linhas) |
| `itens` | `rules/items_text.txt` | 44 correções em nomes e descrições PT de 42 produtos vendidos |

Todos podem ser desativados com `--pular`.

## Módulo 1 — Cão Verde Falante

`names.txt`, linha 240: coluna PT vazia, o jogo caía no inglês. Passa a `Cão Verde Falante`. Referência em `tmx/H11_halluc.tmx` (objeto `dog`, spawn `wolf_glowing`, conversa `H11_dog`).

## Módulo 2 — Brasão de Solliga

`town_solliga` e `town_whitetower` apontavam para `flag23`. Solliga passa a `flag14`, livre no atlas. O brasão é resolvido só pelo nome em `factions.txt` (`WorldFaction.b()`), sem nada no save. Pode ser trocado com `--brasao-solliga flag11|flag25`.

### Rhoneis e Lamis (aplicado na versão candidata)

| Evidência | Rhoneis | Lamis |
|---|---|---|
| Reino (`factions_text.txt`) | Ilmara, alto do rio Bluemist | Ilmara, extremo noroeste |
| Código da facção | 8 (bloco original 1–20) | 21 (bloco adicionado depois, como Solliga 23) |
| Prefeitura em `castles.txt` | sim (`town_rhoneis`) | não |
| Brasão atual | `flag24` | `flag24` |

Padrão visual dos brasões: as cidades ilmaranas usam sol (`flag24` Rhoneis, `flag30` Fögas; o reino `flag32` também é um sol). `flag25` é o mesmo desenho de `flag24` (losango com sol) em paleta verde e não é usado por nenhuma facção, a mesma relação que existe entre `flag23` e `flag14`. Nenhum consumidor no DEX referencia `flagNN` diretamente.

Leitura: Lamis entrou depois, reaproveitando o brasão de Rhoneis, e `flag25` parece ter sido feito para ela. É inferência, não há fonte original. **Aprovado e aplicado:** Lamis → `flag25`, Rhoneis mantém `flag24`. O atualizador confere as duas linhas originais e recusa se `flag25` já estiver em uso (por exemplo, se alguém passar `--brasao-solliga flag25`).

Outros achados: `graphics/flags_linear.pack` é um atlas antigo de itens, mas só carrega no modo desktop (`ExiledKingdoms.h`); sem efeito no Android. `flag11` segue sem uso.

## Módulo 3 — Comerciantes itinerantes

### Motor (análise estática do DEX)

| Ponto | Comportamento confirmado |
|---|---|
| Escolha do encontro | `SpawnTable.a()`: raridade co 66%, un 28%, ra 5%, ur 1%; uniforme entre linhas elegíveis por nível e condições; sem linhas, rebaixa ur→ra→un→co. |
| Catálogo | `Shop.a(String)`: `ID#chance` entra se `random(1..100) < chance` (probabilidade (chance−1)/100; `#100` = 99%). **ID sem `#` entra sempre.** |
| Capacidade | 20 espaços; excedente descartado na ordem da lista. |
| Compra / venda | Compra cobra `int(int(valor×mod)×fofoca)` (fofoca 1,00 a 0,91) e não remove o item; venda paga `int(valor×mod)/4` e não adiciona. |
| Persistência | `Shop` criado com o `MonsterSpawn` e serializado com `GameLevelData`. Estoque estável por encontro, renovado quando o nível é regenerado. |

### Catálogos (revisão complementar)

Cada faixa tem 1 ou 2 itens básicos **garantidos** (ID sem `#`), o que zera a chance de loja vazia, e as faixas intermediárias e avançadas receberam mais itens e chances maiores. Itens básicos úteis entram no fim das listas avançadas (são os primeiros cortados se a loja lotar, o que a simulação mostra ser raro).

| Comerciante | Faixa | Mod | Média antes da revisão | Média agora | Loja vazia agora |
|---|---|---|---|---|---|
| Armeiro | 1–9 | 1,00 | 7,0 | 9,0 | 0% |
| Armeiro | 10–17 | 1,05 | 6,7 | 11,8 | 0% |
| Armeiro | 18+ | 1,10 | 5,2 | 9,6 | 0% |
| Alquimista | 1–9 | 1,00 | 7,2 | 8,3 | 0% |
| Alquimista | 10–17 | 1,00 | 7,0 | 10,2 | 0% |
| Alquimista | 18+ | 1,05 | 4,7 | 9,3 | 0% |
| Viajante Suspeito | 1–12 / 13+ | 0,80 | 3,6 / 3,5 | 5,0 / 5,6 | 0% (antes 1,6%) |
| Mascate | todas | 1,25 | 4,6 | 6,8 | 0% |
| Escriba | 1–11 / 12–19 / 20+ | 1,10 | 4,1 / 3,6 / — | 5,6 / 7,0 / 7,5 | 0% |

Médias simuladas com o parser real (20 mil sorteios por faixa); truncamento pelo limite de 20 espaços ≤ 0,1%. Lista completa, item a item, em `inventario_comercial_REV10_4.md`.

Equipamento arcano 20+: nova faixa do Escriba com as séries 15xxx superiores (cajados, varinhas, túnicas, capuzes, luvas, botas, anéis, amuletos, cintos e orbes de 3750 a 26000), Cinto de Pensamento Fluente e sua versão superior, Varinha Cristalizada e os três cajados da Sentinela/Vigília/Santuário com chance baixa. Só entram itens já vendidos em alguma loja fixa da REV10E2.

Caos e Destino: **exclusivos dos drops**. A opção `--incluir-caos-destino` foi removida; o validador recusa qualquer pergaminho aleatório que conceda talento ou ponto de habilidade. O Pergaminho do Acaso continua no Viajante Suspeito e no Escriba (ouro esperado 72 a 87 contra preço mínimo 182).

### Frequência do Mascate e do Escriba

Limite nativo: a fatia rara é única (5% + 1% ultra rara). Com os dois nela, cada um recebe 3% em qualquer nível. Para chegar a 5–7% sem DEX, adicionei linhas extras de raridade incomum nas faixas em que a tabela tem de 7 a 12 encontros incomuns: Varsília níveis 8–15 e Sorrowland 16–17. Ali cada especialista soma 28%/(n+2).

| Varsília | Nível 5 | Nível 10 | Nível 15 | Nível 20 |
|---|---|---|---|---|
| Mascate / Escriba (cada) | 3,0% | 6,1% | 5,2% | 3,0% |
| Alquimista (antes → agora) | 11,3 → 9,3 | 4,9 → 3,1 | 3,1 → 2,1 | 1,0 → 0,8 |
| Armeiro | igual | igual | igual | igual |
| Encontros sem loja (antes → agora) | 64,1 → 62,1 | 77,1 → 68,4 | 87,2 → 78,8 | 91,3 → 85,7 |

Sorrowland: 3% fora da janela; 5,8% no nível 16 e 5,0% no 17.

Custo: nas janelas, os demais encontros incomuns (inclusive Alquimista e Viajante Suspeito) perdem de 29% a 37% de participação relativa; fora delas, perdem cerca de 18% porque a fatia rara, que antes caía nas linhas incomuns, agora é dos especialistas. Fora delas o custo seria maior com retorno menor (nível 1–7: poucas linhas incomuns, cada especialista saltaria para 8–10%; nível 18+: dezenas de linhas, o ganho ficaria abaixo de 1,5 ponto). As condições das linhas não foram simuladas; linhas condicionais inelegíveis elevam a participação dos especialistas (até cerca de 7,7%). A janela é um único dicionário (`FREQ_EXTRA`) e pode ser estreitada ou removida.

**Pendência de motor:** participação constante de 5–7% em todos os níveis exige seleção ponderada por linha em `SpawnTable.a(Rarity)` (DEX). Não feito.

### Proteções econômicas

O atualizador recusa gerar o APK se algum item novo: não existir, tiver valor ≤ 0, for chave ou item de missão (`OnTake`), não tiver ícone, conceder ouro/itens/talento/ponto/viagem, for o Anel do Comerciante, for verificado por missão e nunca vendido na base (exceto mercadorias do Mascate com margem), render lucro na revenda a NPC (margem de 10% sobre o maior pagamento em conversa), permitir arbitragem entre lojas (maior modificador do jogo: 1,25) ou sair de graça. Pergaminhos aleatórios têm o valor esperado em ouro calculado nos dois regimes do motor (nível < 11 e ≥ 11).

Taberneiro (Hidromel Gigante) e Herbalista (Poção Menor de Cura) passam a ter um produto garantido, como os demais comerciantes desta revisão; os itens originais ficam com as mesmas chances.

Avisos preexistentes preservados: `10115#1` (Etanol) nunca sorteia; Orquídea Azul do Herbalista rende 40 na missão única do alquimista de Lannegar.

## Módulo 4 — Nomes sem tradução

Auditoria de `names.txt` e `names2.txt`: 185 linhas sem PT. Traduzidas 136 chaves (139 linhas: `DRUNKEN`, `INNKEEPER` e `VARESSA_GOLEM` estão duplicadas e o motor usa a primeira ocorrência, então todas foram traduzidas).

Critérios: só termos comuns em inglês; nomes próprios preservados (`Capitão Seaworth`, `Comerciante Sidor`); convenções já usadas no PT do mod (Barqueiro, Comerciante, Armeiro/Armeira, Ferreiro, Capitão/Capitã, Pretor/Pretora); gênero conferido pelo spawn no bestiário quando havia referência no TMX (ex.: Capitã Wintercalm, Legionária Daria, Armeiro Alma); nomes já usados nos diálogos PT reaproveitados (Cervo Sorridente, Cauda de Pato, Will, o Caolho, Três Garras, Lua Caçadora); itens já traduzidos mantidos coerentes (Mago Eremita, Repolho, Abóbora, Azulejo). O módulo recusa aplicar se o inglês da linha não for o esperado ou se o PT já estiver preenchido.

Restam 45 chaves sem PT, todas nomes próprios ou termos idênticos em português (Portal, Yeti, Vorator), títulos mantidos pela convenção (Lady, Sir, Magister) ou Chansonnier. Lista em `auditoria_nomes_sem_PT.json`.

## Módulo 5 — Nomes e descrições dos produtos vendidos

Revisei o texto PT (`items_text.txt`, colunas `name_PT` e `desc_PT`) dos 246 produtos dos catálogos desta revisão. Inglês, espanhol e demais idiomas ficam intactos; o módulo confere o texto PT original antes de trocar.

| Tipo | Exemplos |
|---|---|
| Ortografia | Poção da Invisibilidade; Pó Faiscante; Anel Maior de Resistência; Anel antigo; Uma raiz bulbosa; parede de aço; Couraça de Placa Abençoada; Adaga Venenosa de Aço Azul; Pedaço de Pão/Carne |
| Tradução incompleta | Pergaminho: Conjurar Lobo (era “Sumonar”); Pergaminho: Paralisar Mortos-Vivos (era “Parar Undead”); “Concede +X de resistência a fogo/frio/choque/toxinas/morte” (era “um bônus +X” sem dizer de quê, e “Condece”); “bônus de XP” nos pergaminhos de sabedoria; “aleatoriamente” |
| Concordância | Criadas nas Forjas Arcanas (luvas e botas thuramianas); Este escudo foi abençoado; frases de aço azul e do Elmo da Legião |
| Descrição contrária ao efeito real | Veneno de Aranha: 15 segundos (o PT dizia 10; inglês e `OnUse` dizem 15). Paralisar Mortos-Vivos: 3 segundos (o DEX aplica 3; o PT dizia 4). 10151: nome e descrição tinham sido copiados de outra poção; passa a “Explorador de Energia”, +90 de resistência a choque por 2 minutos, como no inglês e no `OnUse`. |
| Redundância | Pergaminho do Acaso: frase repetida sobre encontros protegidos removida |

Lista completa, com texto antes e depois, em `relatorio_REV10_4.json` (`modulos.itens`).

## Auditoria dos demais comerciantes (somente o Fora da lei noturno foi alterado)

| Tabela | Onde | NPC / conversa | Achados |
|---|---|---|---|
| `h13_trader` | `H13_2.tmx` | Viajante Suspeito / `H13_trader_talk`, mod 1,0 | 20 itens, média 10,3, sem lojas vazias. `101#100` e `381#100` saem em 99%, não 100%. Sem risco econômico. |
| `night_varsilia` | `NG.tmx` (noite) | Mago / `night_magician3` | Catálogo igual ao Alquimista original; sem achados. |
| `night_varsilia` | `NG.tmx` (noite) | Fora da lei / `night_outlaw2`, mod 0,8 | Exploração preexistente: Pele de Urso (1014) custava 145 a 160 e Arius (`G10_arius`) paga 180. **Corrigido:** `1014#30` retirado; os outros 19 itens e o modificador ficam iguais. A pele continua no Mascate (1,25) e nos compradores especializados. Efeito colateral: chance de loja vazia desse NPC passa de 0,7% para 1,2% (catálogo temático, sem item garantido). |
| `sky_trader` | `P10.tmx` | Cavaleiro Celeste / `sky_knight_dealer`, mod 1,08 | Sem achados econômicos; `533#100` = 99%. |
| `g10house` | `G10_house.tmx` | Assistente / `G10_torg` | 8 itens garantidos (sem `#`); sem achados. |
| `roads_test` | nenhum mapa | Armeiro de teste | Não usado no jogo; não alterado. |

Detalhes completos em `relatorio_REV10_4.json` (`auditoria_outros_comerciantes`).

## Assinatura

Com `--keystore` (ou `--chave-pk8` + `--certificado`), o atualizador lê o certificado da REV10E2 (`apksigner`, com `keytool` como alternativa) antes de pedir a senha. Interrompe com código 3, sem deixar APK assinado na pasta, quando:

- o certificado da base não pode ser lido;
- o `apksigner` falha ao assinar;
- o APK assinado não passa no `apksigner verify` ou tem mais de um assinante;
- o certificado é diferente do da REV10E2.

`--chave-teste` libera outra chave apenas para homologação e grava `Reforged_REV10_4_CHAVE_TESTE.apk`. Os caminhos foram testados aqui com keystore e com par `.pk8`, incluindo o caso compatível, simulado com uma base assinada pela mesma chave de teste. Passo a passo para o mantenedor em `docs/REV10_4_ASSINATURA_LOCAL.md`.

## Compatibilidade com saves

Nenhuma classe, campo serializado ou ID alterado. Encontros já gerados num save mantêm o catálogo antigo até o nível ser regenerado. Textos e brasões são lidos dos dados a cada execução. Não houve teste com save real.

## Resultados estáticos

`validar_REV10_4.py`: 50 verificações aprovadas, 0 falhas. Novas na versão candidata: Lamis em `flag25` e Rhoneis em `flag24`; Fora da lei sem a Pele de Urso e com os outros 19 itens; `items_text.txt` com IDs e idiomas não PT intactos; produtos vendidos sem os erros conhecidos de grafia; toda loja das tabelas revisadas com item garantido. `apksigner verify` aprovado em v1, v2 e v3 no APK de chave de teste; zipalign verificado.

## Hashes

| Artefato | SHA-256 |
|---|---|
| Base REV10E2 | `e7d18b553f9792f46b3089d6c70457ae76a35c94beb158da91a21b9bb4d8370f` |
| `Reforged_REV10_4_nao_assinado.apk` (determinístico) | `e03210e7f5099e6ae02a01ede2eb909d811c1f695a1f69c3128713836cfb1c3a` |
| `names.txt` antes → depois | `eaef0f74…6b6a` → `24da5e67…0384` |
| `names2.txt` | `1f3be475…530c` → `143d72ac…c2e2` |
| `factions.txt` | `eb6053ae…c641` → `cbc9efe4…28f0` |
| `items_text.txt` | `0091b300…088c` → `667ad266…3279` |
| `night_varsilia.txt` | `5cb8e96b…466a` → `8a256513…a1d0` |
| `roads_varsilia.txt` | `d22a4550…a3ba` → `9aead372…3888` |
| `roads_sorrowland.txt` | `bf998b99…080e` → `5c3361e6…c8d2` |
| `lannegar.txt` | `68b04322…27a2` → `2a70bb23…7029` |

Hashes completos em `relatorio_REV10_4.json`.

## Decisões aplicadas na versão candidata

1. Lamis → `flag25`, Rhoneis em `flag24`.
2. Pele de Urso fora do Fora da lei noturno.
3. Janelas de frequência do Mascate e do Escriba mantidas (Varsília 8–15, Sorrowland 16–17).
4. Taberneiro e Herbalista com produto garantido.
5. Nomes e descrições dos produtos vendidos revisados.
6. Caos e Destino só em drops.
7. DEX intacto.

## Encaminhado ao Unchated Lands (banco de ideias, não implementado)

Estoque limitado por quantidade, preços aleatórios por encontro, frequência ponderada dos comerciantes, especialização comercial regional mais ampla e renovação comercial avançada. Registro em `docs/UNCHATED_LANDS.md`, itens 17 a 21.

## Pendente

- Teste em aparelho (`docs/REV10_4_HOMOLOGACAO.md`), com assinatura local (`docs/REV10_4_ASSINATURA_LOCAL.md`).
