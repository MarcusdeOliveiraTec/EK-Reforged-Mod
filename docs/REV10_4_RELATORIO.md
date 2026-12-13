# REV10.4 — relatório técnico de implementação

13/12/2026. Base: `Reforged_REV10E2_TESTE.apk`, 338050882 bytes, SHA-256 `e7d18b553f9792f46b3089d6c70457ae76a35c94beb158da91a21b9bb4d8370f` (hash e tamanho reconferidos nesta sessão). Pacote `net.ralexander.reforged`, minSdk 16, targetSdk 29, assinatura original somente v1 (alias `REFORGED`, certificado SHA-256 `ecf8e2d03d6021d43360e782a6e293791d2778b299cdfbcb43a30228ba99c6b5`).

Situação: **implementado e validado estaticamente; não homologado em aparelho**. Nenhuma alteração no DEX.

## Entregáveis no repositório

| Arquivo | Função |
|---|---|
| `scripts/Atualizar_REFORGED_REV10_4.py` | Atualizador Termux. Confere hash da base, aplica os módulos, valida a economia, grava APK alinhado e, se receber keystore, assina localmente via `apksigner` e compara o certificado com o da REV10E2. Sem dependências pip. |
| `scripts/validar_REV10_4.py` | Testes estáticos base × APK gerado, reproduzindo o parser do motor. |
| `docs/REV10_4_HOMOLOGACAO.md` | Checklist de teste no Android. |

Nenhum APK, DEX, recurso extraído, save ou chave foi versionado.

## Módulo 1 — Cão Verde Falante (`cao_verde`)

`assets/data/ui/strings/names.txt`, linha 240: chave `GREEN_DOG`, coluna PT vazia (o jogo caía no inglês, `GameText` usa a coluna 1 quando a do idioma está vazia). Passa a `Cão Verde Falante`. Referência confirmada em `tmx/H11_halluc.tmx` (objeto `dog`, spawn `wolf_glowing`, conversa `H11_dog`, `name=@GREEN_DOG`). Chave única em `names.txt` + `names2.txt` (o motor usa a primeira ocorrência).

## Módulo 2 — Brasão de Solliga (`brasao`)

Evidência em `world/factions.txt`: `town_solliga` e `town_whitetower` apontam para `flag23`. `WorldFaction.b()` resolve o brasão só por esse nome (`Assets.b`), sem nada no save. Em `graphics/flags.pack` existem 28 regiões; `flag11`, `flag14` e `flag25` não são usadas por nenhuma facção.

Correção: Solliga passa a `flag14` (flor de lis vermelha sobre preto, mesmo motivo heráldico de `flag23` com cores próprias). Whitetower permanece em `flag23`. A escolha é inferência por exclusão e coerência visual, não há referência original disponível; o atualizador aceita `--brasao-solliga flag11|flag25` caso a inspeção no jogo indique outra.

Achados não alterados (fora do pedido, registrados para decisão):

- `town_rhoneis` e `town_lamis` também compartilham `flag24`; `flag25` (mesmo sol, verde) está livre.
- `graphics/flags_linear.pack` não contém brasões (é um atlas antigo de itens). Só é carregado quando `ExiledKingdoms.h` é verdadeiro, que no código é o modo desktop; no Android o jogo usa `flags.pack`. Sem efeito no APK.

## Módulo 3 — Comerciantes itinerantes (`comercio`)

### Como o motor funciona (análise estática do DEX)

| Ponto | Comportamento confirmado |
|---|---|
| Escolha do encontro | `SpawnTable.a()`: sorteia raridade (co 66%, un 28%, ra 5%, ur 1%), depois escolhe uniformemente entre linhas elegíveis por nível e condições. Sem linhas no nível sorteado, rebaixa ur→ra→un→co. |
| Catálogo | `Shop.a(String)`: cada `ID#chance` entra se `random(1..100) < chance`, ou seja, probabilidade (chance−1)/100. `chance` 1 nunca sorteia; 100 dá 99%. |
| Capacidade | `Items`: 20 espaços; o excedente é descartado na ordem da lista. |
| Compra | Debita `int(int(valor × mod) × fofoca)`, fofoca de 1,00 a 0,91. **Não remove o item da loja.** |
| Venda | Paga `int(valor × mod) / 4`. **Não adiciona o item à loja.** Só aceita categorias que a loja vende. |
| Persistência | O `Shop` é criado com o `MonsterSpawn` quando o nível é gerado e serializado com `GameLevelData` (JSON libGDX). Reabrir a loja não sorteia de novo; o estoque muda quando o nível é regenerado. |

