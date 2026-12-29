# iOS 18.7.12 on iPhone 7 / 7 Plus

A port of iOS 18 to the iPhone 7 and iPhone 7 Plus (A10, T8010). Apple stopped updating these phones at iOS 15. This repo runs the iPad 7's iPadOS 18.7.12 userland and kernel on them. It adds the iPhone 7's own kernel drivers and device tree, iPhone apps and files from the iPhone SE 2, and a set of small patches so the iPhone hardware works.

Tethered, needs the Mac and saved copy of this repo to boot every time.

![iPhone 7 and 7 Plus with iOS 18 home screen](.photos/IMG_5138.jpg) ![iPhone 7 and 7 Plus with iOS 18 "about" page](.photos/IMG_5137.jpg)

## Supported devices

| Model     | Board | Name                         | Tested                     |
|-----------|-------|------------------------------|----------------------------|
| iPhone9,3 | D101  | iPhone 7 (Intel modem)       | yes: main test device      |
| iPhone9,2 | D11   | iPhone 7 Plus (Qualcomm)     | yes                        |
| iPhone9,1 | D10   | iPhone 7 (Qualcomm)          | not yet                    |
| iPhone9,4 | D111  | iPhone 7 Plus (Intel modem)  | yes                        |

The script picks the right kernel, device tree and modem setup for each board.

## What you need

