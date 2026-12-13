# REV10.4 — plano da Release (interno)

**Não publicar antes de:**

1. checklist `docs/REV10_4_HOMOLOGACAO.md` concluído com evidência;
2. autorização expressa do mantenedor;
3. confirmação de que a redistribuição do APK está autorizada, conforme `AGENTS.md`.

Até lá, README, `main` e Releases existentes não mudam.

## Arquivos da Release (todos individuais para download)

| Arquivo | Origem | Observação |
|---|---|---|
| `Reforged_REV10_4.apk` | `REFORGED_REV10_4/Reforged_REV10_4_assinado.apk`, renomeado | Assinado no aparelho do mantenedor; `assinatura.status = OK` no relatório |
| `Atualizar_REFORGED_REV10_4.py` | `scripts/` | Sem chave, senha ou caminho pessoal |
| `validar_REV10_4.py` | `scripts/` | Opcional, recomendado para quem usa o atualizador |
| `REV10_4_NOVIDADES.md` | `docs/publico/` | |
| `REV10_4_GUIA_COMERCIANTES.md` | `docs/publico/` | |
| `REV10_4_INVENTARIO_COMERCIAL.md` | `docs/publico/` | |
| `REV10_4_RELATORIO_TECNICO.md` | `docs/publico/` | |
| `REV10_4_DOCUMENTACAO.zip` | os quatro `.md` acima, `LEIAME.md` e um `SHA256SUMS.txt` próprio | |
| `SHA256SUMS.txt` | gerado na hora (abaixo) | Cobre todos os arquivos da Release |

Não publicar:

- APK sem assinatura ou com chave de teste;
- keystore, `.pk8`, senhas ou saves;
- `relatorio_REV10_4.json` e demais saídas de trabalho do atualizador (o essencial já está no relatório técnico);
- documentos internos (`REV10_4_HOMOLOGACAO.md`, `REV10_4_ASSINATURA_LOCAL.md`, `REV10_4_STATUS.md`, `UNCHATED_LANDS.md`).

Nomes de arquivo sem `|` e sem espaços.

## Gerar os hashes

Na pasta com os arquivos finais:

```sh
sha256sum Reforged_REV10_4.apk Atualizar_REFORGED_REV10_4.py validar_REV10_4.py \
  REV10_4_NOVIDADES.md REV10_4_GUIA_COMERCIANTES.md REV10_4_INVENTARIO_COMERCIAL.md \
  REV10_4_RELATORIO_TECNICO.md REV10_4_DOCUMENTACAO.zip > SHA256SUMS.txt
sha256sum -c SHA256SUMS.txt
```

Conferências antes de subir:

- [ ] O hash de `Reforged_REV10_4.apk` é o mesmo do APK testado na homologação.
- [ ] `apksigner verify --print-certs --min-sdk-version 24 Reforged_REV10_4.apk` mostra `ecf8e2d03d6021d43360e782a6e293791d2778b299cdfbcb43a30228ba99c6b5`.
- [ ] `python validar_REV10_4.py Reforged_REV10E2_TESTE.apk Reforged_REV10_4.apk` sem nenhuma FALHA.
- [ ] Arquivos de documentação iguais aos da branch homologada.

## Texto da Release

Usar o resumo de `REV10_4_NOVIDADES.md` (seção “Resumo rápido” e “Instalação”), mais:

- link para os quatro documentos;
- o SHA-256 do APK e do certificado;
- o aviso de backup do save.

## Decisão pendente do mantenedor

Duas opções para a Release:

- **criar uma Release nova da REV10.4**, com tag sem `|` (sugestão: `v1.5.5-PTBR-REV10.4`);
- **atualizar a Release atual**, onde hoje está a REV10E2.

Em qualquer caso, a integração da branch na `main` e a atualização do README ficam para depois da homologação.