Consequências: “quantidade” e “esgotar estoque” não existem no motor (`removeItem` vazio é coerente com isso, não um defeito isolado). Estoque estável por encontro e renovação entre encontros já são nativos. A variação de preço disponível sem DEX é o modificador por linha.

`IsDay#`/`IsNight#` foram descartados para variar preço: as condições da linha também bloqueiam o `RESPAWN` do `MonsterSpawn`, o que faria comerciantes sumirem conforme a hora.

### O que foi implementado

Somente dados: `world/spawntables/roads_varsilia.txt`, `roads_sorrowland.txt`, `lannegar.txt` e `ui/strings/names2.txt`.

1. **Faixas de nível disjuntas** (`minLevel`/`maxLevel`) para Armeiro, Alquimista e Viajante Suspeito. Em cada nível existe exatamente uma linha de cada um, então a frequência deles por raridade não muda.
2. **Especialização e progressão**:
   - Armeiro: 1–9 couro reforçado, malha, aço e arcos (mod 1,00); 10–17 floresta, abençoada, assassino, aço azul, prata (1,05); 18+ placa, malha de gelo, placa abençoada e thurami, armas elementais (1,10).
   - Alquimista: 1–9 curas, mana, escudo, resistências, venenos básicos; 10–17 poções maiores, sais elementais, invocações simples; 18+ restauração, resistências épicas, poções sombrias, pergaminhos de restauração e teletransporte (1,05).
   - Viajante Suspeito: mantém 0,8 e a conversa original (inclusive a variável `talked_road_shadymerchant`); 1–12 venenos, anéis menores, armas da geada; 13+ armas elementais, anéis, Pergaminho do Acaso.
3. **Dois especialistas raros novos** (raridade `ra`) em Varsília e Sorrowland, com NPC, retrato e conversa nativos (`road_merchant`):
   - Mascate Viajante (`TRAVELLING_PEDDLER`, mod 1,25): pedras preciosas, peles, troféus de caça e joias simples.
   - Escriba Viajante (`TRAVELLING_SCRIBE`, mod 1,10): pergaminhos utilitários, de invocação e de sabedoria (+7% a +80%), Pergaminho do Acaso e equipamento arcano da série 15xxx.
4. **Lannegar**: Taberneiro (Alquimista viajante/`TRAVELLING_CAVIST`) ganha pão, queijo, carne e maçã; Herbalista ganha Poção Menor de Cura e Poção do Druida da Floresta. Itens originais preservados.

Impacto de frequência: os especialistas ocupam a fatia rara (5% + 1% ultra rara), que antes caía nas linhas incomuns. Cada um aparece em cerca de 3% dos sorteios da tabela; Alquimista e Viajante Suspeito perdem cerca de 18% da participação relativa (ex.: nível 1 em Varsília, 17,0% → 14,0%). Armeiro e todos os encontros comuns ficam iguais. Tabela completa em `inventario_comercial_REV10_4.md`.

### Proteções econômicas (aplicadas pelo atualizador antes de gravar)

O script recusa gerar o APK se qualquer item novo violar:

