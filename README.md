[![Tags](https://img.shields.io/github/v/tag/xioTechnologies/x-IMU3-CSV.svg)](https://github.com/xioTechnologies/x-IMU3-CSV/tags/)
[![Build](https://img.shields.io/github/actions/workflow/status/xioTechnologies/x-IMU3-CSV/main.yml?branch=main)](https://github.com/xioTechnologies/x-IMU3-CSV/actions/workflows/main.yml)
[![License](https://img.shields.io/badge/License-MIT-blue.svg)](https://opensource.org/licenses/MIT)

# x-IMU3-CSV

This repository provides a graphical converter that turns x-IMU3 `.ximu3` recordings into CSV files.

> **Fork notice:** This repository is a fork of [xioTechnologies/x-IMU3-CSV](https://github.com/xioTechnologies/x-IMU3-CSV), originally created by [x-IMU3 / X-IO Technologies](https://github.com/xioTechnologies). All credit for the original design and code goes to the original authors. The fork is maintained at [JamesH-Scion/x-IMU3-CSV](https://github.com/JamesH-Scion/x-IMU3-CSV). The badges above refer to the original project.

## Contents

- [Requirements](#requirements)
- [Installation](#installation)
- [Converting recordings](#converting-recordings)
  - [Graphical converter](#graphical-converter)
  - [Output layout](#output-layout)
- [License](#license)

## Requirements

- [Python 3.12](https://www.python.org/downloads/) or newer.
- The converter requires the official [`ximu3`](https://pypi.org/project/ximu3/) package.
- Drag and drop in the graphical converter requires [`tkinterdnd2`](https://pypi.org/project/tkinterdnd2/). Without it, **Browse files…** still works.

## Installation

### Converter

1. Install [Python 3](https://www.python.org/downloads/). On the first screen of the Windows installer, tick **Add python.exe to PATH**.
2. Download this repository: click **Code** > **Download ZIP** on GitHub and extract it, or run `git clone https://github.com/JamesH-Scion/x-IMU3-CSV.git`.
3. Open a terminal in the `x-IMU3-CSV` folder and install the dependencies:

   ```
   pip install -r requirements.txt
   ```

## Converting recordings

### Graphical converter

1. Open the converter:

   ```
   python convert_ximu3_to_csv.py
   ```

2. Drag `.ximu3` files or folders into the window, or click **Browse files…**. Folders are searched for `.ximu3` files.
3. Optionally click **Change…** to choose an output folder. The default is your Downloads folder.
4. Click **Convert**. Files are converted to a temporary location first and then moved to the output folder, which keeps conversion fast when the destination is a network or external drive.
5. When finished, click **Open folder** to view the output.

## Output layout

Each converted recording is written to a folder containing one subfolder per connected device. Each subfolder contains one CSV file per data message, such as `Inertial.csv` or `Quaternion.csv`.

## License

MIT. See [LICENSE.md](LICENSE.md).
