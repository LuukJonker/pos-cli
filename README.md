# POS CLI Tool

A lightweight command-line interface to quickly purchase items via the SVIA POS API. It uses fuzzy string matching, so you don't need to type the exact product names, and supports bulk purchasing in a single command.

## Prerequisites

This script requires Python 3 and a couple of external libraries. You can install the required dependencies using `pip`:

```bash
pip install requests thefuzz
```

## Installation

To run this tool from anywhere on your system using the `pos` command, we will make the script executable and link it to your user's binary directory.

**1. Make the script executable**
Navigate to the directory containing `pos.py` and grant it execute permissions:
```bash
chmod +x pos.py
```

**2. Create a symbolic link in your PATH**
Link the script to `~/.local/bin/` (the standard local binary directory for Fedora and most Linux distributions) and name the link `pos`:
```bash
ln -s "$(pwd)/pos.py" ~/.local/bin/pos
```

*Note: Ensure that `~/.local/bin` is included in your system's `$PATH`. If your shell doesn't recognize the `pos` command after linking, add `export PATH="$HOME/.local/bin:$PATH"` to your `~/.bashrc` or `~/.zshrc`.*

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
