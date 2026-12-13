# Exiled Kingdoms: Unchated Lands

Registro de decisões e ideias — 13/12/2026. Grafia escolhida pelo mantenedor: **Unchated Lands**. Projeto futuro independente; repositório próprio a criar (nome sugerido EK-Unchated-Lands, inicialmente privado). Este arquivo é um registro temporário no repositório Reforged, não anúncio de implementação.

## Ordem e limites
- Finalizar REV10.4 do Reforged, avaliar checklist e homologar no Android antes de iniciar Unchated Lands.
- Usar a REV10.4 homologada como candidata a base, preservando as melhorias acumuladas da REV10E2, IDs, progressão, inventário, reputação, companheiros, missões e saves. Testar EK.bak, inclusive partida em andamento e personagem novo. Package ID e coexistência dos apps ainda a decidir; não garantir compatibilidade sem teste.
- Não importar novas versões do Sorrow. Conteúdo herdado será auditado; preservar créditos e dependências necessárias.
- Não incorporar mods inteiros indiscriminadamente: avaliar diferenças reais, compatibilidade Android/PC, custo, desempenho, dependências e autorização dos autores. Não substituir o DEX integralmente. Novos itens só se trouxerem valor real.
- Manter Reforged como projeto independente. Novo versionamento preliminar 0.1 alpha; fases e numeração sujeitas à auditoria.

## Identidade e ambientação
- Posteriormente criar imagem de abertura própria no lugar da imagem do Reforged, preservando demais imagens da sequência e a apresentação “logo do mod:”. Criar novo ícone do aplicativo. Não gerar imagens nesta etapa.
- Revisar áudio (música, combate, magia, criaturas, ambientes), ícones, retratos, sprites, aparência de armas e armaduras no inventário e no personagem, cenários, vegetação, iluminação e interface. Preservar identidade medieval de EK e desempenho mobile.
- Retirar ou substituir NPCs hostis tematicamente deslocados: prostitutas, cafetões e fisiculturistas. Propostas: salteadoras, assassinas, mercenárias, líderes criminosos, gladiadores e brutamontes. Auditar IDs, facções, diálogos, sprites, loot, habilidades e dependências antes de mudar.
- Investigar especificamente a prostituta de Nova Garand: se a única função for roubar moedas, remover o encontro; se houver outras funções, apresentar alternativas para decisão. Não presumir o resultado.

## Mundo, gameplay e economia
- Priorizar novos mapas, cidades, vilas, regiões, locais, masmorras, ruínas, NPCs, missões, histórias, chefes e criaturas.
- Comparar os sistemas de dificuldade, progressão, XP, ouro, saques, combate, habilidades e companheiros de outros mods com o sistema existente. Adotar apenas o que for comprovadamente melhor; proteger iniciantes de todas as classes e encontros de missão (cogumelo, Sargos, arenas, perda de equipamento e similares).
- Garantir ao menos um saque útil nos recipientes destinados a loot (baús, caixas, barris, sarcófagos etc.), proporcional a região, tipo e desafio. Excluir recipientes de missão, narrativos, já saqueados ou intencionalmente vazios. Não repor loot indevidamente.
- Recompensas: ouro, consumíveis, ingredientes e equipamentos coerentes; baús secretos/trancados/de chefes podem ter recompensas mais valiosas. Avaliar preços gerais após comparar cada mod, sem inflação automática.
- Preservar comerciantes itinerantes da REV10.4, pergaminhos do Acaso/Caos/Destino, emboscadas, Fúria do Mundo, proteções e demais melhorias existentes até decisão fundamentada de substituição.

## Banco de ideias (propostas, não aprovação automática)
1. Caravanas comerciais; 2. patrulhas de facções; 3. masmorras com histórias próprias; 4. chefes com habilidades e fraquezas exclusivas; 5. diferenciação visual dos equipamentos; 6. missões com desfechos distintos; 7. novas utilidades para ingredientes; 8. áreas secretas e tesouros; 9. expansão de companheiros; 10. eventos aleatórios de viagem; 11. inimigos regionais; 12. missões de reputação; 13. diário de missões; 14. equilíbrio entre classes; 15. reaproveitar locais sem função; 16. sons ambientes regionais.

