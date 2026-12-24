#!/usr/bin/env python3
"""One command for everything the Scene Engine needs. Python 3.9+, standard library only. Windows 10/11 (PANDORA).

Run it with the PANDORA Python ("$PANDORA_PYTHON" tools/scene.py ...), from the engine folder.

  scene.py setup               download what's missing: a private Java 25 (into jdk/, only to build the mod), Flashback and
                               Fabric API (into jogo/mods/), the Fabric installer (into ferramentas/), and build the
                               Scene Engine mod jar into jogo/mods/. Everything stays inside the motor folder.
  scene.py doctor              check everything is in place; exit 1 if something required is missing
  scene.py start [--wait MIN]  is the game (opened by the person, through the OFFICIAL Minecraft launcher) running and
                               ready for plans? Exit code 3 = not running: ask the person to open it. --wait waits.
  scene.py run PLAN.json ...   record + export each plan: out/<plan name>/ gets replay.zip, log.json,
                               <camera>.mp4 and frames/
      --record          only record (replay + log), no videos
      --export          only export the cameras again from out/<name>/replay.zip (e.g. after editing cameras.json)
      --preview         framing check before the real export: every camera quarter size, 10 fps,
                        into out/<name>/preview/ with a contact sheet per camera (<camera>_sheet.jpg). Uses the
                        recording if there is one (records first if not). Seconds per camera instead of minutes.
      --retakes N       record again up to N times if the machine was too busy and the timing drifted (default 3)
      --keep-open       leave the game running afterwards (faster next time; stop it with `stop`)
      --wait-lock MIN   if another game holds the lock, wait up to MIN minutes instead of giving up
  scene.py status              is the game running, who holds the lock, what's in the inbox
  scene.py stop                close the game (the QUIT file)

How it works: the person opens Minecraft through the official launcher, with the PANDORA profile (Fabric, game folder =
jogo/). The mod runs in watch-folder mode. This script copies each plan into jogo/scene-engine/inbox/, waits for
jogo/scene-engine/out/<name>/status.json to say "done" or "failed", checks the timing, and copies the results to
out/<name>/. This script never starts the game itself: the game always comes from the official launcher with the
person's own account. If the game is not open when a plan needs it, the script stops with exit code 3.
Never runs two games at once: it holds a lock file while the game is open (jogo/.game-lock, or $GAME_LOCK).
"""
import argparse
import hashlib
import json
import ntpath
import os
import platform
import shutil
import signal
import subprocess
import sys
import tarfile
import tempfile
import time
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUN = ROOT / "jogo"                  # the separate game folder: the launcher profile's "game directory"
ENGINE = RUN / "scene-engine"
INBOX = ENGINE / "inbox"
GAME_OUT = ENGINE / "out"
GAME_LOG = RUN / "logs" / "latest.log"
JDK = ROOT / "jdk"
GRADLE_HOME = ROOT / "gradle_home"   # Gradle's cache stays inside the motor folder (never in the user's home on C:)
TOOLS_DIR = ROOT / "ferramentas"
LOCK = Path(os.environ.get("GAME_LOCK") or RUN / ".game-lock")
FLASHBACK_TESTED = "0.43.6"          # the Flashback version this engine was tested with
UA = {"User-Agent": "scene-engine-setup"}
WIN = os.name == "nt"
EXE = ".exe" if WIN else ""
PYCMD = '"$PANDORA_PYTHON"'          # what to type
NO_GAME = 3                          # exit code: the game is not open, ask the person to open it
OPEN_GAME_MSG = ("GAME_NOT_OPEN: the game is not running. Ask the person (in Portuguese, in the chat) to open Minecraft "
                 "through the OFFICIAL launcher with the PANDORA profile and wait on the title screen, then run this again.")


def say(*a):
    print(*a, flush=True)


def props():
    p = {}
    for line in (ROOT / "gradle.properties").read_text().splitlines():
        if "=" in line and not line.strip().startswith("#"):
            k, v = line.split("=", 1)
            p[k.strip()] = v.strip()
    return p


# ------------------------------------------------------------------ java, flashback, tools
def java_home():
    """The Java 25 to use: the private one in jdk/, else $JAVA_HOME, else (Mac) the system's own java_home -v 25."""
    cands = [JDK / "Contents" / "Home", JDK]
    if os.environ.get("SCENE_PRIVATE_JAVA"):   # testing: ignore any Java installed on the machine
        cands = cands[:2]
    elif os.environ.get("JAVA_HOME"):
        cands.append(Path(os.environ["JAVA_HOME"]))
    if not os.environ.get("SCENE_PRIVATE_JAVA") and platform.system() == "Darwin":
        try:
            cands.append(Path(subprocess.run(["/usr/libexec/java_home", "-v", "25"], capture_output=True, text=True).stdout.strip()))
        except OSError:
            pass
    for c in cands:
        java = c / "bin" / f"java{EXE}"
        if c != Path("") and java.exists() and java_version(java) >= 25:
            return c
    return None


def java_version(java):
    try:
        out = subprocess.run([str(java), "-version"], capture_output=True, text=True).stderr
        v = out.split('"')[1]
        return int(v.split(".")[0])
    except Exception:
        return 0


def flashback_jar():
    jars = sorted((RUN / "mods").glob("Flashback-*.jar")) if (RUN / "mods").is_dir() else []
    return jars[-1] if jars else None


