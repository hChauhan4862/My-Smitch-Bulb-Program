from enum import Enum

class DeviceSettingName(Enum):
    RGB = "01"
    # BRIGHTNESS = "02" # For White bulbs only
    STATUS = "03"
    FLASH = "04"
    RAINBOW = "05"
    CANDLE = "06"
    BRIGHTNESS = "07" # For RGB CCT bulbs
    POWER = "09"
    TEMPERATURE = "10"

def prepareCommand(setting_name: DeviceSettingName, OnOff: bool = True, red: int = 0, green: int = 0, blue: int = 0, brightness: int = 0, temperature: int = 0) -> str:
    # Validate input ranges based on decompiled Android app code
    if setting_name == DeviceSettingName.RGB:
        # RGB values: 0-255 (from Android Color class standard)
        red = max(0, min(255, red))
        green = max(0, min(255, green)) 
        blue = max(0, min(255, blue))
        rgb = f"{red:03d}{green:03d}{blue:03d}"
        command = f"0001xx{setting_name.value}{rgb}"
    elif setting_name == DeviceSettingName.BRIGHTNESS:
        # Brightness: 5-100 (from SuccessSetupFragment validation logic)
        brightness = max(5, min(100, brightness))
        command = f"0001xx{setting_name.value}{brightness:03d}"
    elif setting_name == DeviceSettingName.STATUS:
        command = f"0001xx{setting_name.value}"
    elif setting_name == DeviceSettingName.FLASH:
        command = f"0001xx{setting_name.value}" + ("1" if OnOff else "0")
    elif setting_name == DeviceSettingName.RAINBOW:
        command = f"0001xx{setting_name.value}" + ("1" if OnOff else "0")
    elif setting_name == DeviceSettingName.CANDLE:
        command = f"0001xx{setting_name.value}" + ("1" if OnOff else "0")
    elif setting_name == DeviceSettingName.POWER:
        command = f"0001xx{setting_name.value}xxx" + ("1" if OnOff else "0")
    elif setting_name == DeviceSettingName.TEMPERATURE:
        # Temperature: 2700-6500 Kelvin (from SuccessSetupFragment validation)
        temperature = max(2700, min(6500, temperature))
        command = f"0001xx{setting_name.value}{temperature:04d}"
    else:
        raise ValueError("Invalid setting name")
    return command

# Example usage and testing
if __name__ == "__main__":
    print("Testing SmitchCommandBuilder...")
    print("="*50)
    
    # Test all command types
    test_cases = [
        (DeviceSettingName.STATUS, {}, "0001xx03"),
        (DeviceSettingName.RGB, {"red": 255, "green": 0, "blue": 0}, "0001xx01255000000"), 
        (DeviceSettingName.RGB, {"red": 0, "green": 255, "blue": 0}, "0001xx01000255000"),
        (DeviceSettingName.BRIGHTNESS, {"brightness": 100}, "0001xx07100"),
        (DeviceSettingName.BRIGHTNESS, {"brightness": 50}, "0001xx07050"),
        (DeviceSettingName.POWER, {"OnOff": True}, "0001xx09xxx1"),
        (DeviceSettingName.POWER, {"OnOff": False}, "0001xx09xxx0"),
        (DeviceSettingName.TEMPERATURE, {"temperature": 6500}, "0001xx106500"),
        (DeviceSettingName.TEMPERATURE, {"temperature": 2700}, "0001xx102700"),
        (DeviceSettingName.RAINBOW, {"OnOff": True}, "0001xx051"),
        (DeviceSettingName.RAINBOW, {"OnOff": False}, "0001xx050"),
        (DeviceSettingName.FLASH, {"OnOff": True}, "0001xx041"),
        (DeviceSettingName.FLASH, {"OnOff": False}, "0001xx040"),
        (DeviceSettingName.CANDLE, {"OnOff": True}, "0001xx061"),
        (DeviceSettingName.CANDLE, {"OnOff": False}, "0001xx060"),
        # Boundary validation tests
        (DeviceSettingName.RGB, {"red": 300, "green": 0, "blue": 0}, "0001xx01255000000"),  # Over max (300->255)
        (DeviceSettingName.RGB, {"red": -10, "green": 300, "blue": 0}, "0001xx01000255000"),  # Under min (-10->0, 300->255)
        (DeviceSettingName.BRIGHTNESS, {"brightness": 3}, "0001xx07005"),  # Under min (3->5)
        (DeviceSettingName.BRIGHTNESS, {"brightness": 120}, "0001xx07100"),  # Over max (120->100)
        (DeviceSettingName.TEMPERATURE, {"temperature": 2000}, "0001xx102700"),  # Under min (2000->2700)
        (DeviceSettingName.TEMPERATURE, {"temperature": 8000}, "0001xx106500"),  # Over max (8000->6500)
    ]
    
    all_passed = True
    for setting, params, expected in test_cases:
        try:
            result = prepareCommand(setting, **params)
            if result == expected:
                print(f"✅ {setting.name}: {result}")
            else:
                print(f"❌ {setting.name}: Expected {expected}, got {result}")
                all_passed = False
        except Exception as e:
            print(f"❌ {setting.name}: Error - {e}")
            all_passed = False
    
    print("="*50)
    print(f"Overall: {'✅ All tests passed!' if all_passed else '❌ Some tests failed'}")