[![Tags](https://img.shields.io/github/v/tag/xioTechnologies/x-IMU3-CSV.svg)](https://github.com/xioTechnologies/x-IMU3-CSV/tags/)
[![Build](https://img.shields.io/github/actions/workflow/status/xioTechnologies/x-IMU3-CSV/main.yml?branch=main)](https://github.com/xioTechnologies/x-IMU3-CSV/actions/workflows/main.yml)
[![Pypi](https://img.shields.io/pypi/v/ximu3csv.svg)](https://pypi.org/project/ximu3csv/)
[![Python](https://img.shields.io/python/required-version-toml?tomlFilePath=https://raw.githubusercontent.com/xioTechnologies/x-IMU3-CSV/main/pyproject.toml)](https://pypi.org/project/ximu3csv/)
[![License](https://img.shields.io/badge/License-MIT-blue.svg)](https://opensource.org/licenses/MIT)

[![Tags](https://img.shields.io/github/v/tag/xioTechnologies/x-IMU3-CSV.svg)](https://github.com/xioTechnologies/x-IMU3-CSV/tags/)
[![Build](https://img.shields.io/github/actions/workflow/status/xioTechnologies/x-IMU3-CSV/main.yml?branch=main)](https://github.com/xioTechnologies/x-IMU3-CSV/actions/workflows/main.yml)
[![Pypi](https://img.shields.io/pypi/v/ximu3csv.svg)](https://pypi.org/project/ximu3csv/)
[![License](https://img.shields.io/badge/License-MIT-blue.svg)](https://opensource.org/licenses/MIT)

# x-IMU3-CSV

Convert x-IMU3 `.ximu3` recordings into CSV files.

## Setup

1. Install [Python 3](https://www.python.org/downloads/). On the first screen of the installer, tick **Add python.exe to PATH**.
2. Download this repository: click **Code** > **Download ZIP** on GitHub, then extract it. Or run `git clone https://github.com/xioTechnologies/x-IMU3-CSV.git`.
3. Open a terminal in the extracted `x-IMU3-CSV` folder.
4. Install the required packages:

   ```
   pip install -r requirements.txt
   ```

## Usage

### Graphical converter

1. Run the converter with no arguments:

   ```
   python convert_ximu3_to_csv.py
   ```

2. Drag `.ximu3` files into the window, or click **Browse files…**.
3. Choose an output folder if the default is not wanted.
4. Click **Convert**.

### Command line

Convert one or more files:

```
python convert_ximu3_to_csv.py "path\to\recording.ximu3"
```

Options:

- `-d`, `--destination` – folder to write the output to.
- `-n`, `--name` – name of the output folder (single file only).

## Python package

To use the library in your own scripts:

1. Install it:

   ```
   pip install ximu3csv
   ```

2. Read a recording:

   ```python
   import ximu3csv

   device = ximu3csv.read()[0]
   print(device.serial_number)
   ```

See [Examples/example.py](Examples/example.py) for more.

## License

MIT. See [LICENSE.md](LICENSE.md).