def fetch_json(url):
    """curl on macOS, urllib on Windows (Windows OpenSSL/Python avoids Schannel root issues on custom OS builds)."""
    if WIN or not shutil.which("curl"):
        return json.loads(_urlopen(url).read().decode("utf-8"))
    r = subprocess.run(["curl", "-sfL", "-A", UA["User-Agent"], url], capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        raise SystemExit(f"couldn't reach {url.split('/')[2]} (curl exit {r.returncode}): check the internet connection")
    return json.loads(r.stdout)


def _urlopen(url):
    import urllib.request
    try:
        return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60)
    except Exception as e:
        raise SystemExit(f"couldn't reach {url.split('/')[2]} ({e}): check the internet connection")


def download(url, dest, sha512=None):
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    if not WIN and shutil.which("curl"):
        r = subprocess.run(["curl", "-fL", "--progress-bar", "-A", UA["User-Agent"], "-o", str(tmp), url])
        if r.returncode != 0:
            tmp.unlink(missing_ok=True)
            raise SystemExit(f"download failed: {url} (curl exit {r.returncode})")
    else:
        with _urlopen(url) as resp, open(tmp, "wb") as f:
            shutil.copyfileobj(resp, f, 1 << 20)
    if sha512:
        h = hashlib.sha512()
        with open(tmp, "rb") as f:
            for b in iter(lambda: f.read(1 << 20), b""):
                h.update(b)
        if h.hexdigest() != sha512:
            tmp.unlink()
            raise SystemExit(f"download check failed for {dest.name}: the file doesn't match its published hash")
    os.replace(tmp, dest)
    return dest


def jdk_url():
    """Temurin 25 from Adoptium for this system: a .tar.gz on the Mac (and Linux), a .zip on Windows."""
    osname = {"Darwin": "mac", "Windows": "windows", "Linux": "linux"}.get(platform.system(), platform.system().lower())
    m = platform.machine().lower()
    arch = {"arm64": "aarch64", "aarch64": "aarch64", "x86_64": "x64", "amd64": "x64"}.get(m, m)
    if osname == "windows" and arch == "aarch64":
        arch = "x64"   # Adoptium has no Java 25 for Windows on ARM; Windows 11 runs the x64 one (and Minecraft) emulated
    return arch, f"https://api.adoptium.net/v3/binary/latest/25/ga/{osname}/{arch}/jdk/hotspot/normal/eclipse"


def unpack_jdk(archive, dest):
    """Unpack a JDK archive (.zip or .tar.gz) into dest without its top folder (jdk-25.../)."""
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir()
    if zipfile.is_zipfile(archive):
        with zipfile.ZipFile(archive) as z:
            for m in z.infolist():
                parts = Path(m.filename).parts
                if len(parts) < 2 or ".." in parts or m.is_dir():
                    continue
                target = dest.joinpath(*parts[1:])
                target.parent.mkdir(parents=True, exist_ok=True)
                with z.open(m) as src, open(target, "wb") as out:
                    shutil.copyfileobj(src, out)
                mode = (m.external_attr >> 16) & 0o777
                if mode:
                    os.chmod(target, mode)
        return
    with tarfile.open(archive) as t:
        for m in t.getmembers():
            parts = Path(m.name).parts
            if len(parts) < 2 or ".." in parts:
                continue
            m.name = str(Path(*parts[1:]))
            t.extract(m, dest)


def modrinth_download(slug, mc, loaders, dest_dir, prefer=None):
    """Newest release of a Modrinth project for this Minecraft version into dest_dir (skipped if a jar of it is there)."""
    q = f'game_versions=["{mc}"]&loaders={json.dumps(loaders)}'.replace('"', "%22").replace("[", "%5B").replace("]", "%5D")
    versions = fetch_json(f"https://api.modrinth.com/v2/project/{slug}/version?{q}")
    if not versions:
        raise SystemExit(f"{slug}: Modrinth has no build for Minecraft {mc} yet")
    v = next((x for x in versions if prefer and x["version_number"] == prefer), None) \
        or next((x for x in versions if x.get("version_type") == "release"), versions[0])
    if prefer and v["version_number"] != prefer:
        say(f"{slug}: {prefer} isn't available for {mc}; using {v['version_number']} (not tested with this engine)")
    f = next(x for x in v["files"] if x["primary"])
    target = dest_dir / f["filename"]
    if target.exists():
        say(f"{slug}: OK ({f['filename']})")
        return target
    for old in dest_dir.glob(f"{f['filename'].split('-')[0]}-*.jar") if dest_dir.is_dir() else []:
        old.unlink()   # an older build of the same mod
    say(f"{slug}: downloading {f['filename']} ({f['size'] // 1_000_000} MB) from Modrinth ...")
    download(f["url"], target, f["hashes"]["sha512"])
    say(f"{slug}: OK ({f['filename']})")
    return target


def fabric_installer():
    """The official Fabric installer (.exe), saved in ferramentas/ for the person to double-click once."""
    if any(TOOLS_DIR.glob("fabric-installer-*.exe")):
        say("fabric installer: OK")
        return
    vs = fetch_json("https://meta.fabricmc.net/v2/versions/installer")
    v = next((x["version"] for x in vs if x.get("stable")), vs[0]["version"])
    say(f"fabric installer: downloading {v} (about 1 MB) from the Fabric project ...")
    download(f"https://maven.fabricmc.net/net/fabricmc/fabric-installer/{v}/fabric-installer-{v}.exe", TOOLS_DIR / f"fabric-installer-{v}.exe")
    say("fabric installer: OK")