- ID inexistente, valor ≤ 0, tipo chave, `OnTake` (item de missão), ícone ausente nos atlas;
- `OnUse` com `GainItem`, `GainGold`, `GainTrait`, `GainSkillPoint`, `Travel`, `OpenWorldContainer` ou dano letal; Anel do Comerciante (+2 Fofoca);
- item verificado por missão (`PlayerHasItem`, `LoseItem`) e nunca vendido na base, exceto mercadorias do Mascate que passam no teste de margem;
- revenda a NPC: compra mínima (com fofoca máxima) ≥ 110% do maior ouro pago por unidade em qualquer conversa;
- arbitragem entre lojas: compra mínima > maior venda possível em qualquer loja do jogo (maior modificador encontrado: 1,25);
- item gratuito por arredondamento.

Pergaminhos aleatórios (`Particle#RANDOM`) têm o valor esperado em ouro calculado nos dois regimes do motor (nível < 11 e ≥ 11). O Acaso passa (esperado de 87 a 72 moedas contra preço mínimo 182). **Caos e Destino ficaram fora do padrão**: concedem ponto de habilidade (10%) e talento (9%), o que transformaria progressão em compra. Ficam disponíveis com `--incluir-caos-destino` (Caos 6%, Destino 3%, só no Escriba nível 12+), por decisão do mantenedor.

Avisos preexistentes, preservados por fidelidade à REV10E2: `10115#1` (Etanol) do Taberneiro nunca sorteia; a Orquídea Azul do Herbalista custa 10 e rende 40 na missão única do alquimista de Lannegar.

Observação: o motor multiplica por `float`; com 1,05 alguns preços podem sair 1 moeda abaixo do calculado em `double`. As margens de 10% absorvem isso.

## Compatibilidade com saves

Nenhuma classe, campo serializado ou ID foi alterado ou removido. Encontros já gerados num save continuam com o catálogo antigo (IDs existentes) até o nível ser regenerado; os novos catálogos valem para encontros novos. Não houve teste com save real.

## Resultados estáticos

`validar_REV10_4.py` contra o APK gerado: 35 verificações aprovadas, 0 falhas. Entre elas: 8998 entradas iguais à base exceto os 6 arquivos previstos, método de compressão preservado, CRC íntegro, entradas armazenadas alinhadas, todas as linhas aceitas pelo parser portado de `SpawnTableEntry`, faixas sem sobreposição, cada comerciante original presente nos níveis 1 a 40, IDs e ícones existentes, chaves de texto únicas.

APK de teste assinado com chave descartável: `apksigner verify` aprovado em v1, v2 e v3; zipalign verificado.

## Hashes

| Artefato | SHA-256 |
|---|---|
| Base REV10E2 | `e7d18b553f9792f46b3089d6c70457ae76a35c94beb158da91a21b9bb4d8370f` |
| `Reforged_REV10_4_nao_assinado.apk` (determinístico) | `b873de7f0cc77320a80ca51a5bdd286c537ac8cd7527f14fb7d957d67658f772` |
| `names.txt` antes → depois | `eaef0f74…6b6a` → `7322bb7a…c8ad` |
| `names2.txt` | `1f3be475…530c` → `6199bd24…e2ee` |
| `factions.txt` | `eb6053ae…c641` → `7ed868a5…00ef` |
| `roads_varsilia.txt` | `d22a4550…a3ba` → `cae80562…1637` |
| `roads_sorrowland.txt` | `bf998b99…080e` → `cd6ab9a5…b93b` |
| `lannegar.txt` | `68b04322…27a2` → `2ed4514a…0f4b` |

Hashes completos em `relatorio_REV10_4.json`, gerado a cada execução.

## Limitações e próximos passos

- Sem teste em aparelho. Persistência por save, renovação e preços estão confirmados só pela leitura do código.
- Variação aleatória de preço por encontro exigiria intervenção no DEX (multiplicar `Shop.modifier` na criação). Não foi feita por não ser indispensável; fica como proposta.
- Auditoria de nomes: 181 chaves de `names*.txt` continuam sem PT (lista em `auditoria_nomes_sem_PT.json`), incluindo `HERBALIST`, que aparece em inglês minúsculo. Não alteradas por escopo.
- `roads_test.txt`, lojas fixas, `night_varsilia`, `h13_trader`, `sky_trader` e `g10house` não foram tocados.
