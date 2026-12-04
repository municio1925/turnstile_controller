import importlib.util
import sys
import types
from pathlib import Path


sys.modules.setdefault("systemd", types.ModuleType("systemd"))
journal = types.ModuleType("systemd.journal")
journal.JournalHandler = type("JournalHandler", (), {})
sys.modules.setdefault("systemd.journal", journal)
evdev = types.ModuleType("evdev")
evdev.InputDevice = object
evdev.list_devices = lambda: []
sys.modules.setdefault("evdev", evdev)

spec = importlib.util.spec_from_file_location("find_device_under_test", Path(__file__).parents[1] / "find_device.py")
find_device = importlib.util.module_from_spec(spec)
spec.loader.exec_module(find_device)


class FakeDevice:
    def __init__(self, name, vendor=None, product=None):
        self.name = name
        self.info = types.SimpleNamespace(vendor=vendor, product=product)


def test_new_acr_reader_is_detected_by_usb_id():
    device = FakeDevice("ACR205-QR-MF", 0xFFFF, 0x0035)
    assert find_device.is_qr_device(device)


def test_new_acr_reader_is_detected_by_keyboard_interface_name():
    device = FakeDevice("BARCODE SCANNER Keyboard Interface")
    assert find_device.is_qr_device(device)


def test_old_reader_detection_is_preserved():
    assert find_device.is_qr_device(FakeDevice("TMC HIDKeyBoard"))


def test_ordinary_keyboard_is_not_selected():
    assert not find_device.is_qr_device(FakeDevice("Generic USB Keyboard", 0x046D, 0xC31C))
