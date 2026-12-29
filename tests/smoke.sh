#!/bin/sh
# Spustí APK na virtuálnom telefóne a overí, že bot aj panel naozaj bežia.
set -x
mkdir -p smoke
adb install -g Drax.apk || exit 1
adb logcat -c
adb shell dumpsys deviceidle whitelist +sk.merko.solanabot    # bez okna o batérii
adb shell am start -W -n sk.merko.solanabot/.MainActivity || exit 1
adb forward tcp:8766 tcp:8767
ok=0
for i in $(seq 1 45); do
  curl -fs http://127.0.0.1:8766/ -o smoke/panel.html && ok=1 && break
  sleep 2
done
curl -fs http://127.0.0.1:8766/pravne -o smoke/pravne.html
sleep 8
adb exec-out screencap -p > smoke/prihlasenie.png
sleep 5
curl -s http://127.0.0.1:8766/stav > smoke/stav.json
adb exec-out screencap -p > smoke/obrazovka.png
adb shell dumpsys activity activities | grep -E "ResumedActivity" > smoke/vpredu.txt
adb logcat -b crash -d > smoke/pady.txt
POOL=$(curl -s "https://api.dexscreener.com/latest/dex/search?q=BONK%20SOL" | python3 -c 'import sys,json;print(next(p["pairAddress"] for p in json.load(sys.stdin)["pairs"] if p["chainId"]=="solana"))')
adb shell am force-stop sk.merko.solanabot
adb shell am start -W -n sk.merko.solanabot/.MainActivity --es chart "$POOL"
sleep 45
adb exec-out screencap -p > smoke/graf.png
adb shell input keyevent KEYCODE_HOME
sleep 20
curl -fs http://127.0.0.1:8766/stav > /dev/null && echo BEZI_NA_POZADI > smoke/pozadie.txt
adb shell dumpsys activity services sk.merko.solanabot > smoke/sluzba.txt
adb logcat -d > smoke/logcat.txt
grep -E "python\.|SolanaBot|FATAL|AndroidRuntime" smoke/logcat.txt | tail -60
set +x
echo "VPREDU $(cat smoke/vpredu.txt)"
echo "PADY:"; head -60 smoke/pady.txt
echo "STAV $(head -c 1500 smoke/stav.json)"
echo "PRIHLASENIE $(base64 -w0 smoke/prihlasenie.png)"
echo "GRAF $(base64 -w0 smoke/graf.png)"
echo "OBRAZOK $(base64 -w0 smoke/obrazovka.png)"
grep -q "Zabudnuté heslo" smoke/panel.html && grep -q draxteam.helper smoke/pravne.html && grep -q sk.merko.solanabot smoke/vpredu.txt && ! grep -q sk.merko smoke/pady.txt && test $ok = 1 && test -f smoke/pozadie.txt
