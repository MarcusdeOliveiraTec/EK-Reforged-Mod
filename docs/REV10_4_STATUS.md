# REV10.4 — handoff técnico (13/12/2026)

## Atualização: implementação de dados concluída (Claude, 13/12/2026)

As pendências 2 a 9 abaixo foram executadas; detalhes, evidências e hashes em `docs/REV10_4_RELATORIO.md`, teste no aparelho em `docs/REV10_4_HOMOLOGACAO.md`.

- `FDUtils.a(1,100)` é inclusivo (1..100): `ID#chance` entra com probabilidade (chance−1)/100; `#1` nunca, `#100` 99%.
- Compra não remove item da loja e venda não adiciona: o catálogo é infinito por instância. `Shop` e `Items` são serializados com `GameLevelData` no save (JSON libGDX); o sorteio ocorre uma vez, na criação do `MonsterSpawn`.
- Preço de compra `int(int(valor×mod)×fofoca)` com fofoca 1,00–0,91; venda `int(valor×mod)/4`. Loja tem 20 espaços.
- `GREEN_DOG` está em `ui/strings/names.txt` (coluna PT vazia) e foi traduzido. Solliga passou a `flag14` (livre no atlas); Whitetower mantém `flag23`. `flags_linear.pack` só é usado no modo desktop.
- Atualizador `scripts/Atualizar_REFORGED_REV10_4.py` (somente dados, sem DEX) e testes `scripts/validar_REV10_4.py` criados. Validação estática: 35/35 na primeira entrega. Sem teste Android.
- Revisão complementar (13/12): itens garantidos e catálogos ampliados nas faixas 10+, Escriba nível 20+, frequência ampliada dos especialistas em janelas de nível, Caos/Destino só em drops, módulo `nomes` (136 chaves), auditoria de Rhoneis/Lamis e dos demais comerciantes, assinatura estrita. Validação estática 39/39. Pendências de decisão no fim de `REV10_4_RELATORIO.md`.
- Versão candidata (13/12): Lamis em `flag25`, Pele de Urso fora do Fora da lei noturno, Taberneiro e Herbalista com produto garantido, módulo `itens` (44 correções de texto PT em produtos vendidos), assinatura também por `.pk8`, guia `REV10_4_ASSINATURA_LOCAL.md`, ideias comerciais registradas em `UNCHATED_LANDS.md` (17 a 21). Validação estática 50/50. Aguardando teste Android.
- Documentação pública (13/12): `docs/publico/` (novidades, guia dos comerciantes, inventário e relatório técnico para jogadores) e plano interno da Release em `docs/REV10_4_RELEASE_PLANO.md`. Release não publicada; aguarda homologação física e autorização.

---


## Estado e proteção da base

- Desenvolvimento pausado para transferência. Branch `feat/rev10.4-traveling-merchants`, criada localmente a partir de `origin/main`.
- APK REV10E2 obtido da Release pública e preservado fora do Git em `/tmp/ek-reforged/REV10E2-original-preserved.apk`.
- SHA-256: `e7d18b553f9792f46b3089d6c70457ae76a35c94beb158da91a21b9bb4d8370f`; tamanho 338050882 bytes.
- ZIP testado sem erro. A extração privada está em `/tmp/ek-reforged/extracted`, com 8213 arquivos em `assets/data`.
- Não incluir APK, DEX, assets, dados proprietários, save ou chave privada em commits. No handoff atual, o único arquivo proposto para commit é esta documentação.

## Formatos e comerciantes (evidências observadas)

Tabelas em `assets/data/world/spawntables/*.txt` usam TSV com cabeçalho dependente da família de tabela. Para o formato visto em `roads_varsilia.txt` / `roads_sorrowland.txt` e `h13_trader.txt`, o cabeçalho inclui `spawn_id`, `conversation`, `shop_items`, `shop_modifier`, condições, raridade/facção e níveis. A ordem deve ser lida do cabeçalho real do arquivo; não aplicar índices de uma família a outra. Tabelas tradicionais como `lannegar.txt` usam cabeçalho `spawn_id`, `name`, `name_ES`, `wander`, `portrait`, `conversation`, `shop`, `shop_modifier`, `tag`, `chancemin` etc.

