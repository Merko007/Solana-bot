#!/bin/sh
# Spustí APK na virtuálnom telefóne a overí, že bot aj panel naozaj bežia.
set -x
mkdir -p smoke
adb install -g SolanaBot.apk || exit 1
adb logcat -c
adb shell am start -W -n sk.merko.solanabot/.MainActivity || exit 1
adb forward tcp:8766 tcp:8766
ok=0
for i in $(seq 1 45); do
  curl -fs http://127.0.0.1:8766/ -o smoke/panel.html && ok=1 && break
  sleep 2
done
sleep 60
curl -s http://127.0.0.1:8766/stav > smoke/stav.json
adb exec-out screencap -p > smoke/obrazovka.png
adb shell input keyevent KEYCODE_HOME
sleep 20
curl -fs http://127.0.0.1:8766/stav > /dev/null && echo BEZI_NA_POZADI > smoke/pozadie.txt
adb shell dumpsys activity services sk.merko.solanabot > smoke/sluzba.txt
adb logcat -d > smoke/logcat.txt
grep -E "python\.|SolanaBot|FATAL|AndroidRuntime" smoke/logcat.txt | tail -60
set +x
echo "STAV $(head -c 1500 smoke/stav.json)"
echo "OBRAZOK $(base64 -w0 smoke/obrazovka.png)"
test $ok = 1 && test -f smoke/pozadie.txt
