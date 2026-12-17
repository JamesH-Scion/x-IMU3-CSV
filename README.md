[![Tags](https://img.shields.io/github/v/tag/xioTechnologies/x-IMU3-CSV.svg)](https://github.com/xioTechnologies/x-IMU3-CSV/tags/)
[![Build](https://img.shields.io/github/actions/workflow/status/xioTechnologies/x-IMU3-CSV/main.yml?branch=main)](https://github.com/xioTechnologies/x-IMU3-CSV/actions/workflows/main.yml)
[![Pypi](https://img.shields.io/pypi/v/ximu3csv.svg)](https://pypi.org/project/ximu3csv/)
[![Python](https://img.shields.io/python/required-version-toml?tomlFilePath=https://raw.githubusercontent.com/xioTechnologies/x-IMU3-CSV/main/pyproject.toml)](https://pypi.org/project/ximu3csv/)
[![License](https://img.shields.io/badge/License-MIT-blue.svg)](https://opensource.org/licenses/MIT)

# x-IMU3-CSV

Tools for converting x-IMU3 `.ximu3` recordings into CSV files, and for reading and post-processing the converted data in Python.

This repository provides two things:

- **A converter**, with a graphical window and a command line, that turns `.ximu3` files into CSV files.
- **The `ximu3csv` Python package**, which reads converted data into NumPy arrays and provides common post-processing steps such as syncing, resampling, and orientation calculations.

> **Fork notice:** This repository is a fork of [xioTechnologies/x-IMU3-CSV](https://github.com/xioTechnologies/x-IMU3-CSV), originally created by [x-IMU3 / X-IO Technologies](https://github.com/xioTechnologies). All credit for the original design and code goes to the original authors. The fork is maintained at [JamesH-Scion/x-IMU3-CSV](https://github.com/JamesH-Scion/x-IMU3-CSV). The badges above and the `ximu3csv` PyPI package refer to the original project.

## Contents

- [Requirements](#requirements)
- [Installation](#installation)
- [Converting recordings](#converting-recordings)
  - [Graphical converter](#graphical-converter)
  - [Command line](#command-line)
  - [Output layout](#output-layout)
- [Python package](#python-package)
  - [Reading data](#reading-data)
  - [Selecting data messages](#selecting-data-messages)
  - [Accessing data](#accessing-data)
  - [Post-processing](#post-processing)
- [License](#license)

## Requirements

- [Python 3.12](https://www.python.org/downloads/) or newer.
- The converter requires the official [`ximu3`](https://pypi.org/project/ximu3/) package.
- The Python package requires [NumPy](https://pypi.org/project/numpy/) and [SciPy](https://pypi.org/project/scipy/), which are installed automatically.
- Drag and drop in the graphical converter requires [`tkinterdnd2`](https://pypi.org/project/tkinterdnd2/). Without it, **Browse files…** still works.

## Installation

### Converter

1. Install [Python 3](https://www.python.org/downloads/). On the first screen of the Windows installer, tick **Add python.exe to PATH**.
2. Download this repository: click **Code** > **Download ZIP** on GitHub and extract it, or run `git clone https://github.com/JamesH-Scion/x-IMU3-CSV.git`.
3. Open a terminal in the `x-IMU3-CSV` folder and install the dependencies:

   ```
   pip install -r requirements.txt
   ```

### Python package

Install directly from this fork:

```
pip install git+https://github.com/JamesH-Scion/x-IMU3-CSV.git
```

Or, from a cloned copy of this repository, run `pip install .` in the `x-IMU3-CSV` folder.

To install the original release from PyPI instead, run `pip install ximu3csv`.

## Converting recordings

### Graphical converter

1. Run the converter with no arguments:

   ```
   python convert_ximu3_to_csv.py
   ```

2. Drag `.ximu3` files or folders into the window, or click **Browse files…**. Folders are searched for `.ximu3` files.
3. Optionally click **Change…** to choose an output folder. The default is your Downloads folder.
4. Click **Convert**. Files are converted to a temporary location first and then moved to the output folder, which keeps conversion fast when the destination is a network or external drive.
5. When finished, click **Open folder** to view the output.

### Command line

```
python convert_ximu3_to_csv.py [-d DESTINATION] [-n NAME] [files ...]
```

Convert one file. The output is written next to the input file:

```
python convert_ximu3_to_csv.py "path\to\recording.ximu3"
```

Convert several files into a chosen folder. Each output folder is named after its input file:

```
python convert_ximu3_to_csv.py -d "path\to\output" "first.ximu3" "second.ximu3"
```

| Option | Description |
| --- | --- |
| `files` | One or more `.ximu3` files. Omit to open the graphical converter. |
| `-d`, `--destination` | Folder to write output to. Defaults to the input file's folder for a single file, otherwise the current folder. |
| `-n`, `--name` | Name of the output folder. Defaults to the input file name. Only valid with a single file. |

### Output layout

Each converted recording is written to a folder containing one subfolder per connected device. Each subfolder contains one CSV file per data message, such as `Inertial.csv` or `Quaternion.csv`. The folder is the input for the Python package's `read()` function.

## Python package

### Reading data

Pass the converted recording folder to `read()`. It returns a `LoggedData` object containing one `Connection` per device:

```python
import ximu3csv

logged_data = ximu3csv.read("path/to/recording")

print(logged_data.name, logged_data.time)
print(len(logged_data), "connection(s)")

device = logged_data[0]
print(device.serial_number, device.device_name, device.model)
```

Connections can be accessed by index, by slice, or by key. A key matches the connection's directory name, config, serial number, device name, or model, in that order:

```python
device = logged_data["12345678"]
first_two = logged_data[0:2]
```

### Selecting data messages

Pass a `DataMessageFlag` to read only the data messages you need. Messages that are not read are empty, which avoids loading unnecessary files:

```python
from ximu3csv import DataMessageFlag

logged_data = ximu3csv.read(
    "path/to/recording",
    DataMessageFlag.INERTIAL | DataMessageFlag.QUATERNION,
)
```

Available flags are `INERTIAL`, `MAGNETOMETER`, `HIGH_G_ACCELEROMETER`, `QUATERNION`, `ROTATION_MATRIX`, `EULER_ANGLES`, `LINEAR_ACCELERATION`, `EARTH_ACCELERATION`, `AHRS_STATUS`, `SERIAL_ACCESSORY`, `SYNC`, `LTC`, `TEMPERATURE`, `BATTERY`, `RSSI`, `BUTTON`, `NOTIFICATION`, `ERROR`, and `ALL` (the default).

### Accessing data

Each data message is an attribute of a connection, named after its CSV file. For example, `Inertial.csv` is available as `device.inertial`. Properties return NumPy arrays:

```python
inertial = device.inertial

time = inertial.seconds                  # timestamps converted from microseconds to seconds
gyro = inertial.gyroscope_xyz            # shape (n, 3)
accel_x = inertial.accelerometer_x

quaternion = device.quaternion.wxyz
euler_roll = device.euler_angles.roll
```

Check `is_empty` before using a data message that may not have been read or recorded:

```python
if not device.magnetometer.is_empty:
    mag = device.magnetometer.xyz
```

`LoggedData.first_timestamp` and `last_timestamp` give the time range across all connections.

### Post-processing

Post-processing methods on `LoggedData` return a new `LoggedData`, so they can be chained. The original object is not changed:

```python
from ximu3csv import EdgePolarity

logged_data = (
    ximu3csv.read("path/to/recording")
    .sync_start(EdgePolarity.RISING, index=0)  # discard data before the first rising sync edge
    .zero_timestamps()
    .resample(sample_rate=100)
    .create_quaternion()
    .create_linear_acceleration(z_up=True)
)
```

| Method | Description |
| --- | --- |
| `truncate(before, after)` | Keep data between two timestamps, in the same units as `timestamp` (microseconds). Either may be `None`. |
| `sync_start(polarity, index)` / `sync_end(polarity, index)` | Truncate at a sync edge. `EdgePolarity.RISING` or `EdgePolarity.FALLING`. |
| `offset_timestamps(offset)` | Add an offset, in microseconds, to all timestamps. |
| `zero_timestamps()` | Shift timestamps so the first timestamp is zero. |
| `resample(sample_rate)` | Resample continuous data to a fixed sample rate in Hz. |
| `set_heading(heading, timestamp)` | Set the heading in degrees from a timestamp onward, or from the start if `None`. Call before `create_earth_acceleration()`, which is not affected. |
| `zero_heading(timestamp)` | Set the heading to zero from a timestamp onward, or from the start if `None`. |
| `create_quaternion()` | Create quaternion data from the orientation messages. |
| `create_rotation_matrix()` | Create rotation matrix data from the orientation messages. |
| `create_euler_angles()` | Create Euler angle data from the orientation messages. |
| `create_linear_acceleration(z_up)` | Create linear acceleration, with gravity removed. |
| `create_earth_acceleration(z_up)` | Create acceleration in the earth frame, with gravity removed. |

See the docstrings in [ximu3csv/logged_data.py](ximu3csv/logged_data.py) for full parameter details.

## License

MIT. See [LICENSE.md](LICENSE.md).
