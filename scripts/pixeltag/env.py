"""Make sure everything the engine needs is present, installing it if it is not."""
import importlib.util
import shutil
import subprocess
import sys


def need(module, package):
    if importlib.util.find_spec(module) is None:
        print(f"pixel-tag: installing {package} ...", file=sys.stderr)
        base = [sys.executable, "-m", "pip", "install", "-q", package]
        if subprocess.run(base).returncode and subprocess.run(base + ["--break-system-packages"]).returncode:
            sys.exit(f"pixel-tag: could not install {package}. Try: {' '.join(base)}")
        importlib.invalidate_caches()


def ensure(image_tracing=False):
    need("numpy", "numpy")
    need("cv2", "opencv-python-headless")
    if image_tracing:
        need("skimage", "scikit-image")


def ffmpeg():
    """Path to an ffmpeg binary. Falls back to the static one shipped by imageio-ffmpeg."""
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    need("imageio_ffmpeg", "imageio-ffmpeg")
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()
