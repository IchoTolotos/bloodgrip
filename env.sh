# Source this in bash or zsh to find the Blood toolchain. Set BLOODSHOT to a Bloodshot checkout, or BLOOD_BIN
# to the compiler, or have `blood` on PATH.
if [ -z "${BLOOD_BIN:-}" ] && [ -n "${BLOODSHOT:-}" ]; then
    # The version this checkout is pinned to, or else any it has.
    _bloodgrip_pin="$(cut -c1-9 "$BLOODSHOT/scripts/BLOOD_SHA" 2>/dev/null | head -n 1)"
    _bloodgrip_bin="$(find "$BLOODSHOT/.toolchain" -mindepth 3 -maxdepth 3 -path "*${_bloodgrip_pin}/bin/blood" 2>/dev/null | head -n 1)"
    [ -n "$_bloodgrip_bin" ] || _bloodgrip_bin="$(find "$BLOODSHOT/.toolchain" -mindepth 3 -maxdepth 3 -path '*/bin/blood' 2>/dev/null | head -n 1)"
    if [ -n "$_bloodgrip_bin" ]; then export BLOOD_BIN="$_bloodgrip_bin" BLOOD_STD_STORE="${_bloodgrip_bin%/blood}/std-store"; fi
    unset _bloodgrip_bin _bloodgrip_pin
fi
if [ -z "${BLOOD_BIN:-}" ] && command -v blood >/dev/null 2>&1; then export BLOOD_BIN=blood; fi
if [ -z "${BLOOD_BIN:-}" ]; then
    echo "env.sh: no Blood found. Set BLOODSHOT=/path/to/bloodshot, after its ./scripts/bloodshot setup." >&2
    return 1 2>/dev/null || exit 1
fi