Comerciantes observados diretamente:

| Arquivo | Spawn/nome | Conversa | Catálogo atual/observação |
|---|---|---|---|
| `assets/data/world/spawntables/roads_varsilia.txt` | `villager_male_red` / `TRAVELLING_ARMORER` | `road_merchant` | Lista explícita de armas/armaduras, com sufixos `#chance`; `shop_modifier` vazio no registro observado |
| mesmo | `villager_male_blue` / `TRAVELLING_ALCHEMIST` | `road_merchant` | Poções/ingredientes e alguns consumíveis com chances explícitas; modificador vazio |
| mesmo | `varannari_male` / `VARANNARI_LEADER` | `varannari_hunters` | Encontro Varannari móvel; condições `AreaIsnt#D9;AreaIsnt#E9`; catálogos/lojas conforme spawn aliado podem diferir |
| mesmo | `bandit_male` / `SHADY_TRAVELLER` | `road_shadymerchant` | Itens listados e modificador `0.8` no registro encontrado |
| `assets/data/world/spawntables/roads_sorrowland.txt` | `villager_male_red` / `TRAVELLING_ARMORER` | `road_merchant` | Catálogo igual ou muito próximo ao de Varsilia; requer diff integral antes de edição |
| mesmo | `villager_male_blue` / `TRAVELLING_ALCHEMIST` | `road_merchant` | Catálogo igual ou muito próximo ao de Varsilia |
| `assets/data/world/spawntables/lannegar.txt` | `villager_male_blue` / `TRAVELLING_CAVIST` | `road_merchant` | IDs observados: `5026#95,5029#95,5037#95,5038#10,10114#70,10115#1` |
| mesmo | `villager_male_green` / `HERBALIST` | `road_merchant` | IDs observados: `2100#95,2101#95,2102#95,2103#95,2104#70,2105#65,10359#55` |
| `assets/data/world/spawntables/h13_trader.txt` | `villager_male_purple` / `SHADY_TRAVELLER` | `H13_trader_talk` | Lista explícita inclui IDs `101#100`, `5001#95`, `5021#95`, `5008#85`, `5009#85`, `5011#80`, `5010#95`, `5012#25`, `5003#70`, `5005#70`, `5006#40`, `5014#20`, `5015#20`, `5016#15`, `5052#15`, `5030#10`, `6012#10`, `6008#10`, `6013#10`, `381#100` |

Outros arquivos candidatos existem em `world/spawntables` (`sky_trader.txt`, `new_anthur.txt`, tabelas urbanas e regionais etc.). O inventário acima NÃO é integral; cada registro deve ser auditado e mapeado à região/objeto TMX antes de qualquer catálogo.

`roads_test.txt` contém registro de armeiro de teste e não deve ser alterado como conteúdo jogável sem confirmação de referência de mapa.

### Semântica comercial confirmada no DEX decompilado

