#!/usr/bin/env bash
# Reflash motorxplorer.bin onto the NUCLEO-G474RE that is plugged into the Raspberry Pi.
#
#   Scripts/remote/reflash_nucleo_on_pi.sh <pi-login>        e.g.  ... matthewrpi
#
# Needs SSH to the Pi and sudo there (you are asked for the Pi password once).
# Steps: check the .bin checksum -> refuse if the board is in use (bridge or dashboard) ->
# copy the .bin to the Pi -> take the board out of USB/IP sharing -> st-info probe (stops here if
# no STM32G4 answers: that is a power problem, flashing cannot fix it) ->
# st-flash --connect-under-reset write -> read the flash back and compare its sha256 ->
# probe again -> always share the board again (stlink-bind), even after an error.
#
# --connect-under-reset is required on this board: a plain `st-flash write` fails with
# "Can not connect to target. Please use 'connect under reset'" (seen 2026-11-27), because the
# core is not running normally and SWD only attaches while NRST is held low.
set -euo pipefail

LOGIN="${1:?usage: $0 <pi-login>}"
PI="${NUCLEO_PI:-100.92.58.42}"
HERE="$(cd "$(dirname "$0")/.." && pwd)"
BIN="$HERE/motorxplorer.bin"
WANT="e0d195d8c787f2307599b45c333edee39cdd90d99366e884a5019c42cd804157"   # = TA repo copy
SIZE="$(wc -c < "$BIN" | tr -d ' ')"

GOT="$(shasum -a 256 "$BIN" | cut -d' ' -f1)"
[ "$GOT" = "$WANT" ] || { echo "motorxplorer.bin checksum mismatch ($GOT); not flashing."; exit 1; }

STATUS="$(curl -s --max-time 6 "http://$PI:8080/api/status")" || { echo "Pi status page not reachable at $PI:8080"; exit 1; }
read -r BUS CLIENTS < <(python3 -c 'import json,sys; d=json.loads(sys.argv[1]); b=d["boards"]; print((b[0]["busid"] if b else "-"), len(d["clients"]))' "$STATUS")
[ "$BUS" != "-" ] || { echo "The Pi sees no NUCLEO / ST-Link plugged in."; exit 1; }
[ "$CLIENTS" = "0" ] || { echo "A PC is attached to the board over USB/IP; disconnect it first."; exit 1; }
HOLDER="$(curl -s -N --max-time 3 "http://$PI:8081/api/stream" | head -c 4000 | python3 -c '
import json, sys
for line in sys.stdin.read().split("\n"):
    if line.startswith("data: "):
        try:
            d = json.loads(line[6:])
        except ValueError:
            continue
        print(d.get("bridge_client") or d.get("ctl", {}).get("phase", "idle")); break' || true)"
case "$HOLDER" in
  idle|"") ;;
  *) echo "The board is in use on the Pi ($HOLDER). Stop the bridge / dashboard first."; exit 1 ;;
esac

REMOTE_SH="$(mktemp -t reflash_remote)"
cat > "$REMOTE_SH" <<'EOS'
#!/usr/bin/env bash
set -u
BUS="$1"
WANT="$2"
SIZE="$3"
rebind() {
  # stlink-bind can lose the race with the USB core releasing the device for several seconds
  # after st-flash exits ("error unbinding device … from driver"); loop until it takes.
  for i in 1 2 3 4 5; do
    /usr/local/sbin/stlink-bind && { echo "== shared again (attempt $i)"; return 0; }
    sleep 3
  done
  echo "!! could not re-share the board; run: sudo stlink-bind"
  return 1
}
trap rebind EXIT
echo "== taking $BUS out of USB/IP sharing"
/usr/local/sbin/usbip unbind -b "$BUS" 2>/dev/null || true
sleep 2
echo "== probe before flashing"
P="$(st-info --probe 2>&1)"; echo "$P"
if ! echo "$P" | grep -qi "STM32G4"; then
  echo "!! No STM32G4 answered. The MCU is probably unpowered (5V_SEL = E5V takes 5 V from the rig's"
  echo "!! 12 V supply via the step-down) or held in reset. Not flashing."
  exit 2
fi
echo "== flashing motorxplorer.bin"
st-flash --connect-under-reset --reset write /tmp/motorxplorer.bin 0x08000000 || { echo "!! st-flash failed"; exit 3; }
sleep 2
echo "== verifying the flash contents"
rm -f /tmp/verify.bin
if st-flash --connect-under-reset read /tmp/verify.bin 0x08000000 "$SIZE" >/dev/null 2>&1; then
  GOT="$(sha256sum /tmp/verify.bin | cut -d' ' -f1)"; rm -f /tmp/verify.bin
  if [ "$GOT" = "$WANT" ]; then
    echo "== verify OK ($GOT)"
  else
    echo "!! verify mismatch: flash holds $GOT, wanted $WANT"
    exit 4
  fi
else
  echo "!! could not read the flash back; write reported OK but is unverified"
fi
echo "== probe after flashing"
st-info --probe 2>&1
echo "== done: LD2 should now blink at 1 Hz"
EOS

echo "== copying motorxplorer.bin and the helper to $LOGIN@$PI:/tmp"
scp -q "$BIN" "$LOGIN@$PI:/tmp/motorxplorer.bin"
scp -q "$REMOTE_SH" "$LOGIN@$PI:/tmp/reflash_remote.sh"
rm -f "$REMOTE_SH"
ssh -t "$LOGIN@$PI" "sudo bash /tmp/reflash_remote.sh '$BUS' '$WANT' '$SIZE'; rc=\$?; rm -f /tmp/reflash_remote.sh /tmp/motorxplorer.bin; exit \$rc"