def build_mod():
    """Compile the Scene Engine mod with Gradle (needs the private Java 25; Gradle's cache stays in gradle_home/)."""
    jars = sorted((ROOT / "build" / "libs").glob("scene-engine-*.jar")) if (ROOT / "build" / "libs").is_dir() else []
    jars = [j for j in jars if "sources" not in j.name and "dev" not in j.name]
    src_newest = max(p.stat().st_mtime for p in (ROOT / "src").rglob("*") if p.is_file())
    if jars and jars[-1].stat().st_mtime >= src_newest:
        say(f"scene engine mod: OK ({jars[-1].name})")
    else:
        env = dict(os.environ, JAVA_HOME=str(java_home()), GRADLE_USER_HOME=str(GRADLE_HOME))
        say("scene engine mod: building (the first time Gradle downloads Minecraft and the build tools, about 1 GB: a few minutes) ...")
        r = subprocess.run(gradle_cmd() + ["--console=plain", "build"], cwd=ROOT, env=env)
        if r.returncode != 0:
            raise SystemExit("scene engine mod: the build failed (see the Gradle output above)")
        jars = [j for j in sorted((ROOT / "build" / "libs").glob("scene-engine-*.jar")) if "sources" not in j.name and "dev" not in j.name]
    (RUN / "mods").mkdir(parents=True, exist_ok=True)
    for old in (RUN / "mods").glob("scene-engine-*.jar"):
        old.unlink()
    shutil.copy2(jars[-1], RUN / "mods" / jars[-1].name)
    say(f"scene engine mod: OK (copied to jogo/mods/{jars[-1].name})")


def setup(_args):
    if not WIN:
        say("note: this motor is made for Windows 10/11")
    if java_home():
        say(f"java: OK ({java_home()})")
    else:
        arch, url = jdk_url()
        say(f"java: downloading Temurin 25 for {arch} into jdk/ (only used to build the mod) ...")
        with tempfile.TemporaryDirectory(dir=os.environ.get("TEMP")) as td:
            unpack_jdk(download(url, Path(td) / "jdk.archive"), JDK)
        say(f"java: OK ({java_home()})" if java_home() else "java: download finished but Java 25 still isn't usable")
    mc = props()["minecraft_version"]
    (RUN / "mods").mkdir(parents=True, exist_ok=True)
    modrinth_download("flashback", mc, ["fabric"], RUN / "mods", FLASHBACK_TESTED)
    modrinth_download("fabric-api", mc, ["fabric"], RUN / "mods", props()["fabric_api_version"])
    fabric_installer()
    if java_home():
        build_mod()
    say(f"setup done. Run `{PYCMD} tools/scene.py doctor` to check the rest.")


def launcher_profile_ok():
    """Read-only look at the official launcher's profile list: is there a Fabric profile whose game folder is jogo/?"""
    f = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming") / ".minecraft" / "launcher_profiles.json"
    try:
        profiles = json.loads(f.read_text(encoding="utf-8")).get("profiles", {})
    except (OSError, ValueError):
        return False
    mine = str(RUN.resolve()).lower()
    return any(str(p.get("gameDir", "")).lower().rstrip("\\/") == mine and "fabric" in str(p.get("lastVersionId", "")).lower()
               for p in profiles.values())


def doctor(_args):
    bad = 0

    def line(ok, what, fix="", required=True):
        nonlocal bad
        tag = "OK  " if ok else ("MISSING" if required else "optional, missing")
        say(f"[{tag}] {what}" + ("" if ok or not fix else f"\n          fix: {fix}"))
        if not ok and required:
            bad += 1

    line(WIN, "Windows", "this motor is made for Windows 10/11", required=False)
    line(sys.version_info >= (3, 9), f"Python {platform.python_version()}", "use the PANDORA Python ($PANDORA_PYTHON)")
    j = java_home()
    line(j is not None, f"Java 25 ({j})" if j else "Java 25 (only used to build the mod)", f"{PYCMD} tools/scene.py setup")
    fb = flashback_jar()
    line(fb is not None, f"Flashback in jogo/mods ({fb.name})" if fb else "Flashback in jogo/mods", f"{PYCMD} tools/scene.py setup")
    line(any((RUN / "mods").glob("fabric-api-*.jar")) if (RUN / "mods").is_dir() else False, "Fabric API in jogo/mods", f"{PYCMD} tools/scene.py setup")
    line(any((RUN / "mods").glob("scene-engine-*.jar")) if (RUN / "mods").is_dir() else False, "Scene Engine mod in jogo/mods", f"{PYCMD} tools/scene.py setup")
    line((ROOT / "gradlew.bat").exists(), "gradlew.bat", "gradlew.bat is missing: the motor folder is incomplete")
    line(shutil.which("ffmpeg") is not None, "ffmpeg", "the PANDORA FFmpeg should be on PATH (PANDORA_FFMPEG)")   # ffprobe is optional
    line(bool(os.environ.get("PANDORA_CODIFICADOR")), "PANDORA_CODIFICADOR (the video encoder PANDORA chose)", "only PANDORA sets it; the editor needs it")
    sys.path.insert(0, str(ROOT / "tools"))
    import _pyenv
    miss = _pyenv.missing()
    line(not miss, "Python packages numpy + Pillow (the editor, the smoothness check)" + (f": missing {', '.join(miss)}" if miss else ""),
         "they come with the PANDORA Python; if missing, tell the person")
    line(launcher_profile_ok(), "launcher profile (Fabric, game folder = jogo/)",
         "ask the person to create it in the official launcher (see PANDORA.md, section Este motor)", required=False)
    free = shutil.disk_usage(ROOT).free / 1e9
    line(free > 6, f"disk space: {free:.0f} GB free", "free at least 6 GB (Minecraft, build tools and replays)")
    say("game: running" if game_running() else "game: not running (the person opens it through the official launcher)")
    if LOCK.exists():
        say(f"lock: held: {LOCK.read_text().strip()}")
    say("all required parts are in place" if bad == 0 else f"{bad} required part(s) missing")
    return 1 if bad else 0


