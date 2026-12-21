import importlib.machinery
import importlib.util
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

script = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/local/bin/retrolinux-hardware"
loader = importlib.machinery.SourceFileLoader("hardware", str(script))
spec = importlib.util.spec_from_loader(loader.name, loader)
hw = importlib.util.module_from_spec(spec)
loader.exec_module(hw)


class HardwareTest(unittest.TestCase):
    def test_probe_success(self):
        with patch.object(hw.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, "driver\n")) as run:
            self.assertEqual(hw.probe(("lsusb",), 5), "driver")
            self.assertEqual(run.call_args.kwargs["timeout"], 5)

    def test_probe_timeout(self):
        with patch.object(hw.subprocess, "run", side_effect=subprocess.TimeoutExpired(["glxinfo"], 8, output=b"partial")):
            self.assertIn("Tempo limite de 8s", hw.probe(("glxinfo", "-B"), 8))

    def test_probe_missing(self):
        with patch.object(hw.subprocess, "run", side_effect=FileNotFoundError()):
            self.assertEqual(hw.probe(("lsmod",), 3), "Ferramenta indisponível.")

    def test_report_streams_before_slow_probe(self):
        with patch.object(hw, "probe", return_value="mock") as probe:
            report = hw.report()
            self.assertIn("Hardware e drivers", next(report))
            self.assertIn("Processador", next(report))
            self.assertIn("Kernel", next(report))
            probe.assert_not_called()
            self.assertIn("mock", next(report))
            self.assertIn("OpenGL", "".join(report))
            self.assertEqual(probe.call_count, len(hw.PROBES))


if __name__ == "__main__":
    unittest.main()
