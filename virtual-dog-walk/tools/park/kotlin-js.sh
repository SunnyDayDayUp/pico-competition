#!/bin/bash
# Reuse the Kotlin compiler downloaded by the Android build.
set -eu
cd "$(dirname "$0")/../.."
out="$PWD/build/park"
mkdir -p "$out/klib" "$out/js"
: "${JAVA_HOME:=$HOME/.pico/primer-cli/jdk/jdk-21.0.13.1+2/Contents/Home}"
m="${GRADLE_USER_HOME:-$HOME/.gradle}/caches/modules-2/files-2.1"
version=2.1.20
stdlib="$out/kotlin-stdlib-js.klib"
if [ ! -f "$stdlib" ]; then
  curl -fsSL "https://repo.maven.apache.org/maven2/org/jetbrains/kotlin/kotlin-stdlib-js/$version/kotlin-stdlib-js-$version.klib" -o "$stdlib"
fi
echo "65a9831cceb606642693f9f3d798de86bbacf09b9588186e763e9e9f3c24d1a3  $stdlib" | shasum -a 256 -c -
cp=""
for jar in "$m"/org.jetbrains.kotlin/{kotlin-compiler-embeddable,kotlin-stdlib,kotlin-script-runtime}/$version/*/*.jar "$m"/org.jetbrains.kotlin/kotlin-reflect/1.6.10/*/*.jar "$m"/org.jetbrains.intellij.deps/trove4j/*/*/*.jar "$m"/org.jetbrains.kotlinx/kotlinx-coroutines-core-jvm/1.9.0/*/*.jar; do
  cp="$cp:$jar"
done
compiler=("$JAVA_HOME/bin/java" -Xmx2G -cp "$cp" org.jetbrains.kotlin.cli.js.K2JSCompiler -libraries "$stdlib" -ir-output-name park)
if [ "$#" -eq 0 ];then set -- app/src/main/java/com/example/virtualdogwalk/p4e7a91c2/park/*.kt app/src/main/java/com/example/virtualdogwalk/p4e7a91c2/park/autonomy/*.kt tools/park/web/Bridge.kt;fi
"${compiler[@]}" -Xir-produce-klib-file -ir-output-dir "$out/klib" "$@"
"${compiler[@]}" -Xir-produce-js -Xinclude="$out/klib/park.klib" -Xir-dce -module-kind es -ir-output-dir "$out/js"