# ------------------------------------------------------------------ looks: extra people and custom textures
LOOKS = RUN / "resourcepacks" / "scene-engine-looks"


def build_looks(plans):
    """Writes the looks resource pack (extra people's skins, custom textures) from the plans' "looks" blocks.
    Returns a fingerprint of its content ("" = no pack). The PLAYER's skin is the one of the person's own account:
    the official launcher gives the real skin, and a resource pack can't replace it, so "looks.skin" is ignored."""
    import hashlib
    people, textures = {}, {}
    for path, _, d in plans:
        lk = d.get("looks") or {}
        base = path.parent
        if lk.get("skin"):
            say(f"  note: \"looks.skin\" in {path.name} is ignored: the player uses the skin of the person's own Minecraft account")
        for pid, pv in (lk.get("people") or {}).items():
            people[pid] = (base / (pv["skin"] if isinstance(pv, dict) else pv)).resolve()
        for tex, f in (lk.get("textures") or {}).items():
            textures[tex] = (base / f).resolve()
        for pe in d.get("people", []):
            if pe.get("skin", True) and pe["id"] not in people:
                raise SystemExit(f'person "{pe["id"]}" needs a skin: add it under "looks": {{"people": {{"{pe["id"]}": "skin.png"}}}}'
                                 f' (or set "skin": false for a default skin)')
    files = {}
    for pid, f in people.items():
        files[f"assets/sceneengine/textures/entity/people/{pid}.png"] = f
    if any('"dice"' in json.dumps(d) or "sceneengine:entity/die" in json.dumps(d) for _, _, d in plans):
        import die      # the die texture is drawn from code (tools/die.py), only when a plan rolls a die
        RUN.mkdir(parents=True, exist_ok=True)
        die.write_die_png(RUN / "die.png")
        files["assets/sceneengine/textures/entity/die.png"] = RUN / "die.png"
    for tex, f in textures.items():
        ns, _, rest = tex.rpartition(":")
        files[f"assets/{ns or 'minecraft'}/textures/{rest}.png"] = f
    for dest, f in files.items():
        if not f.exists():
            raise SystemExit(f"looks: file not found: {f}"
                             + (" (run make.py in that folder first: it draws the picture)" if (f.parent.parent / "make.py").exists() else ""))
    h = hashlib.sha1()
    for dest in sorted(files):
        h.update(dest.encode()); h.update(files[dest].read_bytes())
    if LOOKS.exists():
        shutil.rmtree(LOOKS)
    if not files:
        return ""
    (LOOKS).mkdir(parents=True)
    (LOOKS / "pack.mcmeta").write_text(json.dumps({"pack": {"description": "Scene Engine looks (made by scene.py)", "min_format": 84, "max_format": 999}}))
    for dest, f in files.items():
        (LOOKS / dest).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(f, LOOKS / dest)
    return h.hexdigest()[:12]


def use_looks_pack():
    """Turn the looks pack on in the game folder's options.txt. Only works before the game opens: a changed pack needs a
    game restart (the person closes and reopens it)."""
    opt = RUN / "options.txt"
    line = 'resourcePacks:["vanilla","file/scene-engine-looks"]'
    if opt.exists():
        lines = [l for l in opt.read_text().splitlines() if not l.startswith("resourcePacks:")]
        opt.write_text("\n".join(lines + [line]) + "\n")
    else:
        RUN.mkdir(parents=True, exist_ok=True)
        opt.write_text(line + "\n")


# ------------------------------------------------------------------ the game process
# Windows: the mod writes its own process id to run/scene-engine/game.pid (Inbox.java). That is checked with the
# Windows API (cheap enough for every 2 seconds while a scene records, unlike starting PowerShell to search command
# lines). macOS: pgrep finds the game by the scene.home=... mark that build.gradle puts on its command line.
GAME_PID = ENGINE / "game.pid"


def _win_kernel32():
    import ctypes
    from ctypes import wintypes
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.OpenProcess.restype = wintypes.HANDLE
    k.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    k.CloseHandle.argtypes = (wintypes.HANDLE,)
    k.GetExitCodeProcess.argtypes = (wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD))
    k.GetProcessTimes.argtypes = (wintypes.HANDLE,) + (ctypes.POINTER(wintypes.FILETIME),) * 4
    k.QueryFullProcessImageNameW.argtypes = (wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD))
    return ctypes, wintypes, k


