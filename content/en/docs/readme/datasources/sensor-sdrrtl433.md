---
title: "Sensor - SDR rtl_433"
description: ""
lead: ""
date: 2022-09-14T14:50:01-04:00
lastmod: 2022-09-14T14:50:01-04:00
images: []
menu:
  docs:
    parent: ""
    identifier: "sensor-sdrrtl433-3c9909a3ec38c13e79184085b5e4ced2"
weight: 600
toc: true
---

Kismet can leverage the cheap [rtl-sdr](https://www.rtl-sdr.com) software defined radio and the amazing [rtl_433](https://github.com/merbanan/rtl_433) tool to collect information about RF sensors, weather stations, tire pressure monitors, switches, humidity, power meters, gas meters, water meters, lightning detectors, and more.

The SDR RTL_433 source can autodetect rtl-sdr devices automatically, and can be manually specified with `type=rtl433`:
```
source=rtl433-0:type=rtl433
```

## Required software 

The Kismet SDR RTL_433 source is a small C capture tool (after 2026-10-R1 the older Python version is removed).  

After 2026-10-R1, the `rtl_433` decoders (rtl_433 version 25.12) are built into the capture tool, which reads the RTL-SDR directly and decodes the signals itself.  The separate `rtl_433` program is no longer needed or used, and doesn't need to be installed; only `librtlsdr` is required.

Before then, the capture tool ran the `rtl_433` program and collected its JSON output, so `rtl_433` had to be installed (on some distributions as the `rtl-433` package).

The decoded records are the same JSON `rtl_433` prints with `-F json -M level`, except that records with control characters, invalid UTF-8, or NaN or infinite numbers, which `rtl_433` printed as invalid JSON, are escaped, replaced, or null.  The `rtl_433.conf` file is not read.  Warnings and errors from the decoders are shown as Kismet messages.

After 2026-10-R1, the capture helper is no longer installed suid-root; it runs as the user who launched Kismet, so that user needs permission to use the RTL-SDR USB device.  The `kismet-capture-rtl433-v2` package installs a udev rule which gives the `kismet` group access; otherwise, use the udev rules installed with `librtlsdr` or `rtl-sdr`, and membership in the group they name, such as `plugdev`.

### Privileges

After 2026-10-R1, the capture tool needs no privileges once the RTL-SDR is open, and gives them up:

* Run as root (for instance as a remote capture), it becomes the `nobody` user after opening the device.
* Installed setuid, it drops back to the user who ran it.

Running as root, it needs both the `CAP_SETUID` and `CAP_SETGID` capabilities to become `nobody`.  Without them (such as a container started with `--cap-drop=ALL`, or a user namespace which doesn't map `nobody`), the source refuses to open rather than run the decoders as root; run the capture tool as a user with access to the RTL-SDR instead.

Since the privileges are gone after the first open, each capture tool opens one device; when the source is reopened, Kismet starts a new capture tool, and a remote capture starts a new one when it reconnects.

## Supported hardware

Kismet requires a RTL-SDR USB device.  

The RTL-SDR is a repurposed digital TV tuner which functions as an extremely cheap SDR, or software defined radio. 

It is not possible to use Bluetooth or Wi-Fi devices to capture this data; a SDR is required for tuning to the proper frequencies and capturing raw radio sample data.

## SDR RTL_433 interfaces

Kismet identifies rtl433 hardware by either the serial number (if any) or by the radio position; for example:

The first rtl433 radio in the system:

```
source=rtl433-0
```

A specific rtl433 radio (if serial numbers are available):

```
source=rtl433-<serial>
```

`rtl433-<something>` is matched against the serial numbers first, and then used as a position.  After 2026-10-R1, `rtl433-sn-<serial>` matches only the serial number, and never falls back to a position:

```
source=rtl433-sn-<serial>
```

Use the `rtl433-sn-` form when more than one RTL-SDR is attached, and for remote captures, which reconnect and reopen the source after an error unless started with `--disable-retry`.  When a dongle is unplugged the positions of the others move, so a position can name a different radio after a reopen.

Not all rtl433 hardware populates the serial number field, and some hardware ships with a default serial number of `0`.

Serial numbers can be found using the standard rtlsdr tools, like rtl_test:

```
$ rtl_test 
Found 4 device(s):
  0:  NooElec, NESDR Nano 3, SN: 00000101
  1:  NooElec, NESDR Nano 3, SN: 00000102
  2:  NooElec, NESDR Nano 3, SN: 00000103
  3:  NooElec, NESDR Nano 3, SN: 00000104
```

### Multiple RTL-SDR devices 

Every datasource in Kismet must have a unique identifier, the source UUID. Kismet calculates this using the serial number of the RTL-SDR device.

Not all RTL-SDR hardware supplies a valid serial number; often devices will report a serial number of “00000000”. This will not cause any problems for Kismet if it is the only RTL-SDR device, however when using multiple RTL-SDR radios either locally or via remote capture, each one must have a unique ID.

A unique ID can be set using the `rtl_eeprom` tool to assign a proper serial number, or by using the `uuid=...` parameter on the Kismet source definition. A unique UUID can be generated with the genuuid tool on most systems.

### Capturing different frequencies 

While the `rtl_433` decoders were created to capture on 433MHz initially, they can decode devices on other frequencies as well.  A common alternate frequency for sensors, meters, etc is 915MHz. 

A SDR RTL_433 source in Kismet can be configured to other frequencies with the `channel` parameter.  To listen to 915MHz, for instance:

```
source=rtl433-4:name=foo,channel=915MHz
```

### Signal levels

When `rtl_433` reports signal levels (`-M level`), Kismet uses the `rssi` and `noise` values as the device signal.  These are levels in dB relative to the full scale of the radio (dBFS), not dBm, and Kismet shows them as an RSSI-type signal.  Without `-M level` the devices have no signal.

After 2026-10-R1, the built-in decoders always report signal levels.

### Replaying a kismetdb

The rtl_433 data is logged to the kismetdb log.  After 2026-10-R1, replaying that log with the [kismetdb source](/docs/readme/datasources/kismetdb/) creates the sensor and meter devices again, as live rtl_433 data does.

## SDR RTL_433 source parameters

### Naming and description options

All data sources accept the [common naming and description](/docs/readme/datasources/datasources/#naming-and-describing-datasources) options.

### Channel control options 

* channel={xyz}

{{<configopt channel "frequency">}}
Manually set the frequency; by default rtl433 tunes to 433.920MHz.

Frequency can be in MHz:

```
source=rtl433-0:channel=433.92MHz
```

or KHz:

```
source=rtl433-0:channel=868300KHz
```

or raw hz:

```
source=rtl433-0:channel=915000000
```

After 2026-10-R1, the frequency is used exactly as given, between 1MHz and 2200MHz.  The unit can be in any case (`MHz`, `mhz`, `KHz`, `Hz`), and spaces are allowed around the value and before the unit (`433.92 MHz`).  Anything else, such as a negative or unknown unit, fails the open.  `frequency=` is accepted as another name for `channel=`.
{{</configopt>}}

### Radio control options

{{<configopt ppm_error error_value>}}
Set the frequency error correction for your radio, in parts per million, as the `-p` option to `rtl_433` does.  After 2026-10-R1, this must be a whole number from -1000 to 1000, and `ppm=` is accepted as another name.
{{</configopt>}}


{{<configopt gain "auto" gain_value>}}
Set the gain, as the `-g` option to `rtl_433` does.  `auto` (the default) uses automatic gain; as in `rtl_433`, `gain=0` also means automatic gain.  Otherwise, the gain is in dB from 0.1 to 60, with at most one decimal, such as `gain=40` or `gain=28.6`.
{{</configopt>}}

### Decoder options

{{<configopt protocols "list">}}
*Added after 2026-10-R1*

Choose which `rtl_433` decoders run, by number, as the `-R` option to `rtl_433` takes them.  By default, the `rtl_433` default set of decoders runs.

A list of decoders runs only those:

```
source=rtl433-0:protocols="19,40"
```

A list of negative numbers runs the default set without those decoders:

```
source=rtl433-0:protocols="-55"
```

A list can't mix the two forms, and can't name a decoder twice.  A list with more than one decoder must be in quotes, since commas also separate source options; without the quotes, everything after the first comma is dropped, so `protocols=19,40` runs only decoder 19.

Decoders which are off by default can be listed; decoders which `rtl_433` marks as disabled or hidden can't.
{{</configopt>}}

### Fixed settings

The sample rate is fixed at 1024k samples per second.  Nothing else from a source definition reaches the decoders: the `rtl_433` output, file, and config options are not available.

