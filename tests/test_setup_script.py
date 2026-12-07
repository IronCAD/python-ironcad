"""Unit tests for the setup script (python -m python_ironcad).

They run without IronCAD or comtypes, on any OS:
    python -m unittest discover tests
"""

import contextlib
import importlib.util
import io
import pathlib
import unittest
from types import SimpleNamespace

# Load the script by path: importing the python_ironcad package itself
# currently requires Windows, comtypes and an IronCAD installation.
_path = pathlib.Path(__file__).parent.parent / "python_ironcad" / "__main__.py"
_spec = importlib.util.spec_from_file_location("ironcad_setup", _path)
setup = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(setup)


class DllPathsTest(unittest.TestCase):
    def test_with_and_without_trailing_backslash(self):
        expected = [
            rf"C:\Program Files\IronCAD\2025\bin\{name}" for name in setup.COM_DLLS
        ]
        for install_dir in (r"C:\Program Files\IronCAD\2025", "C:\\Program Files\\IronCAD\\2025\\"):
            with self.subTest(install_dir=install_dir):
                self.assertEqual([str(p) for p in setup.dll_paths(install_dir)], expected)


class ElevatedParametersTest(unittest.TestCase):
    def test_path_with_spaces_is_one_argument(self):
        argv = [r"C:\Program Files\Python312\Lib\site-packages\python_ironcad\__main__.py"]
        params = setup.elevated_parameters(argv)
        self.assertEqual(params, f'"{argv[0]}"')

    def test_every_argument_with_spaces_is_quoted(self):
        argv = [r"C:\My Scripts\setup.py", "--flag", "a b"]
        self.assertEqual(
            setup.elevated_parameters(argv), '"C:\\My Scripts\\setup.py" --flag "a b"'
        )


class RegisterDllsTest(unittest.TestCase):
    def run_register(self, returncodes):
        calls = []

        def fake_run(args, cwd):
            calls.append(args)
            return SimpleNamespace(returncode=returncodes[len(calls) - 1])

        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            failures = setup.register_dlls(r"C:\IronCAD", run=fake_run)
        return failures, calls, out.getvalue()

    def test_all_succeed(self):
        failures, calls, output = self.run_register([0, 0, 0, 0])
        self.assertEqual(failures, [])
        self.assertEqual(len(calls), 4)
        self.assertEqual(calls[0], ["regsvr32", "/s", r"C:\IronCAD\bin\3iICApiIronCADApp.dll"])
        self.assertNotIn("Failed", output)

    def test_reports_each_failure_with_reason(self):
        failures, calls, output = self.run_register([0, 3, 0, 5])
        # Keeps going after a failure, so every DLL gets a result.
        self.assertEqual(len(calls), 4)
        self.assertEqual(failures, ["3iICApiDrawing.dll", "3iICApiBase.dll"])
        self.assertIn("exit code 3 (the DLL could not be loaded", output)
        self.assertIn("exit code 5 (DllRegisterServer failed", output)

    def test_unknown_exit_code(self):
        failures, _, output = self.run_register([0, 0, 0, 42])
        self.assertEqual(failures, ["3iICApiBase.dll"])
        self.assertIn("exit code 42 (unknown error)", output)


class FindIronCADTest(unittest.TestCase):
    def test_picks_newest_installed_version(self):
        installed = {34: r"C:\IronCAD\2024", 33: r"C:\IronCAD\2023"}
        original = setup.get_ironcad_install_dir
        setup.get_ironcad_install_dir = installed.get
        try:
            self.assertEqual(setup.find_ironcad(), (34, r"C:\IronCAD\2024"))
        finally:
            setup.get_ironcad_install_dir = original

    def test_none_installed(self):
        original = setup.get_ironcad_install_dir
        setup.get_ironcad_install_dir = lambda version: None
        try:
            self.assertEqual(setup.find_ironcad(), (None, None))
        finally:
            setup.get_ironcad_install_dir = original


if __name__ == "__main__":
    unittest.main()
