import logging
import os

from systemd.journal import JournalHandler
import re

from evdev import InputDevice, list_devices

# Set up the logger
logger = logging.getLogger("qr_logger")
logger.setLevel(logging.INFO)
journal_handler = JournalHandler()

QR_DEVICE_NAME_SUBSTRINGS = (
    "TMC HIDKeyBoard",
    "Megahunt",
    "YOKO HID GUM",
    "WCM HIDKeyBoard",
    "BARCODE SCANNER Keyboard Interface",
)
QR_USB_IDS = {(0xFFFF, 0x0035)}


def _usb_id(device):
    info = getattr(device, "info", None)
    vendor = getattr(info, "vendor", getattr(device, "vendor", None))
    product = getattr(info, "product", getattr(device, "product", None))
    try:
        return int(vendor), int(product)
    except (TypeError, ValueError):
        return None


def is_qr_device(device):
    name = str(getattr(device, "name", ""))
    return (
        any(substring.lower() in name.lower() for substring in QR_DEVICE_NAME_SUBSTRINGS)
        or _usb_id(device) in QR_USB_IDS
    )


def find_qr_devices():
    use_usb_hub = os.getenv("USE_USB_HUB", "True").lower() == "true"
    devices = [InputDevice(path) for path in list_devices()]
    found_devices = []

    for device in devices:
        logger.info(f"Device: {device.name}")

        if is_qr_device(device):
            logger.info(f"Found device: {device}")
            is_extended = False if not use_usb_hub else is_usb_extended_device(device)
            if is_extended:
                logger.info(f"{device.path} is connected to usb-extender")
            device.is_extended = is_extended
            found_devices.append(device)

    if not found_devices:
        return []

    return found_devices


def is_usb_extended_device(device: InputDevice) -> bool:
    """
    Determines if the USB device has an extended device path.

    Args:
        device (evdev.device.InputDevice): The input device to check.

    Returns:
        bool: True if the device has an extended device path, False otherwise.
    """
    # The device.phys property contains the physical path of the device
    phys = device.phys

    # Regex to match the extended USB path pattern
    extended_pattern = re.compile(r"usb-\d+\.\d+\.\d+/")

    # Return True if the pattern matches, otherwise return False
    return bool(extended_pattern.search(phys))


if __name__ == "__main__":
    all_devices = [InputDevice(path) for path in list_devices()]
    if all_devices:
        print("Input devices:")
        for device in all_devices:
            print(f"  {device.path}: {device.name!r} phys={device.phys!r}")
    else:
        print("No input devices found.")

    found_devices = find_qr_devices()
    if found_devices:
        print("Matched QR devices:")
        for device in found_devices:
            print(f"  {device.path}: {device.name!r} extended={device.is_extended}")
    else:
        print("No matching keyboard QR devices found.")
