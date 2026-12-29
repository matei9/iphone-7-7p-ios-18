#!/cores/binpack/bin/sh
# zz_haptics.sh: installed into /private/etc/rc.d by run.tool.
# On some boots audiomxd initializes before backboardd finishes opening AppleMaggieUserClient,
# leaving the Taptic Engine silent until audiomxd restarts.
( /cores/binpack/bin/sleep 25; /cores/binpack/usr/bin/killall -9 audiomxd 2>/dev/null ) < /dev/null > /dev/null 2>&1 &
exit 0