def _win_process(pid):
    """(alive, image file name, creation time as a Unix timestamp) for a Windows process id."""
    ctypes, wintypes, k = _win_kernel32()
    h = k.OpenProcess(0x1000, False, int(pid))   # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return ctypes.get_last_error() == 5, "", 0.0   # 5 = access denied: it exists but belongs to someone else
    try:
        code = wintypes.DWORD()
        alive = bool(k.GetExitCodeProcess(h, ctypes.byref(code))) and code.value == 259   # STILL_ACTIVE
        buf, n = ctypes.create_unicode_buffer(1024), wintypes.DWORD(1024)
        name = ntpath.basename(buf.value) if k.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(n)) else ""
        t = [wintypes.FILETIME() for _ in range(4)]
        created = 0.0
        if k.GetProcessTimes(h, *[ctypes.byref(x) for x in t]):
            created = ((t[0].dwHighDateTime << 32 | t[0].dwLowDateTime) - 116444736000000000) / 1e7
        return alive, name, created
    finally:
        k.CloseHandle(h)


def pid_alive(pid):
    if WIN:
        return _win_process(pid)[0]
    try:
        os.kill(int(pid), 0)    # (on Windows os.kill would end the process instead of testing it)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def kill(pid, tree=False, hard=False):
    """End a process. Windows: taskkill (/T = with everything it started). macOS: a signal to the process, or to its
    whole process group with tree=True (the game is started in a group of its own)."""
    if WIN:
        subprocess.run(["taskkill", "/F"] + (["/T"] if tree else []) + ["/PID", str(int(pid))], capture_output=True)
        return
    try:
        if tree:
            os.killpg(int(pid), signal.SIGTERM)
        else:
            os.kill(int(pid), signal.SIGKILL if hard else signal.SIGTERM)
    except (ProcessLookupError, PermissionError, ValueError):
        pass


def keep_awake(pid):
    """Keep the computer from sleeping while the process runs (the Mac's caffeinate -w; on Windows a small helper
    that holds SetThreadExecutionState until the process ends)."""
    quiet = dict(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if WIN:
        helper = ("import ctypes,sys\n"
                  "k=ctypes.WinDLL('kernel32')\n"
                  "k.SetThreadExecutionState(0x80000003)\n"   # ES_CONTINUOUS | ES_SYSTEM_REQUIRED | ES_DISPLAY_REQUIRED
                  "k.OpenProcess.restype=ctypes.c_void_p\n"
                  "h=k.OpenProcess(0x00100000,False,int(sys.argv[1]))\n"   # SYNCHRONIZE
                  "k.WaitForSingleObject.argtypes=(ctypes.c_void_p,ctypes.c_uint32)\n"
                  "h and k.WaitForSingleObject(h,0xFFFFFFFF)\n")
        flags = 0x08000000 | 0x00000200   # CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP (detached, a venv python opened a black console)
        subprocess.Popen([sys.executable, "-c", helper, str(pid)], creationflags=flags, **quiet)
    elif shutil.which("caffeinate"):
        subprocess.Popen(["caffeinate", "-dimsu", "-w", str(pid)], start_new_session=True, **quiet)


def game_pids():
    try:
        pid = int(GAME_PID.read_text().split()[0])
    except (OSError, ValueError, IndexError):
        return []
    if not WIN:
        return [pid] if pid_alive(pid) else []
    alive, name, created = _win_process(pid)
    # a process id can be reused after the game is gone: it must be a java process started before the file
    ours = alive and name.lower().startswith("java") and created <= GAME_PID.stat().st_mtime + 2
    return [pid] if ours else []


def game_running():
    return bool(game_pids())


def lock_is_ours():
    # this process's own lock: two sessions using the same engine folder used to both pass the folder-only check,
    # run at once and kill each other's game (11-30: river Short runs + kit test runs)
    return LOCK.exists() and LOCK.read_text().startswith(f"scene-engine scene.py {ROOT} (pid {os.getpid()})")


def take_lock(wait_min=0):
    LOCK.parent.mkdir(parents=True, exist_ok=True)
    waited = 0
    while True:
        if lock_is_ours():
            return
        try:
            fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, f"scene-engine scene.py {ROOT} (pid {os.getpid()}) since {time.strftime('%H:%M:%S')}\n".encode())
            os.close(fd)
            return
        except FileExistsError:
            holder = LOCK.read_text().strip() if LOCK.exists() else "?"
            import re
            m = re.match(r"scene-engine scene\.py .* \(pid (\d+)\)", holder)
            if m and not pid_alive(int(m.group(1))):   # left behind by a scene.py that was killed: take it over
                say(f"removing a stale lock: {holder}")
                LOCK.unlink(missing_ok=True)
                continue
            if waited >= wait_min * 60:
                raise SystemExit(f"another run is using the game (lock {LOCK}: {holder}). Try again later, or use --wait-lock MINUTES.")
            if waited == 0:
                say(f"waiting for the game lock: {holder}")
            time.sleep(10)
            waited += 10


def release_lock():
    if lock_is_ours():
        LOCK.unlink()


def gradle_cmd():
    """The project's Gradle wrapper (only used to BUILD the mod, never to run the game). Windows: gradlew.bat through
    cmd, run in the engine folder (cwd), so a path with spaces never goes through cmd's quoting."""
    return ["cmd", "/c", "gradlew.bat"] if WIN else [str(ROOT / "gradlew")]