- Classe `net.fdgames.GameWorld.SpawnTableEntry`, construtor `SpawnTableEntry(String)`: parseia linha TSV por colunas. Armazena `shopItems`, `shopModifier`; os dados base de spawn/conversa ficam em `spawnData`.
- Classe `net.fdgames.GameEntities.Helpers.Shop`, construtor `Shop(String,String)`: inicializa uma `Items`, transforma a lista `shop_items` via `Shop.a(String)`, chama `b(itemId)` para inserir cada ID e define `modifier` como 1.0 se o valor estiver vazio, ou faz `Float.parseFloat`.
- `Shop.a(String)`: separa por vírgula. Token sem `#` é incluído diretamente. Token `ID#chance` chama `FDUtils.a(1,100) < chance`; o item só é incluído se a comparação estrita for verdadeira. Portanto `#100` não deve ser descrito como garantido sem conferir os limites inclusivos de `FDUtils.a`; se o resultado for 1–100, `#100` satisfaz 99 valores e `#1` nenhum. Os limites reais do método ainda não foram conferidos diretamente, então as probabilidades efetivas permanecem pendentes. Para disponibilidade garantida, usar token sem `#`, conforme o parser observado.
- Essa seleção é executada durante a construção da Shop, não a cada abertura da tela comercial. Variação por instância/spawn é compatível com o mecanismo nativo.
- `Shop.b(int)` adiciona item e atualiza flags de categorias vendidas conforme o tipo de `Rules.c(id)`.
- `Shop.h()` devolve a coleção `Items`; `getItem(int)` delega a `Items.d(index)`; `removeItem(int)` em `Shop` está vazio. Isto, isoladamente, NÃO prova defeito: a interface pode alterar `Items` diretamente. `Shop.a(int)`, `Shop.b()`, `Shop.c()`, `Shop.c(int)`, `Shop.d()` da interface `Lootable` vistos no decompilado são vazios/no-op; confirmar chamadas reais de UI e Item antes de concluir.
- `net.fdgames.GameEntities.Final.MonsterSpawn`, construtor observado no JADX: instancia Shop dos campos `eVar.g`/`eVar.h` (correspondentes aos valores comerciais do spawn) e adiciona loja ao `GameLevel` quando necessário.
- `net.fdgames.GameLevel.GameLevelData`: contém `ArrayList<Shop> shops`; `a(int)` procura loja por owner ID; um método de respawn/recriação limpa `shops` (`shops.clear()`, observado por volta da linha 613 no fonte JADX). Não foi comprovado ainda o método exato de serialização de Shop/Items nem se quantidade restante persiste após save/load. Não alegar isso validado.
- Método utilitário `e.a.b.b` inclui caminhos para processar `staticNPC` com `shop_items`/`shop_modifier` (linhas locais JADX ~513–628) e outro acesso perto da linha ~725. Esse nome ofuscado precisa ser resolvido no Smali e contextualizado antes de editar.

## Cão Verde Falante

- `assets/data/tmx/H11_halluc.tmx`, objeto Tiled `name="dog"`, `type="spawn"`, ID de objeto 2: propriedades `conversation=H11_dog`, `spawn=wolf_glowing`, `name=@GREEN_DOG`, `portrait=240`, `faction=neutral`, `wander=2`.
- A chave apresentada ao jogador é `GREEN_DOG`; alterar a localização correspondente, não o identificador, spawn, retrato ou diálogo.
- Diálogo está em `assets/data/conversations/H11_dog.txt`; arquivo localizado também em variantes linguísticas. O mantenedor informou que diálogos estão traduzidos; preservá-los.
- O idioma PT é provável em arquivo de localização de nomes (buscar chave `GREEN_DOG` na estrutura real de rules/localization antes de editar). A alteração ainda não foi aplicada.

## Brasões e referências

- `assets/data/world/factions.txt`: `town_whitetower` (código 20) e `town_solliga` (código 23) apontam ambos a `flag23`.
- `assets/data/graphics/flags.pack` contém entrada `flag23` (linha observada ~102); logo, não é referência ausente no atlas normal.
- `flags.png`, `flags2.png`, `flags3.png`, `flags.pack` e `flags_linear.pack` existem no APK. Não foi produzida folha de contato nem comparado visualmente o UV/retângulo normal vs linear. Não substituir `flag23`, pois é compartilhado por Whitetower.
- Outros nomes `flagN` aparecem no pack, mas inventário de facções vs atlas está pendente.

## Ferramentas e comandos reproduzíveis

Base privada e ferramentas foram preparadas fora do Git:

```sh
mkdir -p /tmp/ek-reforged/tool-home /tmp/ek-reforged/config/jadx /tmp/ek-reforged/cache
export HOME=/tmp/ek-reforged/tool-home
export XDG_CONFIG_HOME=/tmp/ek-reforged/config
export XDG_CACHE_HOME=/tmp/ek-reforged/cache
/tmp/rev07-dex-tools/bin/jadx --version
/tmp/rev07-dex-tools/bin/jadx --no-res -d /tmp/ek-reforged/decompiled /tmp/ek-reforged/REV10E2-original-preserved.apk
```

