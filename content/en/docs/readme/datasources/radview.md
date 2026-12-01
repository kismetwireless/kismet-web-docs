---
title: "Radiation: Radview"
description: ""
lead: ""
date: 2024-04-21T23:45:03-04:00
lastmod: 2024-04-21T23:45:03-04:00
images: []
menu:
  docs:
    parent: ""
    identifier: "radview-17b0517b64f49ad2baf8d3a0575547fb"
weight: 999
toc: true
---

Added: `2024-04`

Kismet can collect environmental radiation data for display and logging from the [Radview](https://www.radviewdetection.com/) Geiger counter, when coupled with an Arduino or similar microcontroller running the appropriate firmware.

The Radview is capable of reporting counts-per-second (CPS) and an energy spectrogram, however there are some significant limitations.

As of 2024-04, the Radview team has not released calibration data for the sensor used.  The Radview reports counts-per-second, but without calibration data for the sensors used, this can not be converted to dosage rates (sieverts or other).

While the Radview reports energy levels as a spectrogram, the sensor is not calibrated, and no universal calibration data exists.  As such, the spectrum data is likely not scaled correctly and can not be relied on.

## !! WARNING !!!

Kismet interfaces with environmental sensors, including Geiger Counter / Radiation detection devices because they are interesting.  **NEVER** rely on the radiation exposure data presented by Kismet for personal safety!

**Always** consult the documentation for your Geiger counter.  Different Geiger counter hardware is sensitive to different energy levels of radiation.

The location of your detector, the type of detection hardware, and the speed at which you are travelling can all impact

## Compiling Radview support

Radview support is built automatically in Kismet releases after `2024-04` git code.  Kismet interfaces with the Radview via a serial connection on an Arduino or similar device.

## Radview sources

The Radview device is identified as `radview-#`; Additionally, Radview devices *must* include the `device` option with the serial port interface of the Arduino.

```bash
kismet -c radview-0:name=radview,device=/dev/ttyUSB0
```

## Supported hardware

The Radview source requires the Radview Geiger counter hardware, connected via a microcontroller running the appropriate firmware.

Example firmware for an Arduino style microcontroller is in [in the Kismet git repository](https://github.com/kismetwireless/kismet/blob/master/capture_serial_radview/radview-json.ino).  When selecting a microcontroller, *be sure that it supports 5v I/O*. A 3 volt microcontroller will not work with the Radview!

## Radview source parameters

### Naming and description options

All data sources accept the [common naming and description](/docs/readme/datasources/datasources/#naming-and-describing-datasources) options.

### Device selection

{{<configopt device "/path/to/serial/device">}}
The Arduino appears as a serial device on the system.

You *must* provide the path to the serial device associated with the Radview.

`device=` must name a serial port; files, FIFOs, block devices, and other kinds of device are refused.  When the capture tool is installed suid-root, it opens only serial ports with hardware behind them (USB or built-in serial ports, not consoles or pseudo-terminals) or ports the running user can open themselves, and drops to the user's ids once the port is open.  On macOS and BSD, a suid-root capture tool opens only ports the running user can open.
{{</configopt>}}

{{<configopt baudrate "baudrate">}}
Baudrate of the serial interface; by default `1000000`.  This should only be changed if the firmware running on the Arduino is changed.

The rate must be one of 9600, 19200, 38400, 57600, 115200, 230400, 460800, 500000, 576000, 921600, 1000000, 1152000, 1500000, 2000000, 2500000, 3000000, 3500000, or 4000000.  After 2026-10-R1, any other value is refused when the source opens; spaces around the value are allowed.
{{</configopt>}}

## Viewing

Realtime radiation data can be viewed in the Web UI in the `Radiation` panel, or enabled in the top status bar via the `Settings` panel.

## Logging

Radiation data is logged in the [kismetdb](/docs/readme/logging/kismetdb/) log as JSON records in the `snapshots` and `data` tables.  Once development is complete, it will be logged in [pcapng](/docs/readme/logging/pcap/) as a custom packet block.