def start(args=None, quiet=False, looks=""):
    """Make sure the game is open and ready for plans. This script never starts the game: the person opens it through the
    official launcher (their own account), with the PANDORA profile. Not open -> prints OPEN_GAME_MSG, exit code 3."""
    state_file = ENGINE / "game.json"
    want = {"looks": looks}
    if game_running():
        have = json.loads(state_file.read_text()) if state_file.exists() else {"looks": ""}
        if have == want:
            keep_game_awake()
            if not quiet:
                say("game: already running")
            return
        say("game: the skins or textures of this plan changed, so the game must be closed and opened again")
        stop(None)
    if looks:
        use_looks_pack()
    ENGINE.mkdir(parents=True, exist_ok=True)
    state_file.write_text(json.dumps(want))
    wait_min = getattr(args, "wait", 0) or 0
    t0 = time.time()
    while not game_running():
        if time.time() - t0 >= wait_min * 60:
            say(OPEN_GAME_MSG)
            raise SystemExit(NO_GAME)
        time.sleep(3)
    keep_game_awake()
    say("game: open and ready")


def keep_game_awake():
    """The computer must not sleep while the game records (once per game process)."""
    mark = ENGINE / "awake.pid"
    for pid in game_pids():
        if not mark.exists() or mark.read_text().strip() != str(pid):
            keep_awake(pid)
            mark.write_text(str(pid))


def stop(_args=None):
    if game_running():
        INBOX.mkdir(parents=True, exist_ok=True)
        (INBOX / "QUIT").write_text("")
        t0 = time.time()
        while game_running() and time.time() - t0 < 60:
            time.sleep(2)
        if game_running():
            for pid in game_pids():
                kill(pid)
            time.sleep(3)
        (INBOX / "QUIT").unlink(missing_ok=True)
    GAME_PID.unlink(missing_ok=True)
    say("game: stopped")


def status(_args):
    say("game: running" if game_running() else "game: not running")
    say(f"lock: {LOCK.read_text().strip()}" if LOCK.exists() else "lock: free")
    waiting = sorted(p.name for p in INBOX.glob("*.json")) if INBOX.is_dir() else []
    say(f"inbox: {', '.join(waiting) if waiting else 'empty'}")
    for st in sorted(GAME_OUT.glob("*/status.json")) if GAME_OUT.is_dir() else []:
        s = json.loads(st.read_text())
        say(f"  {s['plan']}: {s['state']}" + (f" ({s.get('error') or s.get('note')})" if s.get("error") or s.get("note") else ""))


# ------------------------------------------------------------------ running plans
def run_step(plan_file, name, step, limit_s):
    """Copy the plan into the inbox as <name>.<step>.json and wait for its status. Returns (ok, error)."""
    st = GAME_OUT / name / "status.json"
    st.unlink(missing_ok=True)
    dropped = INBOX / f"{name}.{step}.json"
    for old in (ENGINE / "failed" / dropped.name, ENGINE / "done" / dropped.name):
        old.unlink(missing_ok=True)
    shutil.copy(plan_file, dropped)
    last, last_change = None, time.time()
    while True:
        time.sleep(2)
        if not game_running():
            return False, f"the game closed unexpectedly (see {GAME_LOG})"
        if st.exists():
            try:
                s = json.loads(st.read_text())
            except json.JSONDecodeError:
                continue
            if s["state"] != last:
                last, last_change = s["state"], time.time()
                say(f"  {name}: {s['state']}")
            if s["state"] == "done":
                return True, None
            if s["state"] == "failed":
                return False, s.get("error", "failed")
        failed_copy = ENGINE / "failed" / dropped.name
        if failed_copy.exists() and not st.exists():   # the game rejected it before writing a status (e.g. a bad plan)
            return False, f"the game rejected the plan (see {GAME_LOG})"
        if last is None and not dropped.exists() and time.time() - last_change > 60:
            return False, "the plan left the inbox but no status appeared within a minute"
        if time.time() - last_change > limit_s:
            return False, f"stuck for {limit_s // 60} minutes at '{last or 'waiting in the inbox'}'"


def sync(src, dst, skip=()):
    dst.mkdir(parents=True, exist_ok=True)
    for f in src.iterdir():
        if f.is_file() and f.name not in skip:
            shutil.copy2(f, dst / f.name)


def restart():
    say("  the game must be opened again by the person ...")
    have = json.loads((ENGINE / "game.json").read_text()) if (ENGINE / "game.json").exists() else {}
    stop(None)
    start(None, quiet=True, looks=have.get("looks", ""))   # exits with code 3 (ask the person to open the game)


PREVIEW_SCALE, PREVIEW_FPS = 4, 10


