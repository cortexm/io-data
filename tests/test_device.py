"""Tests of names of devices and of what is known about the chip in a debugger"""

import collections
import contextlib
import io
import unittest

from io_data import cli as _cli
from io_data import device as _device
from io_data import reader as _reader

CHIPS = {
    'A': ['STM32X100x6', 'STM32X100x8'],
    'B': ['STM32X100xB'],
    'C': ['STM32X100x8-A', 'STM32X100xB-A'],
    'P': ['STM32X200PB', 'STM32X200PC'],
    'R': ['STM32X200RB', 'STM32X200RC'],
    'W': ['STM32WBA55xE', 'STM32WBA55xG'],
}


class TestFind(unittest.TestCase):
    """Chips by the name of a device"""

    def test_find(self):
        """Full names, only their beginnings, and names with x"""
        for name, expected in (
                ('STM32X100C6T6', {'A': ('6',)}),
                ('STM32X100C6', {'A': ('6',)}),
                ('STM32X100x8', {'A': ('8',)}),
                ('STM32X100CBTx', {'B': ('B',)}),
                ('STM32X100', {
                    'A': ('6', '8'), 'B': ('B',), 'C': ('8', 'B')}),
                ('STM32X200P', {'P': ('B', 'C')}),
                ('STM32X200Px', {'P': ('B', 'C')}),
                ('STM32X200xB', {'P': ('B',), 'R': ('B',)}),
                # WBA has one more character
                ('STM32WBA55CGU6', {'W': ('G',)}), ('STM32WBA55', {'W': ('E', 'G')}),
                ('STM32WBA5', {}), ('STM32WBA52CGU6', {}),
                # X in upper case is only the code of pins
                ('STM32X200XB', {}), ('STM32X100XBT6', {'B': ('B',)}),
                ('STM32X200VBT6', {}), ('STM32X100CZT6', {}),
                ('STM32X300C6T6', {}), ('X100', {}), ('', {})):
            with self.subTest(name):
                self.assertEqual(_device.find(name, CHIPS), expected)

    def test_line(self):
        for name, expected in (
                ('STM32F303VCT6', 'STM32F303'), ('STM32F303xC', 'STM32F303'),
                ('STM32WBA55CGU6', 'STM32WBA55'), ('STM32WB55CG', 'STM32WB55'),
                ('STM32WBA5', 'STM32WBA5'), ('STM32F3', 'STM32F3'), ('', '')):
            with self.subTest(name):
                self.assertEqual(_device.line(name), expected)

    def test_version(self):
        """Letter after the temperature is a version, or only packing"""
        for name, expected in (
                ('STM32X100C8T6A', 'C'), ('STM32X100C8T6ATR', 'C'),
                ('STM32X100C8-A', 'C'), ('STM32X100C8T6TR', 'A'),
                ('STM32X100C8T6', 'A'), ('STM32X200PBT6A', 'P')):
            with self.subTest(name):
                self.assertEqual(list(_device.find(name, CHIPS)), [expected])
        self.assertEqual(_device.find('STM32X100C8-B', CHIPS), {})

    def test_errors(self):
        """Wrong lists of devices"""
        for devices, message in (
                ('STM32X100x6', 'must be a list'),
                (['STM32X100'], 'wrong name'), ([5], 'wrong name'),
                (['STM32X100x6T6'], 'wrong name'),
                (['STM32X100x6', 'STM32X100x6'], 'twice')):
            with self.subTest(devices):
                with self.assertRaisesRegex(_reader.DataError, message):
                    _device.parse_devices({'devices': devices}, 'X')


