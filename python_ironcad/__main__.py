"""Setup script: registers IronCAD's API DLLs.  Run with:  python -m python_ironcad"""

import ctypes
import subprocess
import sys
from pathlib import PureWindowsPath

IRONCAD_VERSIONS = range(35, 25, -1)

COM_DLLS = [
    "3iICApiIronCADApp.dll",
    "3iICApiDrawing.dll",
    "3iICApiCore.dll",
    "3iICApiBase.dll",
]

# regsvr32 exit codes
REGSVR32_ERRORS = {
    1: "invalid arguments",
    2: "OleInitialize failed",
    3: "the DLL could not be loaded (missing file or dependency)",
    4: "the DLL has no DllRegisterServer entry point",
    5: "DllRegisterServer failed (is the prompt running as administrator?)",
}


def is_admin():
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def elevated_parameters(argv):
    """Command line for the elevated process, quoted so paths with spaces survive."""
    return subprocess.list2cmdline(argv)


def relaunch_as_admin():
    """Start this script again with admin rights. Returns False if that failed."""
    result = ctypes.windll.shell32.ShellExecuteW(
        None, "runas", sys.executable, elevated_parameters(sys.argv), None, 1
    )
    # ShellExecuteW returns a value greater than 32 on success.
    return result > 32


def get_ironcad_install_dir(version):
    import winreg

    try:
        key_path = fr"SOFTWARE\IronCAD\IRONCAD\{version}.0"
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key_path) as key:
            install_dir, _ = winreg.QueryValueEx(key, "InstallDir")
            return install_dir
    except FileNotFoundError:
        return None


def find_ironcad():
    """Return (version, install_dir) of the newest installed IronCAD, or (None, None)."""
    for version in IRONCAD_VERSIONS:
        install_dir = get_ironcad_install_dir(version)
        if install_dir:
            return version, install_dir
    return None, None


def dll_paths(install_dir):
    """Full paths of the DLLs to register. Works with or without a trailing backslash."""
    bin_dir = PureWindowsPath(install_dir, "bin")
    return [bin_dir / name for name in COM_DLLS]


def register_dlls(install_dir, run=subprocess.run):
    """Register every DLL and return the names of those that failed."""
    failures = []
    for path in dll_paths(install_dir):
        # /s stops regsvr32 from showing a dialog box; the exit code tells us the result.
        result = run(["regsvr32", "/s", str(path)], cwd=install_dir)
        if result.returncode == 0:
            print(f"Registered {path.name}")
        else:
            reason = REGSVR32_ERRORS.get(result.returncode, "unknown error")
            print(
                f"Failed to register {path}: regsvr32 exit code "
                f"{result.returncode} ({reason})"
            )
            failures.append(path.name)
    return failures


def main():
    if not is_admin():
        inp = input("python-ironcad setup requires admin privileges. Do you want to continue? (y/n): ")
        if inp.lower() != "y":
            sys.exit()
        if not relaunch_as_admin():
            print("Could not start the setup with admin privileges.")
            sys.exit(1)
        sys.exit()

    print("Running with admin privileges")
    version, install_dir = find_ironcad()
    if install_dir is None:
        print("No supported IRONCAD version found")
        input("Press Enter to exit...")
        sys.exit(1)
    print(f"IRONCAD {version}.0 InstallDir: {install_dir}")
    print("IRONCAD installation directory found. Proceeding with setup...")

    print("Registering COM components...")
    failures = register_dlls(install_dir)
    if failures:
        print(f"Could not register: {', '.join(failures)}")
        input("Press Enter to exit...")
        sys.exit(1)
    print("All COM components registered successfully.")
    input("Setup completed successfully. Press Enter to exit...")


if __name__ == "__main__":
    main()
