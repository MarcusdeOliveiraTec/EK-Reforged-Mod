#!/usr/bin/env bash
# Prepare private, pinned DEX-analysis tools. No game file is downloaded or read.
set -euo pipefail

root="${1:-$PWD/.tools/dex}"
mkdir -p "$root/bin" "$root/lib"
command -v java >/dev/null || { echo "Java 17+ is required" >&2; exit 1; }
java_major="$(java -version 2>&1 | sed -n '1{s/.*version "\([0-9]*\).*/\1/p;}')"
[[ "$java_major" =~ ^[0-9]+$ && "$java_major" -ge 17 ]] || { echo "Java 17+ is required" >&2; exit 1; }

# GitHub release metadata exposes an immutable SHA-256 digest for each binary
# asset. The release tags are pinned; the digest is checked before installation.
github_asset() {
  local repo="$1" tag="$2" suffix="$3" destination="$4"
  local metadata url digest actual
  metadata="$(curl --fail --silent --show-error --location "https://api.github.com/repos/${repo}/releases/tags/${tag}")"
  read -r url digest < <(METADATA="$metadata" python3 - "$suffix" <<'PY'
import json, os, sys
suffix = sys.argv[1]
for asset in json.loads(os.environ["METADATA"])["assets"]:
    if asset["name"].endswith(suffix):
        value = asset.get("digest", "")
        if value.startswith("sha256:"):
            print(asset["browser_download_url"], value.split(":", 1)[1])
            break
else:
    raise SystemExit("matching asset/digest not found")
PY
)
  [[ -n "${url:-}" && "$digest" =~ ^[0-9a-f]{64}$ ]] || { echo "no SHA-256 digest for ${repo}@${tag}" >&2; exit 1; }
  curl --fail --silent --show-error --location --proto '=https' --tlsv1.2 "$url" -o "$destination"
  actual="$(sha256sum "$destination" | awk '{print $1}')"
  [[ "$actual" == "$digest" ]] || { rm -f "$destination"; echo "digest mismatch: $destination" >&2; exit 1; }
}

github_asset iBotPeaches/Apktool v3.0.3 .jar "$root/lib/apktool.jar"
github_asset skylot/jadx v1.5.7 .zip "$root/jadx.zip"
unzip -q -o "$root/jadx.zip" -d "$root/jadx"
sha256sum "$root/lib/apktool.jar" "$root/jadx.zip" > "$root/sha256sums.txt"

# smali/baksmali are Maven Central artifacts. Their upstream SHA-1 sidecars are
# checked to detect a corrupted or substituted transfer; SHA-256 is also logged.
maven_jar() {
  local group_path="$1" artifact="$2" version="$3" base jar expected actual
  base="https://repo1.maven.org/maven2/${group_path}/${artifact}/${version}"
  jar="$root/lib/${artifact}-${version}.jar"
  curl --fail --silent --show-error --location --proto '=https' --tlsv1.2 "$base/${artifact}-${version}.jar" -o "$jar"
  expected="$(curl --fail --silent --show-error --location --proto '=https' --tlsv1.2 "$base/${artifact}-${version}.jar.sha1" | tr -d '\r\n')"
  actual="$(sha1sum "$jar" | awk '{print $1}')"
  [[ "$actual" == "$expected" ]] || { rm -f "$jar"; echo "checksum mismatch: $artifact" >&2; exit 1; }
  sha256sum "$jar" >> "$root/sha256sums.txt"
}
# Maven publishes library JARs rather than standalone CLI JARs. Keep the
# complete, pinned runtime classpath rather than assuming `java -jar` works.
maven_jar org/smali dexlib2 2.5.2
maven_jar org/smali util 2.5.2
maven_jar org/smali smali 2.5.2
maven_jar org/smali baksmali 2.5.2
maven_jar org/antlr antlr 3.5.2
maven_jar org/antlr antlr-runtime 3.5.2
maven_jar org/antlr stringtemplate 3.2.1
maven_jar com/beust jcommander 1.64
maven_jar com/google/guava guava 27.1-android

cat > "$root/bin/baksmali" <<EOF
#!/usr/bin/env bash
tool_root="\$(cd "\$(dirname "\$0")/.." && pwd)"
classpath=""
for jar in "\$tool_root"/lib/*.jar; do
  [[ "\$jar" == "\$tool_root/lib/apktool.jar" ]] || classpath+="\$jar:"
done
exec java -cp "\$classpath" org.jf.baksmali.Main "\$@"
EOF
cat > "$root/bin/smali" <<EOF
#!/usr/bin/env bash
tool_root="\$(cd "\$(dirname "\$0")/.." && pwd)"
classpath=""
for jar in "\$tool_root"/lib/*.jar; do
  [[ "\$jar" == "\$tool_root/lib/apktool.jar" ]] || classpath+="\$jar:"
done
exec java -cp "\$classpath" org.jf.smali.Main "\$@"
EOF
cat > "$root/bin/apktool" <<EOF
#!/usr/bin/env bash
exec java -jar "$root/lib/apktool.jar" "\$@"
EOF
cat > "$root/bin/jadx" <<EOF
#!/usr/bin/env bash
exec "$root/jadx/bin/jadx" "\$@"
EOF
chmod +x "$root/bin/apktool" "$root/bin/baksmali" "$root/bin/jadx" "$root/bin/smali"
printf 'apktool=3.0.3\njadx=1.5.7\nsmali=2.5.2\njava=%s\n' "$java_major" > "$root/versions.txt"
echo "Prepared tools in $root"
