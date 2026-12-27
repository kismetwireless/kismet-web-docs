---
title: "Logging Basics"
description: ""
lead: ""
date: 2022-08-23T23:15:10-04:00
lastmod: 2022-08-23T23:15:10-04:00
images: []
menu:
  docs:
    parent: ""
    identifier: "logging-77528a8d9a5aa7a6ac2ff71b0f8ec4da"
weight: 10
toc: true
---

Kismet supports logging to multiple log formats simultaneously:

| Log | Description |
| -------- | ----------- |
| kismet   | The Kismet log is the new, unified style of logging.  Based on sqlite3, it is a database file containing packets, non-packet data, messages, location information, device records, client records, and more.  It can be converted to other formats with the `kismetdb_to_xyz` tools included in Kismet, or parsed with any language which understands sqlite3 and JSON for scripted handling of Kismet results. |
| pcapng | PCAP-NG is the new PCAP packet capture format supported by Wireshark, Tshark, and other tools.  PCAP-NG logs contain the complete original packet and original radio headers, capture device information, and can merge multiple capture types into a single log. |
| pcapppi | PCAP-PPI is a legacy PCAP packet capture file, with PPI packet headers.  Packets must be translated to the PPi header format, which will not contain the full original information.  PCAP-PPI should only be used for legacy packet processors which cannot be updated to use PCAP-NG. |
| ringbuf | PCAP-NG rotating ringbuffer with snapshot support |
| wiglecsv | The wiglecsv log is meant for direct uploading to the [Wigle](https://wigle.net) project, a community wardriving and data collection site. |

## Picking a log format

Kismet can log to multiple logs simultaneously, configured in the `kismet_logging.conf` config file (or in the `kismet_site.conf` override configuration).  Logs are configured by the `log_types=` config option, and multiple types can be specified:

```
log_types=kismet,pcapng
```

Different log formats can be useful in different situations.  The `kismet` log is a unified single log for all Kismet related data - everything shown in the UI is available in the `kismet` log, and all packets and other data records are available.  Some features require the `kismet` log to process historical packets.

For extremely high-density logging, the `pcapng` log may offer better performance.  `pcapng` logs can be processed by Wireshark and other popular tools, and are written as a stream instead of random access; for high-volume logging or rotating logs, it may make sense to use the `pcapng` log instead of the `kismet` log - or to combine them, by turning off packet logging in the `kismet` log.

## Log names and locations

Log naming and location is configured in `kismet_logging.conf` (or `kismet_site.conf` for overrides).  Logging can be disabled entirely with:

```
logging_enabled=false
```

or it can be disabled at launch time by launching Kismet with `-n`:

```bash
$ kismet -n ...
```


The default log title is 'Kismet'.  This can be changed using the `log_title=` option:

```
log_title=SomeCustomName
```

or it can be changed at launch time by running Kismet with `-t ...`:

```bash
$ kismet -t SomeCustomeName ...
```

Kismet stores logs in the directory it is launched from.  This can be changed using the `log_prefix=` option; this is most useful when launching Kismet as a service from systemd or similar when the directory it is being launched from may not be where you want to store logs:

```
log_prefix=/tmp/kismet
```

The log directory should be writable only by the user running Kismet: other users who can write to it could change the logs, or plant files next to a new kismetdb log that sqlite takes into it.  After 2026-10-R1, Kismet reports an error when the kismetdb log directory can be written by every user, or by a group Kismet isn't running as, and notes when the directory belongs to another user (such as running Kismet with `sudo` from a home directory).  Kismet won't open a new kismetdb log, at startup or when the log [rotates](/docs/readme/logging/kismetdb/#rotating-kismetdb-logs), when a `-journal`, `-wal` or `-shm` file Kismet didn't make is already next to it, or when its file is moved or replaced while it is set up; the error says which.

After 2026-10-R1, Kismet also notices when a running kismetdb log is moved, replaced or removed, checking each time it saves the log (every `logging.kismetdb.commit_interval` seconds, 10 by default) and before the log is finished or rotates.  It reports one error, and keeps what it logged in its own file, under whatever name that has now; it doesn't finish, announce (`LOG_FINISHED`), checkpoint into or remove anything at the log's path, which isn't its log any more.  Until the log rotates or closes, its `kismet.logfile.moved_since` in `/logging/active` is the time Kismet noticed, and `kismet.logfile.error` says why.  A moved log still says WAL in its header, and its own `-wal`, `-shm` or `-journal` file may be left at the old path (see [WAL and persist journals](/docs/readme/logging/kismetdb/#wal-and-persist-journals)).  In a sticky directory such as `/tmp`, other users can't rename or remove Kismet's log, though they can still add files to the directory, so Kismet still reports it as writable by every user.

## Log name templates

The template used to create the logfile names can be changed in the Kismet configs using the `log_template` option.

By default, Kismet will log files as:
```text
{prefix}/{title}-{YYYYMMDD}-{HH-MM-SS}-{#}.{type}
```

using the template
```
log_template=%p/%n-%D-%t-%i.%l
```


Templates are defined with `%` codes:

| Code | Value |
| ---- | ----- |
| %p | Logging prefix |
| %n | Logging title (such as the `-t` option on the command line) |
| %d | Log date as `Mmm-DD-YYYY` |
| %D | Log date as `YYYYMMDD` |
| %t | Log time as `HH-MM-SS` |
| %T | Log time as `HHMMSS` |
| %i | Log number, if multiple logs of the same name are found |
| %I | Multi-part log number padded with zeroes |
| %l | Log type (kismet, pcapng, etc) |
| %h | Home directory |

A log name is taken when anything is already at it, or at its `.gz` or `.bz2` copy, or (after 2026-10-R1) at a `-journal`, `-wal` or `-shm` file a kismetdb log of that name left.  With `%i` (or `%I`) in the template, Kismet counts up to the next free name; without it, Kismet won't overwrite the file, and the error says to move it aside or add `%i`.





## Free space alert

Added after 2026-10-R1

Kismet can watch the free space on every filesystem that holds an open log (and the log prefix), and raise the `LOWDISKSPACE` alert when it falls below a minimum.  It is off by default; turn it on in `kismet_logging.conf` or `kismet_site.conf` with either or both of:

```
logging.disk_alert.min_free_mb=1024
logging.disk_alert.min_free_percent=5
```

| Option | Default | Meaning |
|---|---|---|
| `logging.disk_alert.min_free_mb` | 0 (off) | Alert when free space is below this many MB |
| `logging.disk_alert.min_free_percent` | 0 (off) | Alert when free space is below this percent of the filesystem |
| `logging.disk_alert.interval` | 60 | Seconds between checks (5-3600) |
| `logging.disk_alert.rate_window` | 900 | Seconds of history the growth rates cover (at least 2 intervals, at most a day) |
| `logging.disk_alert.repeat` | 3600 | Seconds between repeats while space stays low; 0 raises it once |

The alert says how fast Kismet's logs on that filesystem are growing and about how long until it is full at that rate.  If free space is falling more than 1.5 times faster than the logs grow (another program is filling the disk), it says so and gives the time at that rate too.  Once free space is back above the minimum (by 5% of it or 16 MB, whichever is larger, and by 1 percent point), Kismet logs a "back up to" message and the alert can fire again.  Snapshots of the pcapng ring log count against the filesystem of `logging.pcapng_ring.persist.dir`, not the ring itself.

For example:

> Free space on the filesystem holding /var/log/kismet is 812 MB (1.9%), below the 1.0 GB minimum (logging.disk_alert.min_free_mb).  Kismet's logs are growing about 96 MB/h; at that rate it is full in about 8 h 27 min.

The current state of every watched filesystem is at the `/logging/disk.json` endpoint of the [logging API](/docs/api/logging/).

The check runs on a timer thread.  A watched directory on a hung network mount stalls that check, and Kismet waits for it when shutting down.

## Keeping data frame contents out of the logs

When monitoring networks you do not own, Kismet can drop the contents of Wi-Fi data frames and keep only their headers, so the devices, traffic counts and handshakes are still recorded, but not what was sent.

{{<configopt hidedata true false>}}
Cut 802.11 data frames to their headers as soon as the frame type is known.  Only the headers are decoded, and only the headers are written to the `kismet`, `pcapng` and `pcapppi` logs and the pcap streams of the REST API; the original length of each frame is still recorded.

Unencrypted EAPOL-Key frames (the WPA handshake) are kept whole, so handshakes remain usable.  All other EAPOL frames are cut as well, including EAP-Identity frames, which carry user names.

Since Kismet 2026-10-R1.  Earlier versions stopped decoding data frames but still logged them in full.

This option is set in `kismet.conf` (or `kismet_site.conf`), for example:

```
hidedata=true
```
{{</configopt>}}

### Per-device content filter

After 2026-10-R1, the contents of only some devices' data frames can be cut, instead of every device's as with `hidedata`.  Data frames the content filter blocks are cut to their 802.11 headers before they are written to the `kismet`, `pcapng` and `pcapppi` logs and the pcap streams.  As with `hidedata`, unencrypted EAPOL-Key frames are kept whole.  With `hidedata=true` the content filter does nothing, since every data frame is cut already.

The filter only applies to the logs and streams: devices are still tracked, and strings and other details are still taken from the whole frames.

The content filter is a MAC address [packet filter](/docs/api/packet_filter/) with the filter ID `dot11_content`, set in `kismet_filter.conf`, and can be changed at runtime with the packet filter API.

{{<configopt dot11_content_filter_default pass block>}}
Added after 2026-10-R1

What happens to the data frames of devices no filter matches; by default `pass`, which keeps their contents.
{{</configopt>}}

{{<configopt dot11_content_filter "addresstype,macaddress,value">}}
Added after 2026-10-R1

Cut (`block`) or keep (`pass`) the contents of data frames by address: `source`, `destination`, `network` (the BSSID), `other` (the WDS transmitter) or `any`, with a MAC address or MAC mask as in the [kismetdb packet filter](/docs/readme/logging/kismetdb/), or a lone `*` for every address.

To log the contents of only some devices, block by default and pass those devices:

```
dot11_content_filter_default=block
dot11_content_filter=any,aa:bb:cc:dd:ee:ff,pass
```

To cut the contents of some devices, for example everything in one network, and keep the rest:

```
dot11_content_filter=network,11:22:33:44:55:66,block
```
{{</configopt>}}

On Linux Wi-Fi sources the `truncate_data` source option cuts data frames in the kernel before they reach Kismet, which also saves bandwidth for remote capture; it keeps all EAPOL frames whole.  See the [Linux Wi-Fi datasource](/docs/readme/datasources/wifi-linux/) page.
