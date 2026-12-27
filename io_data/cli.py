"""Command line: io-data"""

import argparse
import os
import sys

from io_data import export as _export
from io_data import reader as _reader
from io_data import svd as _svd


def _secure(item):
    """Address of a peripheral or a memory for the secure state, when it has it"""
    return '' if item.secure_base is None else f'/{item.secure_base:08x}'


def _print_memories(chip):
    """Memories for each size of FLASH, and values programmed by the vendor"""
    for code, memories in chip.memory_tables.items():
        print("memories:" if code is None else f"memories, FLASH code {code}:")
        for memory in sorted(memories.values(), key=lambda item: item.base):
            print(
                f"  {memory.base:08x}{_secure(memory)} {memory.name:<12}"
                f" {memory.size:>8} {memory.access:<3}"
                f" {' '.join(memory.dma)}".rstrip())
    if chip.factory:
        print("programmed by the vendor:")
    for value in chip.factory.values():
        print(f"  {value.address:08x} {value.name:<12} {value.size:>8}")


def _print_clocks(chip):
    """The highest frequencies, for each voltage scale when they depend on it"""
    if not chip.clocks:
        return
    print("the highest frequencies in MHz:")
    for clock, limits in chip.clocks.frequencies.items():
        print(f"  {clock:<8}", ' '.join(
            f"{'' if scale is None else f'{scale}='}{limit / 1000000:g}"
            for scale, limit in limits.items()))


def _print_requests(chip):
    """Requests of each channel of DMA

    With the number of the request, or with fields which move it there.
    """
    channels = {}
    for route in chip.routes:
        if route.value is not None:
            condition = f'={route.value}'
        else:
            condition = ''.join(
                f'[{setting.field}={setting.value}]'
                for setting in route.settings)
        channels.setdefault((route.dma, route.channel), []).append(
            f'{route.request}{condition}')
    if channels:
        print("DMA requests:")
    for (dma, channel), requests in sorted(channels.items()):
        print(f"  {dma} {channel}: {' '.join(requests)}")


def _selection(number):
    """Number of an alternate function, or values of fields: (USART1_REMAP=1)"""
    if number is None:
        return ''
    if isinstance(number, tuple) and isinstance(number[0], int):
        return f"={'/'.join(map(str, number))}"
    if isinstance(number, tuple):
        remaps = [
            ' '.join(f'{item.field}={item.value}' for item in items)
            for items in number]
        return f"({' or '.join(remaps)})"
    return f'={number}'


def _print_pins(chip):
    """Functions of each pin, =7 is the number of the alternate function"""
    if chip.pins:
        print("pins:")
    for pin, functions in chip.pins.items():
        print(f"  {pin}:", ' '.join(
            f'{function}{_selection(number)}'
            for function, number in functions.items()))


def _print_chip(chip):
    """Expanded chip table"""
    print(f"{chip.name}: {chip.description}")
    if chip.imported:
        print("imported automatically, not reviewed")
    variants = chip.variants()
    if chip.core:
        core = chip.core
        variants |= core.variants()
        print(
            f"core {core.name} {core.revision} [{' '.join(core.features)}],"
            f" {core.interrupts} interrupts, {core.priority_bits} bits of"
            " priority")
    else:
        print("core is not described yet")
    for peripheral in sorted(
            chip.all_peripherals.values(), key=lambda item: item.base):
        name = peripheral.block.name
        irq = ' '.join(
            f'{key}={number}' for key, number in peripheral.irq.items())
        print(
            f"  {peripheral.base:08x}{_secure(peripheral)} {peripheral.name:<12}"
            f" {name}_{variants[name]}"
            f" [{' '.join(peripheral.features)}] {irq}".rstrip())
    _print_memories(chip)
    _print_clocks(chip)
    _print_requests(chip)
    _print_pins(chip)
    if chip.incomplete:
        print(
            "not described yet, or not in the chip:",
            ' '.join(chip.unknown_peripherals()) or '-')


def _chip(data, name):
    """Chip by its name in any letter case, or by a device (STM32F303VCT6)"""
    names = {item.upper(): item for item in data.chip_names()}
    if name.upper() in names:
        return data.chip(names[name.upper()])
    # x is any letter also in upper case, only when nothing else is found
    found = data.find_chips(name) or data.find_chips(name.upper())
    if len(found) > 1:
        raise _reader.DataError(f"{name} can be {', '.join(found)}")
    return data.chip(next(iter(found), name))


def main(arguments=None):
    """Entry point of the command"""
    parser = argparse.ArgumentParser(
        prog='io-data', description="Data for ARM Cortex-M MCUs")
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('list', help="list of chips")
    command = commands.add_parser(
        'chip', help="chip table with all includes expanded")
    command.add_argument('chip', help="STM32F303xC, or a device STM32F303VCT6")
    command = commands.add_parser('svd', help="export SVD file")
    command.add_argument('chip', help="as for chip")
    command.add_argument('-o', '--output', help="default: standard output")
    args = parser.parse_args(arguments)
    data = _reader.Data()
    try:
        if args.command == 'list':
            print('\n'.join(data.chip_names()))
        elif args.command == 'chip':
            _print_chip(_chip(data, args.chip))
        else:
            document = _export.export(_chip(data, args.chip))
            if args.output:
                _svd.save(document, args.output)
            else:
                sys.stdout.write(_svd.dumps(document).decode())
        # short output is still in the buffer, a closed pipe is found only here
        sys.stdout.flush()
    except _reader.DataError as err:
        sys.exit(f"error: {err}")
    except BrokenPipeError:
        # reader of the pipe (head, less) has ended, the rest of the buffer must
        # go somewhere, otherwise Python reports the same error at its exit
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        sys.exit(1)


if __name__ == '__main__':
    main()
