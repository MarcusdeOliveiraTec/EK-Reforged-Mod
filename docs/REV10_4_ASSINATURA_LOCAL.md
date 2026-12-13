# REV10.4 — assinatura com a chave original no seu aparelho

A chave privada nunca sai do aparelho. O atualizador não lê, grava nem registra a senha: quem pede a senha é o `apksigner`, direto no terminal. Nenhum passo abaixo envia arquivo para fora do Termux.

## Certificado que deve ser reproduzido

A REV10E2 instalada foi assinada com este certificado. Só um APK assinado com ele instala por cima e preserva os saves.

| Campo | Valor |
|---|---|
| Titular | `CN=Reforged PT-BR (copia pessoal), OU=Localizacao, O=Personal use, C=BR` |
| Validade | 05/12/2026 a 02/12/2036 |
| Algoritmo | SHA256withRSA |
| SHA-256 | `EC:F8:E2:D0:3D:60:21:D4:33:60:E7:82:A6:E2:93:79:1D:27:78:B2:99:CD:FB:CB:43:A3:02:28:BA:99:C6:B5` |
| Nome da assinatura no APK | `META-INF/REFORGED.RSA` (o alias provavelmente começa por `reforged`) |

## 1. Preparar o Termux (uma vez)

```sh
pkg update
pkg install python openjdk-17 apksigner
termux-setup-storage
```

Se o repositório do Termux não oferecer o pacote `apksigner`, use o `apksigner.jar` das build-tools do Android: `export APKSIGNER_JAR=~/apksigner.jar`. O atualizador detecta essa variável.

## 2. Localizar a chave

A chave está onde você a criou em 05/12/2026. Formatos possíveis: keystore (`.jks`, `.keystore`, `.p12`, `.bks`) ou par `.pk8` + `.x509.pem`.

```sh
find ~ /sdcard -maxdepth 4 \( -iname '*.jks' -o -iname '*.keystore' -o -iname '*.p12' -o -iname '*.pk8' -o -iname '*.x509.pem' \) 2>/dev/null
```

Recomendado: trabalhar com a chave dentro do Termux, longe do armazenamento compartilhado.

```sh
mkdir -p ~/chaves && chmod 700 ~/chaves
cp /sdcard/CAMINHO/SUA_CHAVE.jks ~/chaves/
chmod 600 ~/chaves/SUA_CHAVE.jks
```

## 3. Conferir se é a chave certa (antes de gerar)

Keystore:

```sh
keytool -list -v -keystore ~/chaves/SUA_CHAVE.jks
```

Digite a senha quando pedir. Na saída, anote o `Alias name` e confira se o `SHA256` é exatamente o da tabela acima. Se a keystore for `.p12`, acrescente `-storetype PKCS12`.

Par `.pk8` + certificado:

```sh
keytool -printcert -file ~/chaves/SEU_CERT.x509.pem | grep SHA256
```

Se o SHA-256 não bater, essa não é a chave da REV10E2. Não continue.

## 4. Gerar e assinar

Copie para uma mesma pasta o APK `Reforged_REV10E2_TESTE.apk`, o `Atualizar_REFORGED_REV10_4.py` e o `validar_REV10_4.py`.

```sh
cd /sdcard/Download
python Atualizar_REFORGED_REV10_4.py Reforged_REV10E2_TESTE.apk --verificar
python Atualizar_REFORGED_REV10_4.py Reforged_REV10E2_TESTE.apk --keystore ~/chaves/SUA_CHAVE.jks --alias SEU_ALIAS
```

Com par `.pk8`:

```sh
python Atualizar_REFORGED_REV10_4.py Reforged_REV10E2_TESTE.apk --chave-pk8 ~/chaves/SUA_CHAVE.pk8 --certificado ~/chaves/SEU_CERT.x509.pem
```

O atualizador:

1. confere o hash da REV10E2;
2. lê o certificado da REV10E2 antes de pedir a senha;
3. assina com v1 e v2;
4. verifica o APK assinado;
5. compara o certificado.

Se tudo bater, grava `REFORGED_REV10_4/Reforged_REV10_4_assinado.apk` e mostra “certificado identico ao da REV10E2”.

Se aparecer **ASSINATURA RECUSADA** (código 3), nenhum APK assinado é mantido. Motivos possíveis: chave ou alias errados, senha incorreta, certificado da base ilegível. Corrija e rode de novo. Nunca desinstale a REV10E2 para contornar: isso apaga os saves.

## 5. Validar antes de instalar

```sh
python validar_REV10_4.py Reforged_REV10E2_TESTE.apk REFORGED_REV10_4/Reforged_REV10_4_assinado.apk
apksigner verify --print-certs --min-sdk-version 24 REFORGED_REV10_4/Reforged_REV10_4_assinado.apk | grep SHA-256
```

O primeiro comando deve terminar sem nenhuma linha FALHA. O segundo deve mostrar `ecf8e2d03d6021d43360e782a6e293791d2778b299cdfbcb43a30228ba99c6b5`.

Também confira em `REFORGED_REV10_4/relatorio_REV10_4.json`: `assinatura.status` = `OK` e `mesmo_certificado_da_base` = `true`.

## Se você assina com outro aplicativo

Se a chave está dentro de um app de assinatura e não pode ser exportada:

1. Rode o atualizador sem `--keystore`. Ele gera `Reforged_REV10_4_nao_assinado.apk`, já alinhado.
2. Assine esse arquivo no seu app, com a mesma chave usada na REV10E2.
3. Antes de instalar, rode os dois comandos da etapa 5 sobre o APK assinado pelo app. Se o SHA-256 não for o da tabela, não instale.

## Depois de assinar

- Faça backup do save antes de instalar.
- Instale por cima da REV10E2. Se o Android pedir para desinstalar, cancele: o certificado não é o mesmo.
- Siga `docs/REV10_4_HOMOLOGACAO.md`.
- Se a chave ficou numa cópia temporária, apague com `rm ~/chaves/ARQUIVO` quando terminar, e mantenha seu backup original.
