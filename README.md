# POS CLI Tool

A lightweight command-line interface to quickly purchase items via the SVIA POS API. It uses fuzzy string matching, so you don't need to type the exact product names, and supports bulk purchasing in a single command.

## Installation

This project is built using modern Python packaging (`pyproject.toml`). The recommended way to install it globally on your system is using **`uv`** (or `pipx`), which safely isolates the tool and automatically adds the `pos` command to your `$PATH`.

### Option 1: Install via `uv` (Recommended)
If you don't have `uv` installed, get it via: `curl -LsSf https://astral.sh/uv/install.sh | sh`

Navigate to the directory containing this repository and run:
```bash
uv tool install .
```

### Option 2: Install via `pipx`
If you don't have `pipx` installed, get it via: `python3 -m
pip install --user pipx && python3 -m pipx ensurepath`
Navigate to the directory containing this repository and run:
```bash
pipx install .
```

## Usage

The `pos` command takes a string of items you want to purchase.

**Basic Syntax:**
```bash
pos [optional_amount] <item_name>, [optional_amount] <item_name>
```

### Features
* **Fuzzy Matching:** You do not need to type the exact product name. The tool will find the closest match (e.g., `mandarijn` will match the correct database entry).
* **Multiple Items:** Separate different products using a comma `,`.
* **Quantities:** Prefix the item name with a number and a space to buy multiple of that item. If omitted, the default is `1`.
* **Safety Prompt:** If the total cost of your command exceeds **€5.00**, the script will pause and ask for confirmation before executing the transaction.

### Examples

Buy a single item:
```bash
pos mandarijn
```

Buy multiple of the same item:
```bash
pos 3 mandarijn
```

Buy multiple different items at once:
```bash
pos 2 mandarijn, lipton peach, 3 appel
```
