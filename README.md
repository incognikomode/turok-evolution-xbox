# Turok: Evolution on the Xbox One (Dev Mode)

The original Xbox version of *Turok: Evolution* (2002), converted to a native program and running on an Xbox One or Series console in Dev Mode: widescreen, sharper than the original, 30 frames per second on an Xbox One S.

This is an Xbox One port of [danfreitas97/turok-evolution-recomp](https://github.com/danfreitas97/turok-evolution-recomp), which made the game run on Windows. If you want to play on a PC, go there.

**You bring your own copy of the game** (the USA disc of the original Xbox version). Nothing from the game is in here, and there is no ready-made package, because a finished package contains the converted game.

![Jungle](screenshots/jungle.jpg)
![Plants](screenshots/plants.jpg)
![Bridge](screenshots/bridge.jpg)

## What is new compared with the Windows version

- an app for the Xbox in Dev Mode, with the game's files on a USB drive
- drawing on a thread of its own, and vertices read straight from the game's memory
- a step that turns the converted code into quicker code (`tools/fastgen.py`)

## Build it

You need Windows 10 or 11, [Git for Windows](https://git-scm.com), Visual Studio with the C++ tools and a Windows 11 SDK, PowerShell 7, Python 3.12 or newer, about 12 GB of space, and an `.iso` of your own USA disc. In Git Bash:

```
bash setup.sh "C:/path/to/Turok Evolution.iso"
bash build.sh 1.0.0.0
```

Any other version of the game is refused. **Never share** the folders `disc`, `base/src/recomp/gen` and `fast`, or the finished package: they hold the game.

## Put it on the Xbox

1. On a USB drive (NTFS), make a folder `TurokEvolution`, copy everything from `disc` into it, and plug it into the console.
2. Install `xbox/out/turok.msix` with the Xbox Device Portal, or with `python xbox/deploy.py <address of your Xbox> install xbox/out/turok.msix 1.0.0.0`.
3. Start it from Dev Home. Use a higher version number for each new install.

The first run stutters, because the console prepares each shader when it is first needed. To avoid that, play the Windows version for a while first, in Git Bash:

```
RECOMP_GAME_DIR="$PWD/disc" RECOMP_USER_DIR="$PWD/user" RECOMP_D3D_LEVEL10=1 RECOMP_WIDESCREEN=1 build/turok_fast.exe
mkdir -p xbox/shaders; cp user/cache/shadercache/*/d3d11-l10-1/*.bin xbox/shaders/
```

Then build again.

Saves stay on the console, in the app's own folder. Leave some space free there, or saving fails.

## Known limits

- Tested on an Xbox One S: films, menu, saving, the first level, and a short play with a real controller. Later levels are not tested.
- 17 to 24 frames per second while loading, in the menu and in the bridge scene.

## Licence

[GNU GPL version 3](LICENSE), the same as the project it is based on; that project and the toolkit inside it carry their own credits. This is an unofficial project, not connected to Acclaim, the owners of Turok, or Microsoft. The Xbox One part was made with a lot of help from Claude, an AI by Anthropic.