### Economia comercial (registrado em 13/12/2026 a partir da REV10.4; não implementar antes da homologação)
Limites do motor confirmados na REV10.4 por análise estática do DEX (detalhes em `docs/REV10_4_RELATORIO.md`). Cada item exige intervenção no DEX ou em serialização e precisa de teste de saves antigos.
17. **Estoque limitado por quantidade.** Hoje a compra não remove o item da loja (`Shop.removeItem` vazio, catálogo infinito por encontro). Exige decrementar `Items.stackUnits` na compra, tratar quantidade zero e garantir que o JSON do save aceite o novo estado. Habilitaria reintroduzir Caos e Destino em comerciantes com uma unidade.
18. **Preços aleatórios por encontro.** Multiplicar `Shop.modifier` por um fator sorteado na criação do `Shop` (persistido no save). Manter as proteções contra revenda a NPC e arbitragem entre lojas.
19. **Frequência ponderada dos comerciantes.** `SpawnTable.a(Rarity)` sorteia uniformemente; um peso por linha permitiria 5–7% constantes para Mascate e Escriba em todos os níveis, sem as janelas da REV10.4 e sem reduzir outros encontros.
20. **Especialização comercial regional mais ampla.** Catálogos por região e facção (Varsília, Mercia, Ilmara, Thuram, Sorrowland), mercadorias locais e compradores especializados, aproveitando as faixas de nível da REV10.4.
21. **Renovação comercial avançada.** Hoje o estoque muda só quando o nível é regenerado. Proposta: renovação por tempo de jogo, por reputação ou por evento, com registro no save.

## Radar de mods — referências reunidas nas conversas
Links históricos para pesquisa; disponibilidade, versão, autoria, conteúdo e licenças precisam de confirmação antes de integração. Nenhum recurso externo foi incorporado por este registro.
| Mod | Referência | Interesse/estado |
|---|---|---|
| ENB Mod+ (Lamrofen) | https://steamcommunity.com/sharedfiles/filedetails/?id=2614558828 | Primeira fonte a auditar; usuário confirmou que já baixou. Visual de equipamento, sons, cenários, missões, mercenários, comportamento de NPCs e possível progressão. Reforged já pode conter parte. |
| ENB APK em inglês | https://drive.google.com/file/d/1NLFEBGjYoIUwpUwUjhMfOnatICb3tS_K/view?usp=drivesdk | Referência de download mencionada anteriormente; confirmar versão do arquivo baixado. |
| Vanilla With Choco Chips | https://www.reddit.com/r/ExiledKingdoms/comments/1lq677f/exiled_kingdoms_vanilla_with_choco_chips_visual/ | PC; ícones, sprites, projéteis. |
| Graphics Overhaul | https://www.reddit.com/r/ExiledKingdoms/comments/1yhl4uv/exiled_kingdoms_graphics_overhaul_morning_in/ | PC; vegetação, iluminação, cenários, áudio ambiente; verificar variante sem Sorrow e disponibilidade. |
| Insane and Nightmare Difficulty | https://www.nexusmods.com/exiledkingdoms/mods/5 | Comparar dificuldade e implementação; verificar permissões. |
| Multiple Companions + UI Overhaul | https://www.nexusmods.com/exiledkingdoms/mods/2 | Companheiros e interface; avaliar seletivamente. |
| Exiled Kingdoms: Blaffarne | https://www.reddit.com/r/ExiledKingdoms/comments/1xku72h/vistas_previas_de_mod_exiled_kingdoms_blaffarne/ | Possível expansão territorial; disponibilidade não confirmada. |
| VDiego e RexDeluxe | https://steamcommunity.com/app/788270/guides/ | Investigar conteúdo já incorporado ao Reforged; sem link individual confirmado. |
| The Ultimate Remix | https://www.reddit.com/r/ExiledKingdoms/ | Referência de fusão comunitária; não usar como base, avaliar seletivamente se necessário. |
| Sorrow / Sorrowlands | — | Não usar como nova fonte, por decisão do mantenedor. Preservar créditos do conteúdo herdado. |

Catálogos gerais: https://www.nexusmods.com/exiledkingdoms/mods/ e https://steamcommunity.com/app/788270/guides/

## Método de auditoria
Para cada mod: registrar versão, autor, link, hash, plataforma, licença/permissões, recursos exclusivos, duplicações, dependências, IDs conflitantes, impacto em saves e desempenho, decisão (aproveitar integral/parcial, adaptar, descartar). Testes de inicialização, assinatura, atlas, DEX, importação de saves, missões protegidas e progressão inicial/avançada. Não publicar APK, DEX ou recursos de terceiros sem autorização; nunca publicar chaves ou saves.

## Roadmap preliminar
0.1 base/identidade/saves; 0.2 auditoria ENB e revisão temática; 0.3 visual/áudio; 0.4 loot/economia; 0.5 dificuldade/progressão; 0.6 expansão de mundo/missões; 1.0 consolidação. Ordem revisável. Status atual: pausado até homologação REV10.4. Nenhuma integração iniciada.
