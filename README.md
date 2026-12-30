# Nightride for Android Auto

A small Android app for listening to [nightride.fm](https://nightride.fm) radio in the car through Android Auto, with a simple phone UI.

![Android Auto showing the station grid and the now-playing screen](docs/android-auto.webp)

![Android Auto split screen: navigation (blurred) next to the Nightride player card](docs/split-screen.webp)

![Phone app showing Nightride FM, Horrorsynth and EBSM](docs/screenshots.webp)

> **Unofficial fan project.** Not affiliated with or endorsed by Nightride FM. The name, logo and streams belong to them. They have their own Android app, and you can support them on [Patreon](https://www.patreon.com/nightridefm).

## Features

- All 7 stations: Nightride FM, Chillsynth FM, Datawave FM, Spacesynth FM, Darksynth, Horrorsynth, EBSM
- Next/previous switches station
- Title, artist and album of the current track
- Adaptive streaming, with a quality limit of 320, 192 or 96 kbps
- Plays about 40 seconds behind live, so short signal gaps don't interrupt the music, and reconnects by itself after longer ones
- Remembers the last station

## Building

Requires JDK 17 or newer and the Android SDK (platform 37). Point `ANDROID_HOME` or `local.properties` at the SDK, then:

```sh
./gradlew assembleDebug
adb install -r app/build/outputs/apk/debug/app-debug.apk
```

Runs on Android 9 and newer.

## Showing it in Android Auto

Android Auto hides apps that weren't installed from the Play Store until you allow them:

1. Open Android Auto's settings on the phone and tap **Version** repeatedly to unlock developer mode.
2. In the ⋮ menu, open **Developer settings** and turn on **Unknown sources**.
3. If Nightride still isn't listed in the car, check **Customize launcher** in Android Auto's settings.

### Previewing without a car

Install the Desktop Head Unit (`sdkmanager "extras;google;auto"`), choose **Start head unit server** in the same ⋮ menu, connect the phone with `adb`, and run:

```sh
scripts/car-view.sh
```

The Linux version of the Desktop Head Unit needs `libc++1` and `libc++abi1`.

## Cover art

The covers are drawn by a script. Edit `art/covers.py` and run it to export them into the app (needs Google Chrome and Pillow):

```sh
python3 art/covers.py              # all of them
python3 art/covers.py darksynth    # just one
```

`art/variants.py` generates a page of alternative designs.

## Related

[nightride-gnome](https://github.com/Pukkah/nightride-gnome) puts the same stations in the GNOME Shell panel.

## License

[MIT](LICENSE) for the code and cover art. This does not cover the Nightride FM name or logo.