def small(c):
    """a camera (or the plan's export block) at preview size: a quarter of the width and height, 10 fps"""
    c = dict(c)
    for k in ("width", "height"):
        if c.get(k):
            c[k] = max(16, int(c[k]) // PREVIEW_SCALE // 2 * 2)
    if c.get("fps"):
        c["fps"] = PREVIEW_FPS
    return c


def preview_plan(path, d):
    """the same plan with a light export: no shaders, quarter size, 10 fps"""
    p = json.loads(json.dumps(d))
    x = p.get("export", {})
    p["export"] = {**x, "shaders": False, "width": max(16, int(x.get("width", 1080)) // PREVIEW_SCALE // 2 * 2),
                   "height": max(16, int(x.get("height", 1920)) // PREVIEW_SCALE // 2 * 2), "fps": PREVIEW_FPS}
    p["cameras"] = [small(c) for c in p.get("cameras", [])]
    dest = ENGINE / "expanded" / f"{path.stem}.preview.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(p, indent=1))
    return dest


def contact_sheets(gout, dest, d):
    """move the preview videos to out/<name>/preview/ and lay 8 evenly spaced frames of each side by side"""
    import re
    shutil.rmtree(dest, ignore_errors=True)
    dest.mkdir(parents=True)
    for c in d.get("cameras", []):
        src = gout / f"{c['name']}.mp4"
        if not src.exists():
            continue
        mp4 = dest / src.name
        shutil.move(str(src), mp4)
        info = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(mp4)], capture_output=True, text=True).stderr
        m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", info)
        dur = int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3]) if m else 0
        if dur <= 0:
            continue
        sheet = dest / f"{c['name']}_sheet.jpg"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(mp4), "-vf", f"fps=8/{dur:.3f},scale=270:-2,tile=8x1",
                        "-frames:v", "1", "-q:v", "3", str(sheet)], capture_output=True)
        times = ", ".join(f"{dur * (k + 0.5) / 8:.1f}" for k in range(8))
        say(f"  preview {c['name']}: {sheet}  (frames at {times} s)")
    say("  look at every sheet: subject in frame, nothing blocking the view (trees, walls, the player's back), props where "
        "they should be. Fix cameras in out/<name>/cameras.json and --preview again; real export only once they're right.")


