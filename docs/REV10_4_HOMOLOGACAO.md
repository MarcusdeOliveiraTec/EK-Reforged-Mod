# REV10.4 — checklist de homologação

Marque somente com evidência (print, vídeo ou anotação do save usado). Teste estático aprovado não substitui nenhum item abaixo.

## 0. Geração no Termux

- [ ] `pkg install python apksigner` (ou `openjdk-17` e `APKSIGNER_JAR` apontando para um `apksigner.jar`).
- [ ] `python Atualizar_REFORGED_REV10_4.py Reforged_REV10E2_TESTE.apk --verificar` termina com “validacao de catalogos: OK”.
- [ ] `python Atualizar_REFORGED_REV10_4.py Reforged_REV10E2_TESTE.apk --keystore SUA.jks --alias SEU_ALIAS`.
- [ ] Saída diz “certificado identico ao da REV10E2” e existe `Reforged_REV10_4_assinado.apk`.
- [ ] Se aparecer “ASSINATURA RECUSADA” (código 3), não há APK assinado: confira keystore e alias. Nunca desinstale a REV10E2 para contornar, isso apaga os saves.
- [ ] `relatorio_REV10_4.json` → `assinatura.status` = `OK` e `mesmo_certificado_da_base` = `true`.
- [ ] `python validar_REV10_4.py Reforged_REV10E2_TESTE.apk REFORGED_REV10_4/Reforged_REV10_4_assinado.apk` sem FALHA.
- [ ] Anotar o SHA-256 do APK assinado (está em `relatorio_REV10_4.json`).

## 1. Instalação e saves

- [ ] Backup do save atual (EK.bak / exportação do jogo) antes de instalar.
- [ ] Instala por cima da REV10E2 sem pedir desinstalação.
- [ ] Inicializa até o menu, sem travamento.
- [ ] Save antigo carrega; inventário, ouro, missões, reputação e companheiros intactos.
- [ ] Personagem novo inicia normalmente.
- [ ] Salvar, fechar o app e recarregar sem erro.

## 2. Textos e brasões

- [ ] H11 (alucinação): o cão aparece como **Cão Verde Falante**; conversa continua traduzida.
- [ ] Reputação/facções: Solliga mostra brasão próprio (flor de lis vermelha sobre preto), diferente de Whitetower.
- [ ] Whitetower continua com o brasão anterior.
- [ ] Demais brasões da tela de reputação carregam (nenhum vazio).
- [ ] Lamis e Rhoneis continuam com o mesmo brasão (sem alteração nesta revisão; ver proposta no relatório).
- [ ] Nomes traduzidos (amostra): Herborista e Alquimista viajante em Lannegar, Estalajadeiro, Barqueiro, Capitão/Capitã, Comerciante; nomes próprios inalterados.
- [ ] Nenhum nome aparece vazio ou com texto de outra chave.

## 3. Comerciantes itinerantes

Registrar nível do personagem, mapa e itens vistos.

- [ ] Estradas de Varsília, nível 1 a 9: Armeiro com couro reforçado, malha e aço.
- [ ] Nível 10 a 17: Armeiro com malha da floresta/abençoada, aço azul, prata; preços cerca de 5% acima.
- [ ] Nível 18+: Armeiro com placa e armas elementais; preços cerca de 10% acima.
- [ ] Alquimista e Viajante Suspeito abrem a loja; Viajante Suspeito mantém o desconto e a conversa original.
- [ ] Mascate Viajante e Escriba Viajante aparecem com nome em PT-BR e retrato (cerca de 3% dos sorteios cada; 5–6% em Varsília níveis 8–15 e Sorrowland 16–17).
- [ ] Nenhuma loja itinerante abre vazia; os itens garantidos da faixa estão presentes (ex.: Armeiro 18+ com Couraça de Placa e Escudo de Aço).
- [ ] Faixas avançadas mostram variedade (armeiro e alquimista com cerca de 9 a 12 itens).
- [ ] Escriba nível 20+: equipamento arcano avançado (séries 15xxx superiores, cintos e orbes de mago).
- [ ] Pergaminhos do Caos e do Destino não aparecem em nenhum comerciante.
- [ ] Lannegar: Taberneiro e Herbalista abrem a loja com os itens originais e os novos.
- [ ] Nenhuma loja trava a interface ao abrir; ícones de todos os itens aparecem.

## 4. Estoque, persistência e renovação

- [ ] Abrir, fechar e reabrir a mesma loja: itens iguais.
- [ ] Salvar, sair, carregar e reabrir: itens iguais.
- [ ] Comprar um item: continua disponível (comportamento nativo, estoque infinito por catálogo).
- [ ] Vender um item: não aparece no estoque do comerciante (nativo).
- [ ] Após o encontro ser regenerado (outro dia/retorno à região), o catálogo pode mudar.

## 5. Economia

- [ ] Preço de compra confere com `inventario_comercial_REV10_4.md` (± 1 moeda; Fofoca reduz até 9%).
- [ ] Preço de venda ao comerciante ≈ preço/4.
- [ ] Mascate: pedra preciosa comprada dele não rende lucro vendida a Jabal ou a outro NPC.
- [ ] Pergaminho do Acaso comprado não rende ouro líquido em média (amostra de 10 usos).

## 6. Regressão

- [ ] Controles de ataque e movimento como na REV10E2.
- [ ] Lojas fixas de cidades inalteradas (amostra: Lannegar, Varsília, Nova Garand).
- [ ] Missões protegidas e drops da REV10E2 inalterados (amostra).

## Resultado

- [ ] Aprovado pelo mantenedor em ___/___/2026, aparelho ________, Android ___.
- [ ] Somente então avaliar atualização da Release (README e Release não foram alterados).