- An iPhone 7 / 7 Plus on **iOS 15.8.8** (build `19H422`), set up and activated, with **no passcode and no Touch ID**. Your data on 15 is kept: 18 goes on a new system volume next to it.
- A Mac with the Xcode Command Line Tools (clang, python3). Apple silicon Macs also need Rosetta.
- **Or Linux (x86_64)** — see [Linux support](#linux-support) below.
- A Lightning cable.
- About 20 GB of free disk space for the first run's downloads.

On the first run the script downloads what it needs into `deps/`, where it stays cached between runs:
- iOS 15.8.8, iPadOS 17.7 and 18.7.12 firmware;
- iPhone SE 2 18.7.8 / 18.6.2 files;
- the SSH ramdisk tools and palera1n.

## Usage

```bash
git clone https://github.com/amy-and-nicole/iphone-7-7p-ios-18
cd iphone-7-7p-ios-18
./run.tool
```

The first run:
1. walks you through DFU mode;
2. boots an SSH ramdisk;
3. installs iOS 18;
4. offers the one-time Data volume split, if the phone needs it (`RD17=1 ./run.tool`);
5. boots iOS 18.

Later runs reuse the per-phone boot files in `boot_<ECID>/` and just boot it.

Useful options (all listed in the header of `run.tool`):

| Option          | What it does                                               |
|-----------------|------------------------------------------------------------|
| `NO_WATCH=1`    | leave out the Watch app                                    |
| `NO_JOURNAL=1`  | leave out Journal                                          |
| `CELL_ONLY=1`   | reinstall just the cellular setup on an installed system   |
| `KC_ONLY=1`     | replace just the kernelcache                               |
| `SSH_INSTALL=1` | (re)install Wi-Fi SSH (port 2222)                          |
| `IPSW_CACHE=<dir>` | local IPSW / extracted-member cache directory (default: `deps/ipsw_cache`) |
| `CACHE_IPSW=1`  | also cache large downloaded `.dmg` / `.aea` files in `IPSW_CACHE` |
| `PONGO_FILE=<path>` | boot a custom PongoOS image (e.g. `artifacts/Pongo_512m.bin`) |

## Linux support

Linux x86_64 is supported via:
- Prebuilt Linux x86_64 binaries in `artifacts/tools/linux/` (`apfs-fuse`, `apfsutil`, `iBootpatch2` from `crystall1nedev/ipad6-ipados18` `ssv-patch`, static `ldid` v2.1.5-procursus8, `lzvn`, `openra1n` from `asdfugil/openra1n` `ipad6`, and chunked `pongoterm`).
- Original macOS universal binaries are preserved intact in `artifacts/tools/mac/` so macOS stays 100% compatible.
- Pure-Python compatibility shims in `tools/linux/` (`PlistBuddy`, `codesign`, `plutil`, `lsbom`, `devicetree-parse`, `devicetree-repack`, low-RAM streaming IPSW member fetcher `pzb_stream.py`, and streaming `pbzx`+`YAA1`+`links.txt` extractor `ota_extract.py`).
- `artifacts/Pongo_512m.bin`: PongoOS with `UPLOADSZ_MAX` raised from 128 MB to 512 MB so the uncompressed Linux-built `rd17.dmg` (~253 MB) uploads without macOS `ditto --hfsCompression`.
- `artifacts/haptics.sh`: installed as `/private/etc/rc.d/zz_haptics.sh` to restart `audiomxd` once after `backboardd` initializes `AppleMaggie`, so Taptic Engine / Home Button haptics work automatically on boot.

### Requirements on Linux

- **Free disk space:** plan for **~30–35 GB free** on the first run (or **~45–50 GB** if using `CACHE_IPSW=1`).
- **Cable:** use a **USB-A to Lightning** cable plugged into a rear motherboard port if possible (USB-C-to-Lightning cables are often flaky with checkm8/DFU on Linux).
- **Host CLI tools:** `zsh`, `python3`, `curl`, `unzip`, `tar`, `ssh`, `scp`, `sshpass`, `irecovery`, `iproxy`, `dmg2img`, `mkfs.hfsplus`, `fusermount3`, `xxd`, `sha256sum`, `openssl`, `df`, `usbmuxd`, plus `gcc`/`clang` and `libusb`/`openssl` headers (for building `gaster`).
  - `PlistBuddy` and `ldid` are bundled in `tools/linux/PlistBuddy` and `artifacts/tools/linux/ldid`.
  - `gaster`, `img4`, `pzb`, and `hfsplus` are fetched/built into `deps/` automatically on the first run.

On **Arch Linux**:
```bash
sudo pacman -S zsh sshpass usbmuxd libusbmuxd hfsprogs fuse3
yay -S libirecovery dmg2img
```

Run the non-destructive smoke tests to verify your setup:
```bash
./tools/linux/smoke_test.sh
```
*(It is normal for `smoke_test.sh` to report `gaster`, `img4`, `pzb`, and `hfsplus` as missing before the first `run.tool` run.)*

### Preparing the iPhone on Linux (flashing iOS 15.8.8)

If your iPhone 7 / 7 Plus is not already on **iOS 15.8.8 (build `19H422`)**, you can restore it from Linux with `idevicerestore`:

1. Build `idevicerestore` from source against your distro's official `libplist` / `libimobiledevice` packages (avoid AUR `idevicerestore-git` on Arch, as `libplist-git` breaks official `usbmuxd`):
   ```bash
   git clone --depth 1 https://github.com/libimobiledevice/idevicerestore /tmp/idevicerestore \
     && cd /tmp/idevicerestore && ./autogen.sh && make -j$(nproc) && sudo make install
   ```
2. Make sure normal `usbmuxd` is running, put the phone into **Recovery mode**, and flash the iOS 15.8.8 IPSW (`-e` does a clean wipe):
   ```bash
   sudo systemctl start usbmuxd
   sudo idevicerestore -e /path/to/iPhone_4.7_P3_15.8.8_19H422_Restore.ipsw
   ```
3. Boot iOS 15.8.8, complete the setup screen so the phone is **activated** at the Home Screen, and **do not set a passcode or Touch ID**.
4. *(Optional)* Move your downloaded iOS 15.8.8 IPSW into `deps/ipsw_cache/` so `run.tool` extracts it locally instead of re-downloading ~5 GB:
   ```bash
   mkdir -p deps/ipsw_cache
   mv /path/to/iPhone_4.7_P3_15.8.8_19H422_Restore.ipsw deps/ipsw_cache/
   ```

### Installing and booting on Linux

1. **Terminal 1** — stop system `usbmuxd` and run it with `-p` (`--no-preflight`) so `iproxy` can connect to the SSH ramdisk (keep this terminal open):
   ```bash
   sudo systemctl stop usbmuxd
   sudo usbmuxd -f -v -p
   ```
2. **Terminal 2** — run the first-time install (put env vars *after* `sudo` so `sudo` doesn't strip them; add `CACHE_IPSW=1` if you want to cache large `.dmg`/`.aea` downloads):
   ```bash
   sudo ./run.tool
   ```
   - Follow the prompts to enter **DFU mode**.
   - Transferring `root.dmg` (6.4 GB) and `os.dmg` (3.7 GB) over USB 2.0 SSH takes ~20–35 minutes total with no progress bar; let it run undisturbed.
   - On 32 GB devices, answering `y` to removing iOS 15 reclaims ~7 GB (DFU mode is in hardware, so you can always restore stock iOS 15.8.8 later).
   - When the install finishes and prompts to boot the Data split ramdisk (`iOS 18 expects data + user volumes to be split`), **press `Ctrl+C`** so you can launch `RD17` with the 512 MB PongoOS image in the next step.
3. **One-time Data+User split (`RD17`)** — pass `artifacts/Pongo_512m.bin`:
   ```bash
   sudo RD17=1 PONGO_FILE=artifacts/Pongo_512m.bin ./run.tool
   ```
   *(Seeing `xnu now owns the framebuffer` followed by `USB error: LIBUSB_ERROR_IO` is normal — wait a few minutes for the phone to finish splitting and reboot to Recovery.)*
4. **Boot iOS 18** (first boot after `RD17`, and every subsequent reboot):
   ```bash
   sudo ./run.tool
   ```
   *(Answer `y` when asked to boot the installed system. When done, press `Ctrl+C` in Terminal 1 and restore normal `usbmuxd` with `sudo systemctl start usbmuxd`.)*

### Linux troubleshooting

- **`gaster decrypt` fails in `SSHRD_Script`:** Force-reboot the iPhone completely out of DFU (hold **Volume Down + Power** until the Apple logo appears) to clear any stale pwnDFU USB state, then re-enter a fresh DFU mode.
- **Damaged touchscreen during Setup Assistant:** Once booted into iOS 18, run `sudo ./tools/linux/skip_setup.sh` to mark Setup Assistant complete over USB SSH (`port 2222`) and respring straight to the Home Screen.

## What works / what doesn't

Works:

- Boot to the home screen; display, touch, home button, haptics, Touch ID.
- Bluetooth.
- Audio: speaker, microphones, EarPods.
- Proximity sensor (screen turns off in calls), charging, Battery Health.
- Camera (Portrait, 4K60 and 240 fps slo-mo are hidden).
- Cellular: calls, SMS, mobile data, 4G/LTE on both the Intel and the Qualcomm modem.
- App Store apps.
- Phone and Wallet (from the iPhone SE 2), Journal, the Watch app (watch faces work).
- 7 Plus: Control Center layout.

Doesn't work / not tested:

- VoLTE on the Intel modem (calls fall back to 3G).
- Pairing an Apple Watch has not been tried.
- GPS has not been tested.
- Activation has to be done on iOS 15 before the install.

## How it works

`run.tool` is one zsh script. Its main stages:

1. **Dependencies**: fetches only the firmware parts it needs from Apple's servers and decrypts the 18 images.
2. **Boot files**: builds them for your phone and signs them with its own ticket:
   - a patched LLB;
   - the iPhone's own 15.8.8 device tree, plus the properties that 17 and 18 added;
   - a custom sepOS (the iPad Pro 2's, patched for T8010) for the home button and Touch ID.
3. **Install** (from the SSH ramdisk):
   - puts the 18 system on a new APFS volume and the cryptexes in Preboot;
   - lays the iPhone files over it:
     - the SE 2 apps and resources;
     - the iPhone 7 camera, audio, thermal and Wi-Fi files from 15.8.8;
     - the carrier bundles;
   - installs the userland fixes, each a small dylib or binary patch in `tools/`:
     - `bbspoof`: cellular, including the Intel 4G fix;
     - `camfix`: camera;
     - `ccfix`: 7 Plus Control Center;
     - `dmfix` and `locspoof`: motion and compass;
     - the powerd and Battery UI patches: Battery Health;
     - the thermalmonitord patch: thermal.
4. **Boot**: checkm8 and pongoOS, the sepOS sent with sep_racer, then the patched 18 kernelcache. That kernelcache is the iPad 7's, with the iPhone 7 drivers moved in by `kc_tool`.

## Repo layout

```
run.tool               # the whole install/boot script
artifacts/             # kernelcaches (Intel, Qualcomm), prebuilt dylibs, archives, host tools
  tools/                 # precompiled host tools (device tree, openra1n, pongoterm, ...)
tools/                 # sources and build scripts for every artifact, and the install helpers
deps/                  # downloads (created at runtime)
boot_<ECID>/           # per-phone boot files (created on first install)
```

## Credits

- [asdfugil (Nick Chan)](https://github.com/asdfugil): original iPad 6 iPadOS 18 install guide and tooling (`openra1n`, `iBootpatch2`, etc.)
- [verygenericname (Nathan)](https://github.com/verygenericname): [`SSHRD_Script`](https://github.com/verygenericname/SSHRD_Script)
- [khanhduytran0 (Duy Tran)](https://github.com/khanhduytran0): [devicetree_parse](https://github.com/khanhduytran0/devicetree-parse)
- [palera1n Team](https://palera.in), [checkra1n Team](https://checkra.in): palera1n, pongoOS, pongoterm, KPF, etc.
- [turdus merula Team](https://sep.lol): `sep_racer`
- [crystall1nedev (Aeva Isabella Luna)](https://github.com/crystall1nedev): [SSV fork of iBootpatch2](https://github.com/crystall1nedev/ipad6-ipados18/tree/ssv-patch), SEP tips
- [xerub](https://github.com/xerub): [LZVN](https://github.com/xerub/LZVN)
- [0x7ff](https://github.com/0x7ff): [gaster](https://github.com/0x7ff/gaster), built from verygenericname's fork.
- [LukeZGD (LukeeGD)](https://github.com/LukeZGD): [Legacy-iOS-Kit](https://github.com/LukeZGD/Legacy-iOS-Kit), for `hfsplus`.
- [blacktop](https://github.com/blacktop): [ipsw](https://github.com/blacktop/ipsw), for decrypting the 18 images.
