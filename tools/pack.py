"""Pins and facts of the newest series from packs of ST

STM32_open_pin_data doesn't have STM32C5, STM32G5 and STM32H7P, their packs (stm32c5xx-dfp,
...) have the same facts in another format. This module gives them in the form of XML files
of STM32_open_pin_data, so tools/importer.py and tools/pins.py need only one reader:

    Pin         pin with its signals, attribute AF of a signal is its number, which
                STM32_open_pin_data has only in another file
    Die         DIE44F, DEV_ID of the silicon
    IP          only the one of GPIO, its version is the die. Packs don't have versions of
                peripherals, only lists of what they can do.
    Frequency   limit of the core in MHz, it is in the description of the pack (.pdsc)

One package is one file in Descriptors/pinout, shared by more MCUs:

    STM32C5(3-4)2C(B-C)Tx_pinout.json       C532 and C542, FLASH B and C
    STM32C551R(C-E)Tx(J-_)_pinout.json      with J at the end or without it
"""

import functools
import itertools
import json
import re
import xml.etree.ElementTree as ET

_XMLNS = '{http://dummy.com}'
_PINOUT = 'Descriptors/pinout'
_SUFFIX = '_pinout'
# beginning of the version of GPIO, STM32_open_pin_data has STM32C091xx_gpio_v1_0 there
DIE = 'DIE'
_GROUP = re.compile(r'\(([^)]+)\)')
# STM32C532CBTx, STM32H7P4IIKxQ: line, code of pins, code of FLASH size and version
_DEVICE = re.compile(r'STM32(\w{4})(\w)(\w)\w*?x([A-Z]?)')
_NUMBER = re.compile(r'AF(\d+)')


def is_pack(directory):
    """True if the directory with headers is a pack which has also pins"""
    return (directory / _PINOUT).is_dir()


def names(text):
    """All names of one file: A(B-C)x(J-_) is ABxJ, ABx, ACxJ and ACx"""
    parts = _GROUP.split(text)
    return [''.join(items) for items in itertools.product(*(
        ['' if item == '_' else item for item in part.split('-')] if index % 2 else [part]
        for index, part in enumerate(parts)))]


def _devices(path):
    """List of (line, code of pins, code of FLASH size, version) of one file"""
    return [
        match.groups() for name in names(path.stem.removesuffix(_SUFFIX))
        for match in [_DEVICE.fullmatch(name)] if match]


@functools.cache
def pin_files(directory, line):
    """List of (code of pins, codes of FLASH size, version, path) of a line (C532)"""
    result = []
    for path in sorted((directory / _PINOUT).glob(f'*{_SUFFIX}.json')):
        codes = {}
        for device_line, pins, code, version in _devices(path):
            if device_line == line:
                codes.setdefault((pins, version), []).append(code)
        result += [
            (pins, items, version, path) for (pins, version), items in codes.items()]
    return result


@functools.cache
def frequencies(directory):
    """Dict {device: limit of its core in MHz}, device is STM32C532CB"""
    result = {}

    def _add(element, clock):
        for processor in element.findall('processor'):
            clock = processor.get('Dclock', clock)
        if element.tag == 'device' and clock:
            result[element.get('Dname')] = int(clock) // 1000000
        for child in element:
            if child.tag in ('subFamily', 'device'):
                _add(child, clock)

    for path in directory.glob('*.pdsc'):
        for family in ET.parse(path).getroot().iter('family'):
            _add(family, None)
    return result


@functools.cache
def tree(path):
    """One package as the root of its XML file in STM32_open_pin_data"""
    package = json.loads(path.read_text(encoding='utf-8'))
    die = DIE + package['characteristics']['die_name']
    root = ET.Element(f'{_XMLNS}Mcu')
    ET.SubElement(root, f'{_XMLNS}Die').text = die
    ET.SubElement(root, f'{_XMLNS}IP', {
        'Name': 'GPIO', 'InstanceName': 'GPIO', 'Version': die})
    limits = frequencies(path.parent.parent.parent)
    for limit in sorted({
            limits[device] for line, pins, code, _ in _devices(path)
            for device in [f'STM32{line}{pins}{code}'] if device in limits}):
        ET.SubElement(root, f'{_XMLNS}Frequency').text = str(limit)
    pads = {
        name: ET.SubElement(root, f'{_XMLNS}Pin', {'Name': name})
        for name in dict.fromkeys(bond['die_pad'] for bond in package['bonds'])}
    for signal in package['signals']:
        # there is only one Ethernet, STM32_open_pin_data has it without the number
        attributes = {'Name': re.sub(r'^ETH1_', 'ETH_', signal['name'])}
        if 'id' in signal['function']:
            attributes['AF'] = signal['function']['id']
        ET.SubElement(pads[signal['die_pad']], f'{_XMLNS}Signal', attributes)
    return root


def numbers(root, pin_name):
    """Dict {(pin, signal): number} of one package, a tuple when it has more of them

    Pin_name is a pattern of the beginning of a pad: PC14 of PC14-OSC32_IN(OSC32_IN).
    """
    found = {}
    for pin in root.iter(f'{_XMLNS}Pin'):
        match = pin_name.match(pin.get('Name'))
        for signal in pin.iter(f'{_XMLNS}Signal') if match else ():
            if signal.get('AF'):
                found.setdefault((match[0], signal.get('Name')), set()).add(
                    int(_NUMBER.fullmatch(signal.get('AF'))[1]))
    return {
        key: tuple(sorted(items)) if len(items) > 1 else min(items)
        for key, items in found.items()}