JADX reportou 11 erros no processamento geral, mas produziu ao menos as classes comerciais nomeadas acima. Os nomes das 11 classes/métodos que falharam NÃO foram salvos no checkpoint e permanecem não identificados; não inventar. Inspecionar a saída/log e completar a lista se necessário.

Toolchain disponível em `/tmp/rev07-dex-tools`: JADX 1.5.7, Apktool 3.0.3, Smali/Baksmali 2.5.2. Para desmontar sem extrair APK de novo:

```sh
/tmp/rev07-dex-tools/bin/baksmali d /tmp/ek-reforged/extracted/classes.dex -o /tmp/ek-reforged/smali
```

Inspeção dos recursos:

```sh
unzip -t /tmp/ek-reforged/REV10E2-original-preserved.apk
rg -n 'shop_items|shop_modifier' /tmp/ek-reforged/extracted/assets/data/world/spawntables
rg -n 'H11_dog|GREEN_DOG' /tmp/ek-reforged/extracted/assets/data
rg -n 'flag23|^town_' /tmp/ek-reforged/extracted/assets/data/world/factions.txt
```

O repositório atual não tem APK/DEX proprietário; tudo acima é apenas na cópia privada `/tmp`.

## Pendências para o próximo agente

1. Não reiniciar download, validação de SHA ou extração já registrada, salvo se arquivos locais não existirem.
2. Fazer inventário integral automatizado dos arquivos `world/spawntables`, cruzar spawn IDs com mapas/TMX e referências, catalogar preços efetivos dos itens via `rules/items.txt`, categorizar comércio e produzir CSV/JSON antes/depois.
3. Validar todos IDs comerciais e proteger IDs de missão/itens únicos; aplicar catálogos modulares apenas nas lojas itinerantes confirmadas. Não editar lojas fixas nem `roads_test`.
4. Ler diretamente Smali/DEX dos métodos cuja descompilação falhou e rastrear todas as referências a `Shop.items`/`Items`, ações de compra/venda/transferência, preço, arredondamento e save/load de `GameLevelData`, `Shop` e `Items`.
5. Conferir `FDUtils.a(int,int)` para bounds aleatórios. Sem necessidade provada, não alterar motor.
6. Localizar a tabela de localização da chave `GREEN_DOG`; mudar apenas o texto PT para `Cão Verde Falante` e provar diff de uma célula.
7. Decodificar atlas normal e linear, mapear UVs e gerar folha de contato identificada por nome. Auditar consumidores de todas as facções; não mudar `flag23` compartilhado sem explicação e teste visual de Solliga e Whitetower.
8. Criar atualizador Python modular com hash de base obrigatório, saída separada, módulos independentes (lojas/DEX/localização/atlas), dry-run, backup e verificação de diferenças/referências. Empacotamento/assinatura Termux local sem segredo embutido.
9. Gerar relatório Markdown/JSON, hash dos artefatos privados e checklist Android. Testar save antigo/novo, lojas, compra/venda, fechamento/reabertura, respawn, save/load, economia e inicialização. DEX não validado até ART/Android.

## Limitações reais neste checkpoint

- Nenhuma alteração de produção foi implementada; nenhum atualizador ou APK REV10.4 foi gerado.
- Sem teste em Android/emulador, sem confirmação de persistência econômica e sem assinatura compatível comprovada.
- 11 erros de JADX foram reportados, mas identificação individual não ficou disponível nos logs preservados.
- Sem evidência visual dos brasões; a duplicação `flag23` é fato de configuração, intenção/correção não determinada.
- `GREEN_DOG` foi rastreado do mapa ao símbolo de localização, mas a linha de localização final ainda precisa ser encontrada.
- Nenhuma funcionalidade de Unchated Lands iniciada.

## Fluxos de execução mapeados até aqui

