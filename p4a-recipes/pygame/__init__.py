"""CELUR's pygame recipe override for current CPython on Android."""
from pathlib import Path

from pythonforandroid.recipes.pygame import Pygame2Recipe


class CelurPygameRecipe(Pygame2Recipe):
    version = "2.6.1"
    url = "https://github.com/pygame/pygame/archive/refs/tags/{version}.tar.gz"
    hostpython_prerequisites = ["setuptools", "cython>=3.1"]

    def prebuild_arch(self, arch):
        source_dir = Path(self.get_build_dir(arch.arch))
        template = source_dir / "buildconfig" / "Setup.Android.SDL2.in"
        sprite_cython = source_dir / "src_c" / "cython" / "pygame" / "_sprite.pyx"
        sprite_cython.unlink(missing_ok=True)
        if template.exists():
            data = template.read_text()
            data = data.replace(
                "_sprite src_c/_sprite.c $(SDL) $(DEBUG)",
                "# _sprite disabled for Android build",
            )
            data = data.replace(
                "surface src_c/surface.c src_c/alphablit.c src_c/surface_fill.c $(SDL) $(DEBUG)",
                "surface src_c/surface.c src_c/alphablit.c src_c/surface_fill.c "
                "src_c/simd_blitters_sse2.c src_c/simd_blitters_avx2.c $(SDL) $(DEBUG)",
            )
            template.write_text(data)
        super().prebuild_arch(arch)


recipe = CelurPygameRecipe()
