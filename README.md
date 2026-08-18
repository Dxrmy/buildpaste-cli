# BuildPaste CLI

A powerful, ultra-fast, and stateless command-line interface for downloading Minecraft builds from [BuildPaste](https://buildpaste.net) directly into `.schem` (WorldEdit / Sponge) or `.litematic` (Litematica) schematic formats.

## Features

- **Direct Download**: Download any build by ID, full website URL, or in-game `/paste <ID>` command.
- **Premium Build Support**: Download premium-locked builds using `--premium` with the full build page URL.
- **Dual Format Support**: Export to standard Sponge Schematics (`.schem`) or native Litematica format (`.litematic`) individually or simultaneously.
- **Full NBT & TileEntity Preservation**: Retains complete chest inventories, enchanted items, armor durability, custom fireworks, banners, and campfire data.
- **1.20 ➔ 1.21 Component Migration**: Automatically convert legacy item NBT compounds into modern 1.20.5+ and 1.21 item components for modern container compatibility.
- **Raw Survival Ingredients Breakdown**: Deconstructs all placed blocks (stairs, slabs, fences, trapdoors, chests, lanterns) down to raw gatherable resources (Logs, Cobblestone, Sand, Iron, Coal) with exact stack counts and detailed recipe usage breakdown.
- **Structure Rotation**: Rotate structures by 90°, 180°, or 270° on export with automatic coordinate translation and block state property realignment.
- **Multi-Target & Batch Processing**: Download multiple builds at once using delimited strings (commas, semicolons, pipes) or read a list of builds from a text file with concurrent multi-threading.
- **Metadata Inspection**: View build dimensions, block counts, tags, descriptions, and download statistics without downloading full payloads.

## Automation & Scripting Features

BuildPaste CLI was designed to integrate cleanly into automated build workflows, CI/CD pipelines, and shell scripts:
- **Machine-Readable JSON (`--json`)**: Add `--json` to any command for clean, parseable JSON on `stdout`.
- **Standard Exit Codes**: Exits with status `0` on success and `1` on failure (e.g. invalid ID or network errors).
- **Flexible Input Normalization**: Automatically extracts clean Build IDs whether given raw IDs, web URLs, or in-game command strings.
- **Zero-Dependency Fallback**: Automatically falls back to standard Python library `urllib` if `requests` is not installed.

## Installation

Clone the repository and install the recommended dependencies:

```bash
git clone https://github.com/Dxrmy/buildpaste-cli.git
cd buildpaste-cli
pip install -r requirements.txt
```

*(On Windows, you can also run `buildpaste.bat` directly from Command Prompt or PowerShell).*

**PowerShell one-liner (no manual clone needed):**

```powershell
# Download and run (choose Install or Portable on first run)
irm https://raw.githubusercontent.com/Dxrmy/buildpaste-cli/main/buildpaste.ps1 | iex
```

Or save it locally and run it any time:

```powershell
# Once: download the runner
Invoke-WebRequest https://raw.githubusercontent.com/Dxrmy/buildpaste-cli/main/buildpaste.ps1 -OutFile buildpaste.ps1
# Then: run it — choose Install (permanent) or Portable (auto-cleans temp files)
.\buildpaste.ps1 --premium "https://buildpaste.net/build/premium-..."
```

## Usage Examples

**1. Download a Build (Both Formats)**
```bash
python buildpaste.py j44NMDxmry5HdPTIHWnO
```

**2. Download from Full URL or In-Game Command**
```bash
python buildpaste.py "https://buildpaste.net/build/mansion-survival-house-j44NMDxmry5HdPTIHWnO"
python buildpaste.py "/paste j44NMDxmry5HdPTIHWnO" -f litematic -o my_mansion
```

**3. Premium Build Download**
```bash
python buildpaste.py --premium "https://buildpaste.net/build/premium-spacious-mansion_XXXX"
```
Pass the full premium build page URL with `--premium`. Works with all flags, batch processing, and format options.

**4. Fix Version-Mismatch Crashes (`--strip-states`)**
```bash
python buildpaste.py --premium "https://buildpaste.net/build/premium-..." -f litematic --strip-states
```
Some older builds carry block state properties (e.g. wall `west="false"`) that don't exist in newer MC versions and can crash Litematica. `--strip-states` removes those incompatible properties for safe loading.

**5. Survival Materials & Recipe Breakdown**
```bash
python buildpaste.py j44NMDxmry5HdPTIHWnO --materials-only
```
*Outputs both raw base resources (with exact stack counts) and the placed blocks breakdown:*
```text
[1] RAW GATHERING INGREDIENTS & WHAT THEY GO TO:
  - Cobblestone: 2,419 (37 stacks + 51)
      -> 1,247 cobblestone/stone -> 831 Stone Brick Stairs
      -> 937 cobblestone/stone -> 937 Stone Bricks
      -> 118 cobblestone/stone -> 118 Stone
  - Spruce Log: 2,007 (31 stacks + 23)
      -> 1,096 used directly as Stripped Spruce Log
      -> 333 logs -> 1,331 Spruce Planks
      -> 230 logs -> 613 Spruce Stairs

[2] PLACED BLOCKS LIST (52 unique blocks):
  - Spruce Planks: 1,331
  - Stripped Spruce Log: 1,096
  - Stone Bricks: 937
```

**4. 1.20 ➔ 1.21 Component Migration**
```bash
python buildpaste.py euL6i6JyOwBxUGBxl00Z --1-21
```

**5. Multi-Target Delimited String**
```bash
python buildpaste.py "j44NMDxmry5HdPTIHWnO,Z1mEzZCGvVajvPxpRjdK;euL6i6JyOwBxUGBxl00Z"
```

**6. Batch Downloading from a File**
```bash
python buildpaste.py -i builds.txt -d ./schematics -j 4
```

**7. Rotating a Build Clockwise**
```bash
python buildpaste.py Z1mEzZCGvVajvPxpRjdK --rotate 90
```

**8. Machine-Readable JSON Output**
```bash
python buildpaste.py Z1mEzZCGvVajvPxpRjdK --json
```

**9. Metadata Only**
```bash
python buildpaste.py j44NMDxmry5HdPTIHWnO --info
```

## Tips

- Use `-f schem` for WorldEdit / Axiom and `-f litematic` for Litematica.
- Use `--materials-only` to plan survival resource gathering before downloading or placing files.
- In batch mode, the `-j / --threads` flag accelerates multi-build downloads concurrently.

## License

MIT License. See [LICENSE](LICENSE) for details.
