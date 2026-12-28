"""Rules of tools/importer.py by manuals, one module for each series

Series which were imported first have their rules in the importer, the others have a
module here: f1.py is for STM32F1. The importer finds all of them by itself. Module is
only data, it has some of these tables:

    BLOCKS          {(chip, peripheral): (block, features)}
    RESET_VALUES    {(chip, peripheral): {register: value}}, what the block has different
    VALUES          {(chip, peripheral): {'REGISTER.FIELD': constants}}, constants which
                    depend on the chip
    CORES           {series or line: (chip, changes)}, chip with the same core and what
                    differs from it. `missing` is a list of units of the core table which
                    the vendor left out.
    CLOCKS          {chip: table}, limits of clocks as in a chip table
    IRQ_OWNERS      {(series, interrupt): peripherals}, what its name doesn't say. When it is
                    the one of the header, names in SVD are not used.
    IRQ_NAMES       {name in the header in upper case: our name}
    IRQS            {(chip, peripheral): {interrupt: number}}, what the header doesn't have.
                    False is for what only the header has, or what belongs to another core.
    OUTPUTS         {(chip, peripheral): names}, DMA of a multiplexer when the reference
                    has another one
    HEADER_NAMES    {series: {instance in the header: our name}}
    BASES           {(chip, peripheral): address}, when the header has another one, or no
                    instance of the peripheral
    MISSING         {chip: peripherals}, what only the header has
    DEV_IDS         {chip: DEV_ID}, when STM32_open_pin_data doesn't know it
    NEWER_SVD       {chip: SVD file of the same silicon, which is newer}
    DEVICES         {series: {device: SVD file, or None}}, devices which are in no pack
    NOTES           {chip: text}, added to the comment at the beginning of its table

Names of chips are the ones of our data (STM32F103xB). Each table has a comment with the
chapter of the manual.
"""

import importlib
import pkgutil

TABLES = (
    'BLOCKS', 'RESET_VALUES', 'VALUES', 'CORES', 'CLOCKS', 'IRQ_OWNERS', 'IRQ_NAMES',
    'IRQS', 'OUTPUTS', 'HEADER_NAMES', 'BASES', 'MISSING', 'DEV_IDS', 'NEWER_SVD',
    'DEVICES', 'NOTES')


def modules():
    """All modules with rules"""
    return [
        importlib.import_module(f'{__name__}.{item.name}')
        for item in pkgutil.iter_modules(__path__)]


def add_rules(name, table):
    """Add one table of all modules to the one of the importer

    The same key at two places is an error, one of them would be lost. Tables of a whole series
    can be divided to more modules, only their own keys must differ.
    """
    for module in modules():
        rules = getattr(module, name, {})
        both = table.keys() & rules.keys()
        if name in ('HEADER_NAMES', 'DEVICES'):
            both = {key for key in both if table[key].keys() & rules[key].keys()}
            rules = {key: {**table.get(key, {}), **items} for key, items in rules.items()}
        if both:
            raise ValueError(
                f"{module.__name__}.{name}: {sorted(both)[0]} is already known")
        table.update(rules)