def run(args):
    plans = []
    for p in args.plans:
        path = Path(p).resolve()
        try:
            d = json.loads(path.read_text())
        except Exception as e:
            raise SystemExit(f"can't read plan {p}: {e}")
        shaders_asked = bool((d.get("export") or {}).get("shaders"))   # shaders are not part of this motor: always off
        if shaders_asked:
            say(f"  note: {path.name} asks for shaders; this motor films without shaders")
        if d.get("visuals") or shaders_asked or any("move" in c for c in d.get("cameras", [])):   # ready-made visuals + camera moves (tools/visuals.py, tools/moves.py)
            sys.path.insert(0, str(ROOT / "tools"))
            import visuals
            d = visuals.expand(d)
            if shaders_asked:
                d["export"] = {**d["export"], "shaders": False}
            exp = ENGINE / "expanded"
            exp.mkdir(parents=True, exist_ok=True)
            # looks paths stay relative to the original plan's folder
            if d.get("looks"):
                lk = dict(d["looks"])
                for key in ("skin",):
                    if lk.get(key):
                        lk[key] = str((path.parent / lk[key]).resolve())
                if lk.get("people"):
                    lk["people"] = {k: str((path.parent / (v["skin"] if isinstance(v, dict) else v)).resolve()) for k, v in lk["people"].items()}
                if lk.get("textures"):
                    lk["textures"] = {k: str((path.parent / v).resolve()) for k, v in lk["textures"].items()}
                d["looks"] = lk
            path = exp / path.name
            path.write_text(json.dumps(d, indent=1))
        plans.append((path, d.get("name") or path.stem, d))
    out_root = Path(args.out).resolve() if args.out else ROOT / "out"
    looks = build_looks(plans)
    start(args, quiet=True, looks=looks)      # exit code 3 if the person has not opened the game yet
    take_lock(getattr(args, "wait_lock", 0) or 0)
    failed = []
    try:
        for path, name, d in plans:
            say(f"== {name} ({path.name})")
            out, gout = out_root / name, GAME_OUT / name
            out.mkdir(parents=True, exist_ok=True)
            ticks = d.get("warmup", 60) + d.get("lead", 20) + d.get("length", 0) + d.get("tail", 20)
            slow = d.get("slow", [])   # "slow" windows take (20 / rate) times longer in real time
            for w in ([slow] if isinstance(slow, dict) else slow):
                ticks += int((w["to"] - w["from"]) * (20 / w.get("rate", 4) - 1))
            preview = getattr(args, "preview", False)
            if not args.export and not (preview and (out / "replay.zip").exists() and (out / "log.json").exists()):
                start(None, quiet=True, looks=looks)
                ok = False
                for take in range(1, args.retakes + 1):
                    ok, err = run_step(path, name, "record", 300 + ticks // 20 * 4)
                    if not ok:
                        say(f"  record failed: {err}")
                        if "stuck" in (err or "") or "closed" in (err or ""):
                            restart()
                            continue
                        break
                    t = subprocess.run([sys.executable, str(ROOT / "tools" / "check_timing.py"), str(gout / "log.json")],
                                       capture_output=True, text=True)
                    say("  " + t.stdout.strip())
                    if t.returncode == 0:
                        break
                    ok = False
                    if take < args.retakes:
                        say("  retake: the machine was too busy and the game ran unevenly")
                if not ok:
                    failed.append(name)
                    continue
                for f in ("replay.zip", "log.json"):
                    shutil.copy2(gout / f, out / f)
            if not args.record:
                if preview:
                    path = preview_plan(path, d)
                start(None, quiet=True, looks=looks)
                gout.mkdir(parents=True, exist_ok=True)
                for f in ("replay.zip", "log.json"):        # export only: bring the recording to the game side
                    if not (gout / f).exists() and (out / f).exists():
                        shutil.copy2(out / f, gout / f)
                override = out / "cameras.json"               # camera overrides go in out/<name>/cameras.json
                cams = json.loads(override.read_text()) if override.exists() else d.get("cameras", [])
                if any("frame" in c for c in cams):           # "frame" cameras: worked out from where things really were
                    fc = subprocess.run([sys.executable, str(ROOT / "tools" / "frame_cameras.py"), str(path),
                                         str(gout / "log.json"), str(gout / "cameras.json")]
                                        + (["--base", str(override)] if override.exists() else []),
                                        capture_output=True, text=True)
                    say("  " + (fc.stdout.strip() or fc.stderr.strip()[-400:]))
                    if fc.returncode != 0:
                        failed.append(name)
                        continue
                elif override.exists():
                    shutil.copy2(override, gout / "cameras.json")
                else:
                    (gout / "cameras.json").unlink(missing_ok=True)
                if preview and (gout / "cameras.json").exists():
                    (gout / "cameras.json").write_text(json.dumps([small(c) for c in json.loads((gout / "cameras.json").read_text())], indent=1))
                for c in d.get("cameras", []):
                    for folder in ((gout,) if preview else (out, gout)):   # a preview never touches the real videos
                        (folder / f"{c['name']}.mp4").unlink(missing_ok=True)
                ok, err = run_step(path, name, "export", 600 + 180 * len(d.get("cameras", [])))
                if not ok:
                    say(f"  export failed: {err}")
                    if "stuck" in (err or "") or "closed" in (err or ""):
                        restart()
                    failed.append(name)
                    continue
                if preview:
                    contact_sheets(gout, out / "preview", d)
                    continue
                sync(gout, out, skip=("replay.zip", "log.json", "cameras.json"))
                # what the editor needs to find moments in the videos: the plan and the cameras as exported
                shutil.copy2(path, out / "plan.json")
                used = json.loads((gout / "cameras.json").read_text()) if (gout / "cameras.json").exists() else d.get("cameras", [])
                (out / "cameras_used.json").write_text(json.dumps(used, indent=1))
                shutil.rmtree(out / "frames", ignore_errors=True)
                subprocess.run([sys.executable, str(ROOT / "tools" / "frames.py"), str(out)], capture_output=True)
                # every export gets the smoothness check (frozen frames, backward steps, camera lurches): out/<name>/smooth.json
                new = [str(out / f"{c['name']}.mp4") for c in used if (out / f"{c['name']}.mp4").exists()]
                if new:
                    sm = subprocess.run([sys.executable, str(ROOT / "tools" / "check_smooth.py"), "--json"] + new,
                                        capture_output=True, text=True)
                    try:
                        res = json.loads(sm.stdout)
                        (out / "smooth.json").write_text(json.dumps(res, indent=1))
                        sys.path.insert(0, str(ROOT / "tools"))
                        import check_smooth
                        for r in res:
                            say("  smooth: " + check_smooth.line(r).replace(str(out) + os.sep, ""))
                        if any(r["verdict"] == "FAIL" for r in res):
                            say("  smooth: FAIL above = jumpy or laggy motion a viewer will see. Fix it before editing "
                                "(camera keys too far apart or uneven, a prop or entity jumping), then --export again.")
                    except Exception:
                        say("  smooth: check failed to run: " + (sm.stderr.strip()[-300:] or "no output"))
            log = json.loads((out / "log.json").read_text())
            for e in log.get("events", []):
                say(f"    t={e.get('t')} {e.get('name')}")
            vids = sorted(f.name for f in out.glob("*.mp4"))
            say(f"  done: {out}" + (f"  videos: {', '.join(vids)}" if vids else ""))
    finally:
        release_lock()
        if getattr(args, "close", False):
            stop(None)
    if failed:
        say(f"FAILED: {', '.join(failed)}")
        return 1
    return 0


def main():
    sys.path.insert(0, str(ROOT / "tools"))
    import _pyenv
    _pyenv.reexec()   # Windows: run again in Python's UTF-8 mode
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("setup")
    sub.add_parser("doctor")
    s = sub.add_parser("start")
    s.add_argument("--wait", type=int, default=0, help="minutes to wait for the person to open the game (default: don't wait)")
    sub.add_parser("stop")
    sub.add_parser("status")
    r = sub.add_parser("run")
    r.add_argument("plans", nargs="+")
    g = r.add_mutually_exclusive_group()
    g.add_argument("--record", action="store_true")
    g.add_argument("--export", action="store_true")
    g.add_argument("--preview", action="store_true", help="quick framing check: quarter size, 10 fps, out/<name>/preview/")
    r.add_argument("--retakes", type=int, default=3)
    r.add_argument("--keep-open", action="store_true", help="(default now: the game stays open, the person closes it)")
    r.add_argument("--close", action="store_true", help="close the game when the run ends")
    r.add_argument("--wait", type=int, default=0, help="minutes to wait for the person to open the game")
    r.add_argument("--wait-lock", type=int, default=0)
    r.add_argument("--out", help="where results go (default: out/ in this project)")
    a = ap.parse_args()
    rc = {"setup": setup, "doctor": doctor, "start": start, "stop": stop, "status": status, "run": run}[a.cmd](a)
    sys.exit(rc or 0)


if __name__ == "__main__":
    main()
