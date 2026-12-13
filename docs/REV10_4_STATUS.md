# REV10.4 — checkpoint de desenvolvimento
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
