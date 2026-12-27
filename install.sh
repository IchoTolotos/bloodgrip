#!/usr/bin/env bash
# install.sh BLOODSHOT_CHECKOUT: puts Grip and its rehearsal film in src/examples/studies/grip.
# Run it again to update. It replaces only files it wrote itself, and stops before touching anything if you
# have edited one of them.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
to="${1:?usage: ./install.sh /path/to/bloodshot}"
[ -f "$to/scripts/bloodshot" ] || { echo "install.sh: $to is not a Bloodshot checkout" >&2; exit 1; }
to="$(cd "$to" && pwd)"
dir="$to/src/examples/studies/grip"
list="$dir/.installed"
sum() { if command -v shasum >/dev/null 2>&1; then shasum -a 256 "$1"; else sha256sum "$1"; fi | cut -d' ' -f1; }

updating=0
if [ -f "$list" ]; then
    updating=1
    changed=""
    while read -r was name; do
        if [ -f "$dir/$name" ] && [ "$(sum "$dir/$name")" != "$was" ]; then changed="$changed  $name"$'\n'; fi
    done < "$list"
    if [ -n "$changed" ]; then
        printf 'install.sh: you have changed these files, so nothing was replaced:\n%sMove them out of %s and run this again.\n' "$changed" "$dir" >&2
        exit 1
    fi
elif [ -d "$dir" ] && [ -n "$(ls -A "$dir")" ]; then
    echo "install.sh: $dir exists and was not put there by this script. Move it first." >&2
    exit 1
fi

names=()
for f in "$here"/src/*.blood "$here"/bloodshot/grip/*.blood; do
    name="$(basename "$f")"
    case "$name" in *_tests.blood|package.blood) continue ;; esac
    if [ -e "$dir/$name" ] && ! { [ -f "$list" ] && grep -q " $name\$" "$list"; }; then
        echo "install.sh: $dir/$name is yours, and Grip has a file of that name. Rename yours. Nothing was replaced." >&2
        exit 1
    fi
    names+=("$f")
done

mkdir -p "$dir"
if [ "$updating" = 1 ]; then while read -r _ name; do rm -f "$dir/$name"; done < "$list"; fi
: > "$list"
for f in "${names[@]}"; do
    cp "$f" "$dir/"
    echo "$(sum "$f") $(basename "$f")" >> "$list"
done
printf 'Grip is in %s\nTry: cd %q && ./scripts/bloodshot build grip && ./target/grip --set take=shoulder --stills target/grip-look --at f0,f120,f240\n' "$dir" "$to"
if [ "$updating" = 1 ]; then echo "Bloodshot does not notice the update. Rebuild every film that uses Grip: ./scripts/bloodshot build <film>"; fi