1. A tabela de spawn fornece os campos da loja. `SpawnTableEntry(String)` faz o parse da linha e guarda `shopItems` e `shopModifier` junto aos dados do spawn.
2. Ao construir `MonsterSpawn`, o caminho observado instancia `Shop(String,String)` usando esses campos. A construção da loja parseia a lista de produtos uma vez e popula `Items` por `Shop.b(int)`; assim a seleção aleatória é por instância da loja, não por abertura da tela, segundo o caminho estático visto.
3. `GameLevelData` mantém a coleção `shops`, consulta uma loja por identificador de proprietário via `a(int)` e limpa a coleção em um caminho de respawn/recriação. Não foi rastreado o ciclo completo de criação e destruição em todos os tipos de encontro.
4. A tela de comércio, os handlers de compra/venda, a mutação direta de `Items`, o cálculo monetário e a serialização/desserialização não foram fechados. A persistência de quantidades e estoque remanescente é desconhecida. A estabilidade ao fechar/abrir e a não exploração econômica não foram testadas.

## Referências comerciais adicionais e formatos

- Caminho de dados confirmado para regras: `assets/data/rules/items.txt` (o inventário de itens/preços ainda não foi cruzado integralmente com lojas).
- Caminho de conversas: `assets/data/conversations/`; os nomes de conversa vistos incluem `road_merchant`, `road_shadymerchant`, `varannari_hunters` e `H13_trader_talk`.
- As tabelas de spawn são texto delimitado por tabulações. A família legacy `lannegar.txt` possui cabeçalho próprio com colunas de nome, retrato, conversa, `shop`, `shop_modifier`, tags e chance mínima; tabelas de estrada observadas usam `shop_items` e podem incluir condições e campos adicionais. Parser/edição deve obter índices do cabeçalho de cada arquivo, não assumir formato único.
- `SpawnTableEntry(String)` é evidência do parser de registros; `Shop(String,String)` e `Shop.a(String)` são evidência do parser do catálogo. Os nomes de métodos `a/b/c/...` são sobrecargas descompiladas e precisam ser citados com classe e assinatura (ou endereço Smali) em qualquer relatório posterior.

## Métodos/elementos vistos versus não rastreados

| Classe/elemento | Evidência registrada | Ainda não demonstrado |
|---|---|---|
| `net.fdgames.GameWorld.SpawnTableEntry` — `<init>(String)` | Parse TSV, campos de spawn/loja | Todas as variantes de cabeçalho e consumidores |
| `net.fdgames.GameEntities.Helpers.Shop` — `<init>()`, `<init>(String,String)`, `a(String)`, `b(int)`, `h()`, `getItem(int)`, `removeItem(int)` | Criação do catálogo, inclusão, acesso à coleção e método vazio `removeItem(int)` | Mutação real de compra/venda, razão de no-op e concorrência |
| `net.fdgames.GameEntities.Final.MonsterSpawn` — construtor observado | Cria loja a partir dos campos do spawn | Condições completas por tipo de spawn/renascimento |
| `net.fdgames.GameLevel.GameLevelData` — `a(int)` e caminho de respawn | Busca por owner e limpeza de `shops` | Serialização/deserialização e save/load da coleção |
| `e.a.b.b` — classe obfuscada | Acessos ao parse de `staticNPC`, `shop_items` e `shop_modifier` no fonte JADX | Nome lógico, caminho Smali, chamadas e relação exata com mapas |
| `FDUtils.a(int,int)` | Chamada `a(1,100)` no cálculo de chance | Bounds e distribuição exatos |

`removeItem(int)` vazio foi visto no wrapper `Shop`, não constitui sozinho falha: `Shop.h()` expõe `Items`, e a UI pode operar diretamente nessa coleção. A instrução/caminho de compra e de venda continua por rastrear; não concluir reposição nem ausência de persistência a partir desse wrapper.

## Registro de execução e escopo da transferência

Ferramentas efetivamente utilizadas: `curl` para obtenção da Release, `sha256sum`, `unzip -t`/extração, `rg`, JADX e inspeção de arquivos de texto/XML. Baksmali/Apktool/Smali estão disponíveis no diretório temporário informado, mas não há evidência registrada de uma desmontagem Smali concluída nesta etapa; comandos listados acima são procedimentos para continuação, não alegação de análise já feita.