class TestData(unittest.TestCase):
    """Chips in the repository"""

    @classmethod
    def setUpClass(cls):
        cls.data = _reader.Data()
        cls.chips = {
            name: cls.data.chip(name) for name in cls.data.chip_names()}

    def test_devices(self):
        """Each device is exactly one chip, with the code of its FLASH

        MCU with two cores has a chip for each of them: STM32H745_CM4 and _CM7.
        """
        for name, chip in self.chips.items():
            self.assertTrue(chip.devices, name)
            line, _, core = name.partition('_')
            names = [
                item for item in self.chips
                if item.startswith(f'{line}_')] if core else [name]
            self.assertEqual(len(names), 2 if core else 1)
            for device in chip.devices:
                with self.subTest(device):
                    code = tuple(_device.flash_codes([device]))
                    self.assertEqual(
                        self.data.find_chips(device), dict.fromkeys(names, code))
            # the name of a chip is all its devices
            with self.subTest(name):
                self.assertIn(name, self.data.find_chips(name))

    def test_known(self):
        """Names of real MCUs"""
        for device, chip in (
                ('STM32F303VCT6', 'STM32F303xC'), ('STM32F303VB', 'STM32F303xC'),
                ('STM32F303RET6', 'STM32F303xE'), ('STM32F030F4P6', 'STM32F030x6'),
                ('STM32L151RCT6', 'STM32L151xC'), ('STM32L151RCT6A', 'STM32L151xCA'),
                ('STM32L152VDT6X', 'STM32L152xDx'), ('STM32F412ZGT6', 'STM32F412Zx'),
                ('STM32H743XIH6', 'STM32H743'), ('STM32L151xBA', 'STM32L151xBA'),
                # only the ones with Q have SMPS
                ('STM32H730ABI6Q', 'STM32H730xxQ'), ('STM32H730ZBT6', 'STM32H730xx'),
                ('STM32H7A3ZIT6Q', 'STM32H7A3xx')):
            with self.subTest(device):
                self.assertEqual(list(self.data.find_chips(device)), [chip])

    def test_dev_id(self):
        """DEV_ID is the same only for MCUs with the same silicon"""
        for name, dev_id in (
                ('STM32F407', 0x413), ('STM32F417', 0x413),
                ('STM32H743', 0x450), ('STM32L152xE', 0x437)):
            with self.subTest(name):
                self.assertEqual(self.chips[name].dev_id, dev_id)
        # DBGMCU of WL is only for its Cortex-M4. WB0 and WL3 have only the part number in
        # SYSCFG.JTAG_ID
        self.assertEqual(
            [name for name, chip in self.chips.items()
             if not chip.dev_id and not name.endswith('_CM0P')
             and not name.startswith(('STM32WB0', 'STM32WL3'))], [])

    def test_second_core(self):
        """Each core has its own bits of clocks and its own watchdog"""
        for name, clock, irq in (
                # RM0453 7.4.20 and 7.4.38, WWDG isn't connected to Cortex-M0+
                ('STM32WL55_CM4', {0x58000060: 1 << 14}, {'WWDG': 0}),
                ('STM32WL55_CM0P', {0x58000160: 1 << 14}, {})):
            with self.subTest(name):
                chip = self.chips[name]
                self.assertEqual(chip.linked('USART1'), clock)
                self.assertEqual(chip.peripherals['WWDG'].irq, irq)
        for name, freeze, peripheral in (
                # RM0399 63.5.8, table 151
                ('STM32H745_CM7', 0x5C00103C, 'WWDG1'),
                ('STM32H745_CM4', 0x5C001040, 'WWDG2')):
            with self.subTest(name):
                chip = self.chips[name]
                self.assertEqual(chip.linked('TIM2', 'freeze'), {freeze: 1})
                self.assertEqual(chip.peripherals[peripheral].irq, {peripheral: 0})

    def test_freeze(self):
        """Watchdogs and timers can be stopped when the core is halted"""
        without = collections.defaultdict(list)
        for name, chip in self.chips.items():
            for peripheral in chip.peripherals if chip.dev_id else ():
                if peripheral.startswith(('TIM', 'IWDG', 'WWDG', 'RTC')):
                    if not chip.linked(peripheral, 'freeze'):
                        without[peripheral].append(name)
        # Cat.1 of L1 doesn't have the bit (RM0038 30.16.4), nor F1 (RM0008 31.16.3)
        self.assertEqual(without, {
            'RTC': [name for name in self.chips if name.startswith('STM32F1')] + [
                'STM32L100xB', 'STM32L151xB', 'STM32L152xB']})
        chip = self.chips['STM32F407']
        self.assertEqual(
            chip.linked('IWDG', 'freeze'), {0xE0042008: 1 << 12})
        self.assertEqual(chip.linked('TIM1', 'freeze'), {0xE004200C: 1})

    def test_command(self):
        """Chip can be given by its device"""
        for name in ('STM32F303VCT6', 'stm32f303xc', 'stm32f303vct6'):
            with self.subTest(name):
                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    _cli.main(['chip', name])
                self.assertEqual(
                    output.getvalue().splitlines()[0],
                    'STM32F303xC: STM32F303xB, STM32F303xC')
        with self.assertRaisesRegex(SystemExit, 'can be STM32F303x8, '):
            _cli.main(['chip', 'STM32F303'])
        with self.assertRaisesRegex(SystemExit, 'unknown chip'):
            _cli.main(['chip', 'STM32X303'])


if __name__ == '__main__':
    unittest.main()
