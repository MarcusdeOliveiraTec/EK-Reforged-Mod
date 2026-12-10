# REV07 — escopo aprovado

## Controles (prioridade crítica)
Ataque permanece acionado após soltar o dedo, interrompido ao abrir inventário; movimento ocasionalmente permanece ativo. Auditar libGDX AndroidInput, AndroidMultiTouchHandler, Touchpad, listeners de ataque e estados do jogo. Verificar ACTION_UP, POINTER_UP, CANCEL, perda de foco e pausa; liberar apenas os estados apropriados. Preservar ataque contínuo intencional e movimento simultâneo. Comparar com experiência do Sorrow sem presumir compatibilidade. Confirmar causa e criar testes de regressão.

## Dados
- Revisar equipamentos de mago novos das REV05/06. Preço maior deve corresponder a progressão real na mesma categoria: armas com dano/DPS e mana coerentes; vestimentas com defesa, vida e mana; acessórios com benefícios principais coerentes. Atributos secundários podem variar. Não enfraquecer outras classes.
- Lobos brancos não devem derrubar quase sempre Cajado da Maré Fria. Auditar semântica de loot, grupos compartilhados e seleção ponderada; diversificar recompensas temáticas de acordo com nível e dificuldade.
- Chance total de novo equipamento: comum 1–3%, resistente 3–6%, elite 6–12%, encontro raro 10–20%, minichefe 20–40%, chefe 50–65%, chefe superior 65–80%. Ajustar à engine e testar distribuição.
- Calibrar XP e moedas de chefes por nível, dificuldade e possibilidade de repetição. Referências iniciais para chefes: XP +150–250%, moedas +200–300%; não aplicar cegamente nem multiplicar recompensas compartilhadas com inimigos comuns.
- Pergaminhos originais +7/10/15% intactos. Novos +50/60/80% mantêm exploração e ganham comerciantes progressivamente mais especiais.
- Valores base de peles: urso comum mínimo 150, polar 200, inverno 350; demais intactas. Confirmar IDs.
- Localização: fragmentos em inglês de missões de prefeitura (camp, mountains, direções), nomes de NPCs e criaturas, inclusive cervos. Auditar textos dinâmicos e recursos de dados; preservar marcadores e IDs.

## Aceitação
Comparação de dados antes/depois; simulação de drops conforme parser real; integridade e hashes; compilação reproduzível; assinatura local compatível com REV06; teste físico de toque simples, multitoque, interrupções, inventário, ataque mantido e movimento simultâneo. Entregar atualizador pequeno, sem chave embutida. Nenhuma alteração REV07 implementada ainda.