Não há implementação para transferir neste checkpoint. O trabalho solicitado aqui é exclusivamente documentação de handoff. O novo agente deve começar pelas pendências listadas, conferindo a permanência dos caminhos `/tmp` antes de depender deles; são arquivos temporários privados, não artefatos garantidos pelo Git.

---

## Checkpoint anterior registrado na main (b7c0c6e), preservado na íntegra

### REV10.4 — checkpoint de desenvolvimento
13/12/2026. Frente ativa; Unchated Lands permanece pausado até homologação.

## Base
REV10E2, inicialização confirmada pelo mantenedor. Segundo relatório do Codex: APK preservado em /tmp/ek-reforged/REV10E2-original-preserved.apk, 338050882 bytes, SHA-256 e7d18b553f9792f46b3089d6c70457ae76a35c94beb158da91a21b9bb4d8370f; ZIP aprovado; 8213 arquivos em assets/data extraídos. Branch feat/rev10.4-traveling-merchants criada no ambiente do Codex. Esses resultados locais são reportados pelo Codex, não reexecutados neste registro.

## Evidências reportadas no último checkpoint
- world/spawntables tem campos de loja, modificador e produtos. Estradas de Varsilia e Sorrowland definem armeiro, alquimista e viajantes suspeitos; Lannegar define comerciante de cavernas e herbalista.
- Solliga e Whitetower referenciam flag23 em world/factions.txt; flag23 existe em graphics/flags.pack. Causa gráfica e intencionalidade da duplicação não confirmadas.
- Talking green dog ainda não localizado com segurança.
- DEX ainda não analisado, persistência/renovação de estoque e preços variáveis não confirmados. Nenhuma implementação, atualizador ou APK de teste produzido nesta etapa.

## Escopo ativo
Especializar comerciantes itinerantes e diversificar estoques com itens existentes úteis, ingredientes, joias, peles, poções, pergaminhos de XP e do Destino; manter acesso adequado por nível, região e classe. Referência preliminar de raridade 40/30/20/8/2% e preço -25/-10/0/+15/+30%, condicionadas ao funcionamento real. Investigar persistência por encontro/save, renovação, quantidades, compras/vendas, preços e prevenção de arbitragem. Preservar lojas fixas, itens únicos de missão, economia e demais melhorias da REV10E2. Traduzir somente nome do Cão Verde Falante quando identificado; auditar nomes restantes e corrigir brasões mediante evidência. Não integrar outros mods nem substituir NPCs temáticos nesta revisão.

## Checklist de entrega e homologação
- [x] Base baixada, hash e extração reportados pelo Codex.
- [x] Campos comerciais identificados (relato Codex).
- [ ] Inventário de comerciantes, formatos, IDs e referências reais.
- [ ] Rastrear shop_items/shop_modifier, criação da loja, instância de encontro, geração e persistência, serialização e preço final no motor.
- [ ] Implementar e validar catálogos úteis e especializações.
- [ ] Estoque variável e estável por encontro/save, preços e proteções econômicas quando suportados.
- [ ] Localizar/corrigir Cão Verde Falante e nomes confirmados.
- [ ] Diagnosticar e corrigir brasão de Solliga, revisar atlas normal/linear e demais facções.
- [ ] Atualizador Python Termux com hash de base, saída separada e assinatura compatível local; APK de teste se possível.
- [ ] Testes estáticos de referências, dados, ZIP, assinatura, DEX, atlas; relatório antes/depois e hashes.
- [ ] Teste Android: inicialização, save antigo, personagem novo, comércio, compra/venda, estoque após fechar/reabrir e salvar/carregar, renovação entre encontros, preços, missões e controles.
- [ ] Homologação pelo mantenedor; somente então atualizar Release existente se redistribuição autorizada.

Separar alterações seguras de dados e alterações do motor para diagnóstico. Não afirmar persistência ou homologação sem evidência. Em caso de falta de ferramentas, instalar dependências compatíveis ou registrar erro concreto e avançar nas partes independentes. Não expor recursos proprietários, APKs, DEX, chaves ou saves no Git. README e Release pública não devem ser alterados durante desenvolvimento.
