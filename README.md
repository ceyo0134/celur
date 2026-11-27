# CELUR

CELUR is a touch-friendly Python/Pygame low-poly 3D arcade combat racer. The track, roadside structures, pickups, and polygonal cars are built from 3D world geometry and rendered with perspective projection; it is not a 2D sprite racer.

## Run on Android (Termux)

```sh
pkg install python
pip install pygame
python main.py
```

Turn the phone sideways. Hold the left and right buttons to steer; tap the lightning button to use the selected power. Pick up glowing items to change the selected power. Keyboard: A/D or arrow keys to steer, Space to use a power, Enter to start/restart, Esc to quit.

## Current prototype

- Low-poly 3D road, curving terrain, roadside structures, and polygonal car meshes
- Opponents, collisions, score, and three-hit damage
- Nitro, shock pulse, and shield pickups
- Touch controls and keyboard support

CELUR is a work in progress. The project is written from scratch and uses original procedural geometry and placeholder race content.

## Build APK from GitHub

Pushing to `main` starts the **Build Android APK** GitHub Actions workflow. When it finishes, open the workflow run and download the `celur-android-apk` artifact. You can also start a build from the Actions tab with **Run workflow**.

The Android package uses the Pygame 2.6.1 local python-for-android recipe in `p4a-recipes/pygame`.
