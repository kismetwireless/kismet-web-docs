---
title: "Datasources"
description: ""
lead: ""
date: 2022-08-26T12:04:12-04:00
lastmod: 2022-08-26T12:04:12-04:00
images: []
menu:
  docs:
    parent: ""
    identifier: "datasources-1d6c1e2d59efe56eba6640569a3d8f9b"
weight: 10
toc: true
---

Kismet captures data from "data sources".  The captured data is typically raw packets, but can also be JSON information or other device records.

## Configuring sources 

Sources are added to Kismet via the Web UI (Menu->Datasources), via the Kismet config file, or on the command line when starting Kismet.

Most datasources can be detected automatically, however some must be manually added because the hardware can't be identified.

Sources have any number of options:  per-source tweaks for how that specific source will be configured.

### Source definitions 

Sources are always defined as:

```
[capture]:option1=value1,option2=value2
```

For instance, to define a source that captures from the wlan0 Wi-Fi card with the name `Wifi0`:

```
source=wlan0:name=Wifi0
```

If there are no options, only the capture name is needed:

```
source=wlan0 
```

A value which contains commas, such as a list of channels, must be quoted, or everything after the first comma is lost:

```
source=wlan0:name=Wifi0,channels="1,6,11"
```

After 2026-10-R1, Kismet warns when a definition loses values to an unquoted comma, and names what was dropped.  It also warns about an option name with spaces around it (`name = Wifi0`): that option is not set until the spaces are removed.  Secret values stay hidden in these warnings and in the definition Kismet shows, including a `user:pass@host` cut by an unquoted comma.  GPS definitions get the same warnings.

After 2026-10-R1, a source can also be written one option per line, as a [group](/docs/readme/configuring/configfiles/#grouped-definitions) named by a label, under the new name of the option, `kismet.source`.  A label on its own line is the interface:

```
kismet.source.wlan0
kismet.source.wlan0.name=Wifi0
kismet.source.wlan0.channels=1,6,11
```

which is the same as `kismet.source=wlan0:name=Wifi0,channels="1,6,11"` (`source=` is the older name of `kismet.source=`).  For an interface which can't be a label, give it as the value; the label is then also the source name, unless the group sets `name=`:

```
kismet.source.uplink=eth0.100
kismet.source.uplink.type=wired
```

### Launching Kismet with a source on the command line

Sources are added with the `-c` option on the command line when launching Kismet.  This takes priority over any other configuration - if any source is provided on the command line, *only* the sources listed on the command line are used!

```bash
kismet -c wlan0:name=Wifi0
```

Multiple `-c` options can be passed for multiple datasources:

```bash
kismet -c wlan0:name=Wifi0 -c wlan1:name=Wifi1
```

The shell removes double quotes, so put single quotes around a definition with a quoted list:

```bash
kismet -c 'wlan0:name=Wifi0,channels="1,6,11"'
```

### Configuring datasources in kismet_site.conf

Sources can be permanently added to the `kismet_site.conf` [override config file](/docs/readme/configuring/configfiles/#customizing-configs-with-kismet_siteconf).  You can add multiple datasources with multiple `source=` lines:

```
source=wlan0:name=Wifi0 
source=wlan1:name=Wifi1
```

## Naming and describing datasources 

A datasource is by default named after the interface: `source=wlan0` will create a datasource named `wlan0`.

You can provide an arbitrary name to help identify the source; this name is shown in the web UI and recorded in the database.

Naming sources is particularly useful when recording from multiple systems or using [remote capture](/docs/readme/remotecap/remotecap/) where there may be multiple systems connected to one Kismet server which all have `wlan0`.

You can also annotate a source with information about the antenna and amplifiers; this is logged in the kismetdb log and can be used by other tools.

Source description options:

{{<configopt name custom_name>}}
Give the source a human-readable name.  This name shows up in the web UI and the Kismet log files.  This can be extremely useful when running remote capture where multiple sensors might all have `wlan0`, or simply to give interfaces a more descriptive name.

```
source=wlan0:name=foobar_some_sensor
```
{{</configopt>}}


{{<configopt info_antenna_type antenna_type>}}
Give the source a human-readable antenna type.  This type shows up in the logs.

```
source=wlan0:name=foobar,info_antenna_type=omni
```
{{</configopt>}}


{{<configopt info_antenna_gain value_in_db>}}
Antenna gain in dB.  This gain is saved in the Kismet logs that describe the datasources.

```
source=wlan0:name=foobar,info_antenna_type=omni,info_antenna_gain=5.5
```
{{</configopt>}}


{{<configopt info_antenna_orientation antenna_orientation_in_degrees>}}
Antenna orientation, in degrees.  This is useful for a fixed antenna deployment where different sources have physical coverage areas.

```
source=wlan0:name=foobar,info_antenna_orientation=180
```
{{</configopt>}}


{{<configopt info_antenna_beamwidth width_in_degrees>}}
Antenna beamwidth in degrees.  This is useful for annotating sources with fixed antennas with specific beamwidths, like sector antennas.

```
source=wlan0:info_antenna_type=sector,info_antenna_beamwidth=30
```
{{</configopt>}}


{{<configopt info_amp_type amplifier_type>}}
Arbitrary human-readable type of amplifier, if one is present, this is added to the logs for the datasource.

```
source=wlan0:info_amp_type=custom_duplex
```
{{</configopt>}}


{{<configopt info_amp_gain amplifier_gain_in_db>}}
Amplifier gain, if any, in dB.  This is added to the logs for the datasource.

```
source=wlan0:info_amp_type=custom_duplex,info_amp_gain=20
```
{{</configopt>}}

## Setting source type 

Nearly all sources in Kismet will autodetect the type.  You can manually set the type for the datasource by using the `type=...` source option.  The official type name for each datasource is in the documentation for the sources.

There are few situations where you will need to manually specify the type:

1. A datasource which does not auto-detect 

    These will be clearly marked in the documentation for each data source.

2. A datasource which may not be present when Kismet is started, that you would like Kismet to automatically enable when it becomes available 

    Kismet will not attempt to re-open a datasource which couldn't be found on startup, to prevent eternally spamming the console with open errors.  You can force Kismet to keep trying to re-open the source by passing a type, which forces Kismet to view the source as a known source in an error state.  For instance:

    `source=wlan0:type=linuxwifi`

## Listing available sources

`kismet_list_sources` shows what the web UI's *Data Sources* window lists as available
interfaces, without a running server.  It starts every installed capture tool that can list
devices, the same way the server does, asks each one which devices it can open, and prints the
answers:

```
$ kismet_list_sources
linuxwifi  Capture from Linux Wi-Fi devices using ... (kismet_cap_linux_wifi 2026-12-R1)
    wlan0  hardware: mt7921u  source: wlan0:type=linuxwifi
rtl433  rtl_433 USB SDR (kismet_cap_sdr_rtl433 2026-12-R1)
    rtl433-0  hardware: Generic RTL2832U OEM  source: rtl433-0:type=rtl433
No devices: usbwifi, ubertooth
Not installed: 6 type(s) (-v to show)
Problems:
  ticc2540: did not answer within 10 s
```

The `source:` text is what to give Kismet to open that device (`kismet -c wlan0:type=linuxwifi`,
or a `source=` line in `kismet_site.conf`); it is what the window's *Enable source* button uses.

Options:

| Option | Meaning |
|---|---|
| `--helper-path DIR` | Where the capture tools are; repeatable, searched in order.  Default: the directory Kismet installed its binaries in, like the server's `helper_binary_path`. |
| `--timeout S` | Seconds to wait for the answers, 1 to 300; default 10, like `datasource_list_timeout`. |
| `--type TYPE` | Only list this source type (repeatable). |
| `--exclude-type TYPE` | Skip this source type (repeatable), like `mask_datasource_type`. |
| `--exclude-interface IFACE` | Leave out this interface (repeatable), like `mask_datasource_interface`. |
| `--json` | Print the same JSON array as `/datasource/list_interfaces.json` on stdout; status goes to stderr. |
| `-v`, `--verbose` | Show every capture tool's status, its messages and its output. |

The JSON has one object per interface with the same keys as the server's list:
`kismet.datasource.probed.interface`, `.capture_interface`, `.options_vec`, `.hardware`,
`.datasource_version`, `.in_use_uuid` (always all zeros: without a server nothing is in use),
`.hw_key` and `kismet.datasource.type_driver`, which carries only
`kismet.datasource.driver.type` and `kismet.datasource.driver.description` (the server's record
has more fields).

Rows with the same non-empty `hw_key` are one radio listed by several source types, such as a USB
Wi-Fi adapter listed by both `linuxwifi` and `usbwifi`.  The key is made with a secret chosen each
time `kismet_list_sources` runs, so keys only match within one run's output; they can't be
compared with the server's keys or with another run's.

Exit status: 0 when every capture tool answered (whether or not it found devices), 2 when one or
more failed or timed out, 1 for a usage or setup error, 130 when interrupted.

Notes:

* Only the source types built into Kismet are listed; plugin source types are not.
* Capture tools speaking only the old v2 (protobuf) protocol are reported as `legacy_v2`; a
  server built with protobuf support still lists them.
* Listing is not passive for every type: the cellular capture tools open serial ports and send
  AT commands, as opening the Data Sources window does.  Running the tool while Kismet is
  capturing is the same as refreshing that window.
* The capture tools run as the user running `kismet_list_sources`, with whatever their own
  install gives them (setuid or file capabilities), so the answer is what the server, run as that
  user, would see.  Capture tools in a build tree have no file capabilities and may see fewer
  devices; point `--helper-path` at the installed ones.  In a build tree each capture tool is in
  its own `capture_*` directory, so `--helper-path .` finds none of them; to test build-tree
  tools, give one `--helper-path` per `capture_*` directory.
* Run as root (sudo), a capture tool whose file, or any directory above it, is not owned by root
  or is writable by its group or others is not run, and is reported as `unsafe_path`.
* For a remote capture sensor, run it on the sensor.  To see a running server's list, fetch
  `/datasource/list_interfaces.json` from it.

## Setting source IDs

Typically Kismet generates a UUID based on attributes of the source - the interface MAC address if the datasource is linked to a physical interface, the device's position in the USB bus, or some other consistent identifier.

To override the UUID generation, the `uuid=...` parameter can be set:

```
source=wlan0:name=foo,uuid=AAAAAAAA-BBBB-CCCC-DDDD-EEEEEEEEEEEE
```

If you are assigning custom UUIDs, you **must ensure** that every UUID is **unique**.  Each data source **must have** its own unique identifier.  After 2026-10-R1, a source whose UUID is already in use isn't opened, and adding one through the REST API returns an error.

You can generate a UUID using the `uuidgen` tool.

Most datasource types do not need a custom UUID set, the most notable exception being some SDR-based **remote** sources, where multiple SDR devices can have the same serial number and same position on the USB bus on different capture devices.  Check the documentation for the sources you use for information about UUID conflicts.

## Attaching a "meta" GPS

*Added in Kismet-2022-01-R3*

Sometimes, you might want to connect a specific source to a different GPS, for instance when using [remote capture](/docs/readme/remotecap/remotecap/).  A "meta-gps" device reports location to Kismet and is attached to a specific datasource, but obtains location data from the REST API.

To set a meta GPS, use the `metagps` parameter:

```
source=wlan0:name=foo,metagps=foobar
```

More likely, you will use this as part of [remote capture](/docs/readme/remotecap/remotecap/):

```bash
$ kismet_cap_linux_wifi --connect *host* --source wlan0:name=remote1,metagps=remote1
```

You will then need to use an additional tool to populate the GPS, using the [metagps api](/docs/api/gps/#meta-gps).

Multiple datasources can use the same meta GPS, or have independent meta GPS devices (or use the system-wide GPS if no metagps is specified).

After 2026-10-R1, a meta GPS is always data-only: it stamps packets from the sources that name it, and never becomes Kismet's own location or stamps other sources, even with `dataonly=false`.

After 2026-10-R1, a `metagps=` name which creates a new meta GPS may only use letters, digits, `-`, `_` and `.`, and be at most 64 characters long.  A name of a GPS which already exists can be used as it is.  A local, remote, or MQTT source naming a new meta GPS any other way is refused, and its error says why: `metagps= is not a usable GPS name (letters, digits, '-', '_' and '.', at most 64)`.

After 2026-10-R1, a meta GPS which can't be created (for example because another GPS already uses its UUID) refuses the source, and its error gives the reason, instead of running the source without a GPS.

## Datasource errors 

Kismet will attempt to re-open any datasource which has gone into error state.

After 2026-10-R1, a list, probe, or open which waits for the first reply of a capture tool fails after 15 seconds instead of hanging, and is retried like any other error.  A source which fails before it reports its UUID is listed under a provisional UUID until it does, so failed sources no longer collide in the list.

After 2026-10-R1, an error a capture tool reports is logged, at most a few times a minute for each source, instead of being dropped.  If the capture tool then closes within 10 seconds, its message comes first in the source's error, followed by how the connection ended: for instance `failed to open device (IPC connection closed)` instead of only `IPC connection closed`.  A reported error doesn't close the source by itself; some capture tools report errors they recover from, such as a channel they couldn't tune, and those can show up in the reason when the tool exits soon after.

After 2026-10-R1, a local capture tool which reports an error and exits at once is no longer reported as a bare exit: Kismet reads the error first.  A tool which exits without giving a reason shows how it ended, such as `Process exited with status 1` or `Process killed by signal 11 (Segmentation fault)`.

After 2026-10-R1, when a remote capture takes over a source, late errors from its previous connection no longer fail or close the source, and a late open answer from the previous connection is ignored.

After 2026-10-R1, Kismet notices a local capture tool exiting as soon as it happens.  A capture tool whose source is closed gets 2 seconds to release its device and exit: Kismet closes its connection, sends `SIGTERM` after 1.5 seconds, and `SIGKILL` at 2 seconds if it is still running.  When Kismet exits it waits for its capture tools the same way, so none are left running; list and probe requests still in progress at exit are cancelled at once.

After 2026-10-R1, a local source which is closed and re-opened at once waits for its previous capture tool to exit, up to about 2.5 seconds, before starting the new one, so the open no longer fails because the device is still busy.  If a remote capture takes over the source meanwhile, the waiting open is answered at once.


### Default options

When no options are provided for a data source, the defaults are controlled by settings in kismet.conf; these defaults are applied to all new datasources:

{{<configopt channel_hop true false>}}
Universally enable or disable channel hopping.

A radio can typically only tune to a single channel at a time.  To capture from multiple channels, Kismet needs to rapidly change channel.

Typically, channel hopping should be left on.  It can be disabled per-source as a source option to zero in on a specific channel.
{{</configopt>}}


{{<configopt channel_hop_speed "channels/sec" "channels/min">}}
Control how quickly Kismet hops channels.

Finding the right balance of channel hopping speed can depend on your environment, hardware, and capture goals.

The faster Kismet hops channels, the more likely it is to spot a device, but the less likely it is to capture useful data because it will leave the channel equally quickly.  Conversely, a slow hopping speed may show a more accurate representation of data use, but can miss devices which briefly transmit.

The maximum channel hop rate is also impacted by both the protocol itself - the minimum amount of time for a complete packet to be transmitted - and the hardware and drivers ability to set channels.

Adding additional datasources is often the best way to increase coverage, as it allows multiple channels to be observed at the same time.

By default, Kismet hops 5 times a second, which is a reasonable balance for most datasource types.  Individual datasources can also have independent hop rates.

Examples:

```
channel_hop_speed=5/sec
channel_hop_speed=10/min
```
{{</configopt>}}


{{<configopt split_source_hopping true false>}}
Divide channels between multiple datasources with the same coverage.

Kismet can capture from multiple datasources at once; for example two, three, or more Wi-Fi cards.  To increase coverage, Kismet will split the channel list between datasources which have the same channel support and hopping rate.

Sources which don't hop, because of `channel_hop=false` or because they were set to one channel, are left out of the split.  Through 2026-10-R1, they could start hopping again when another source of the same type opened.

Generally there is no reason to disable this option.  To watch the same channels with several sources at once, put them in a [hop group](/docs/readme/datasources/channelhop/#hop-groups) instead.
{{</configopt>}}

{{<configopt channel_hop_sync true false>}}
Keep the channel hopping of every source in step on one schedule; see [Synchronized hopping](/docs/readme/datasources/channelhop/#synchronized-hopping).  Defaults to `false`.
{{</configopt>}}


{{<configopt randomized_hopping true false>}}
Offset the channel hop pattern to maximize coverage when channels overlap.

On some common datasources, like Wi-Fi, channels can overlap (2.4GHz channels overlap by a significant amount).  By offsetting the channel hop sequence by the overlap, Kismet can use the overlap to increase coverage of adjacent channels.

Generally, there is no reason to turn this off.
{{</configopt>}}


{{<configopt retry_on_source_error true false>}}
Kismet will try to re-open a source which is in an error state after five seconds (or longer, with `kismet.sources.retry_max_delay` below).  This helps Kismet re-open sources which are disconnected or have a driver error.

After 2026-10-R1, a source which keeps failing with the same error logs it, and raises the `SOURCEERROR` alert, about once a minute rather than on every try; the next message says how many repeats were held back (`(3 similar suppressed)`).  A different error is logged at once.  This applies to [remote captures](/docs/readme/remotecap/remotecap/) too, across their reconnects.

There is generally no reason to turn this off.
{{</configopt>}}


{{<configopt kismet.sources.retry_max_delay seconds>}}
After 2026-10-R1, back off when re-opening a source which keeps failing.  By default (`5`), a source in error is re-opened every 5 seconds for as long as Kismet runs.

Set above 5, a failing source waits 5 seconds after its first error, then twice as long for each failure in a row, up to this many seconds; a source which then stays open for a minute starts over at 5.  The most it can be set to is `3600`; a larger value uses `3600`, and Kismet says so.  The error message for each failure says how long until the next try.

```
kismet.sources.retry_max_delay=60
```

waits 5, 10, 20, 40, and then 60 seconds between tries.

The value is also served as `kismet.datasourcetracker.default.retry_max_delay` in [`/datasource/defaults`](/docs/api/datasources/).  The older name `source_retry_max_delay` also works, and Kismet reports it like other older option names.
{{</configopt>}}


{{<configopt timestamp true false>}}
Typically, Kismet will override the timestamp of the packet with the local timestamp of the server; this is the default behavior for remote data sources, but it can be turned off either on a per-source basis or in `kismet.conf` globally.

Generally the defaults have the proper behavior, especially for remote data sources which may not be NTP time synced with the Kismet server.
{{</configopt>}}



### Multiple Kismet Datasources

Kismet will attempt to open all the sources defined on the command line (with the `-c` option), or if no sources are defined on the command line, all the sources defined in the Kismet config files.

If a source has no functional type and encounters an error on startup, it will be ignored - for instance if a source is defined as:

```
source=wlx4494fcf30eb3
```

and that device is not connected when Kismet is started, it will raise an error but will be ignored.

To force Kismet to try to open a device which could not be found at startup, you will need to provide the source type; for instance, the same source defined with the type field:

```
source=wlx4494fcf30eb3:type=linuxwifi
```

will continually try to re-open the device.

