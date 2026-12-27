---
title: "Kismetdb"
description: ""
lead: ""
date: 2022-08-24T15:42:05-04:00
lastmod: 2022-08-24T15:42:05-04:00
images: []
menu:
  docs:
    parent: ""
    identifier: "kismetdb-8eaa72b463ac6a202b2d6645f491a0dc"
weight: 20
toc: true
---

The `kismet` log format is a unified common file of packets, non-packet data, devices, location, system messages, datasource records, historical trends, and almost everything else Kismet can track.  It replaces the legacy logs where multiple log files were required and eliminates the need to correlate data from multiple logs to get a complete view of the capture history.

The `kismet` log file can be converted to many other log types using the associated log tools, including pcap, pcapng, wiglecsv, json records, KML, and more.

## Log type

```
log_types=kismet
```

## Kismet log journal files

The `kismet` log format uses sqlite3 to create a dynamic random-access file.  If Kismet exits abnormally (such as running out of RAM or the power to the device failing), it may leave behind a `...-journal` file.

This file is part of the sqlite3 integrity protection, and contains partial data which was not written to the database.

The journal file will be automatically merged when the log file is opened with sqlite3 or one of the log processing tools, but you can manually merge them with sqlite command line tools:

```bash
$ sqlite3 Kismet-foo-whatever.kismet 'VACUUM;'
```

or via the included Kismet log cleanup tool:

```bash
$ kismetdb_clean foo.kismet
```

If you have a journal file, it is important that you combine it with the log before transferring the `kismet` file.

### WAL and persist journals

After 2026-10-R1, Kismet saves the log every `logging.kismetdb.commit_interval` seconds (10 by default; see [Commit interval](#commit-interval)) in one of two ways, set by:

```
kis_log_journal_mode=wal
```

`wal`, the default, keeps saving while other programs (the `kismetdb_*` tools, `sqlite3`, scripts) read the log as it is written.  While Kismet runs, a log is the `.kismet` file plus a `.kismet-wal` and a `.kismet-shm` file next to it; a copy of a running log needs all three, or use the `sqlite3` `.backup` command for a single file.  When the log is finished, at exit or when the [log rotates](#rotating-kismetdb-logs), it is a single `.kismet` file again.  If another program still has it open then, Kismet says so, the `LOG_FINISHED` event has `kismet.logfile.wal_left` set, and the `.kismet-wal` holds part of the log and has to be kept with it.  A long read by another program makes the `.kismet-wal` grow until the read ends.

After a crash or power loss, a WAL log is left as the `.kismet`, `.kismet-wal` and `.kismet-shm` files.  Keep all three together until `kismetdb_clean` makes it a single file again; it needs to be able to write to the log and its directory.  It also removes a `-shm` file, or an empty `-wal` file, left next to a finished log.

After 2026-10-R1, a WAL log [moved or replaced](/docs/readme/logging/logging/#log-names-and-locations) while Kismet writes it isn't finished by Kismet: it still says WAL in its header, and part of what Kismet logged may be in its `-wal` file, either the one moved with it or, when only the `.kismet` file was moved, the one left at the old path, where it now goes with whatever file is there.  Kismet doesn't remove either, and an error says when it couldn't finish such a log.

`persist` is the older mode.  While another program reads a persist log, Kismet can't save to it, and the data waits in memory.  Kismet keeps it for at most 2 minutes or 64 MB; past that it drops it, says so, and logs the devices again once saving works, and a rotation that's due goes ahead.  Reads by other programs can also be refused (`database is locked`) until Kismet's next save.  Ephemeral logs always use persist.

In both modes, other programs may read a running log but not write to it: a write that holds the log locked makes Kismet's next insert fail, and Kismet stops logging to the file.

WAL needs a filesystem that can hold its shared memory index.  Each log file tries WAL when it opens; where sqlite can't use it, the file uses persist and Kismet says why.  Set `persist` when programs on *other computers* read the log while Kismet runs, such as a log on an NFS, SMB or sshfs share: the WAL index lives in memory on the machine running Kismet, so other machines can read a damaged log, or none at all.

The `kismetdb_*` tools no longer clean (`VACUUM`) a log that Kismet is still writing; they print `Not cleaning` with the reason and read it as it is.

### Commit interval

After 2026-10-R1, how often Kismet saves what it has logged to the kismetdb file is set by:

```
logging.kismetdb.commit_interval=10
```

in seconds, from 1 to 60; the default is 10.  Whatever was logged since the last save is lost if Kismet is killed, crashes, or loses power, so a shorter interval loses less, at the cost of more frequent writes.

In WAL mode a save is cheap, and the WAL is still copied into the log (a checkpoint) at most every 10 seconds, however short the interval.  A WAL save isn't synced to disk until the next checkpoint, so after a power loss (unlike a crash or kill) a WAL log may lose up to the last checkpoint.  In persist mode every save syncs the log to disk, so a short interval writes to the disk more often.  While another program reads a persist log, Kismet tries to save again every interval, and checks the 2 minute and 64 MB limits at each try.

A value outside 1 to 60 is clamped to the nearest end, and Kismet says so.  The older name `kis_log_commit_interval` also works.

## Kismetdb ephemeral and timed logs

The `kismet` log format can be used as an ephemeral (non-permanent) log file, and can automatically time-limit the data.  This is extremely useful if you are using Kismet as a stand-alone sensor, where the data is being collected over the REST interface.

Kismetdb logs can be automatically purged of old data.  The timeout values are in seconds - `60 * 60 * 24`, which is `86400`, sets a 24 hour timeout on data.

```
kis_log_alert_timeout=86400
kis_log_device_timeout=86400
kis_log_message_timeout=86400
kis_log_packet_timeout=86400
kis_log_snapshot_timeout=86400
```

Data in each of the categories is *removed from the kismetdb log file* after the timeout.  Devices which have been idle for more than the `kis_log_device_timeout` are removed.

After 2026-10-R1, `kis_log_packet_timeout` also removes non-packet data records (such as decoded sensor data) older than the timeout.  Each new log then gets an index on data record time, which makes the purge about 5x faster and lets Kismet replay the records without sorting them first; it costs about a quarter of the data record logging speed and about 5% in file size.  To turn the index off while keeping the timeout, or on without a timeout:

```
logging.kismetdb.data_time_index=false
```

A kismetdb log may be marked as *ephemeral* by setting:

```
kis_log_ephemeral_dangerous=true
```

An ephemeral log is removed from the filesystem upon creation; the log is not accessible on disk, and will be removed immediately upon Kismet exiting.  Ephemeral logs are most useful when deploying Kismet as a permanent fixed sensor with a time-limited history; for instance retaining the past day of devices, packets, etc, but where there is no need (or desire) to keep log files.

## Rotating kismetdb logs

After 2026-10-R1, the kismetdb log can start a new file after a time or a size, so finished files can be moved off the system while Kismet keeps running:

```
kis_log_max_seconds=86400
kis_log_max_mb=4096
```

`kis_log_max_seconds` is in seconds, up to a year (`31622400`), and `kis_log_max_mb` is in megabytes, up to `1048576`; `0`, or leaving it unset, is no limit.  Whichever limit is reached first starts the next file.  A negative, non-numeric, or too large value is logged as an error and ignored.  The time counts from when the file opened, not from midnight, so `86400` makes a new file every 24 hours after Kismet started.  Limits are checked once a second; the size is that of the database, including what hasn't been written to the file yet.

No packets are lost when the file changes.  Each file stands on its own: the old file gets a final update of the devices, and the new one gets every device, the datasources, the GPS position and a system snapshot right away.  Alerts and messages stay in the file they were logged to, and datasource packet counts are since Kismet started, not per file.

New files keep the name the log started with and count up its sequence number, so the [log template](/docs/readme/logging/logging/) needs `%i`; without it, the log is not rotated and an error says so.  If a new file can't be opened, such as on a full disk, Kismet keeps logging to the current file and tries again a minute later.

Because every new file starts with all the devices Kismet is tracking, a file has to gain a quarter of `kis_log_max_mb` in new data before its size starts the next one; Kismet warns when the devices alone take half the limit.  Raise the limit if you see that warning.

A pcapng download from the kismetdb log (`/logging/kismetdb/pcap/`) keeps reading the file it started on and does not delay the change.  Each file which is closed and complete is announced with a `Finished kismetdb log '<path>'` message; that file can then be moved or compressed.  After 2026-10-R1, it is also published as a `LOG_FINISHED` [eventbus](/docs/api/eventbus/) event, and a new file can be started on request through the [logging API](/docs/api/logging/).

After 2026-10-R1, when a very busy Kismet holds up the next file for 10 seconds or more, an error says so, and repeats every 30 seconds until the new file starts:

```
Starting the next kismetdb log is 40 seconds overdue: writing the devices to the old file (waits for a device log pass already running) (3 attempts); still logging to '<path>'
```

with what it is waiting for.  When the file does start, `Started the new kismetdb log 52 seconds after it was due, after 4 attempts` is logged.  While the next file is late, the log's `kismet.logfile.rotate_overdue_since` in `/logging/active` is the time it was due.  The current file keeps growing past the limit in the meantime.

## Log contents

Each kind of record in the kismetdb log can be turned off:

```
kis_log_devices=true
kis_log_packets=true
kis_log_messages=true
kis_log_alerts=true
kis_log_datasources=true
kis_log_datasources_rate=30
```

`kis_log_datasources_rate` is how often, in seconds, the data sources are logged.  Through 2026-10-R1, `kis_log_alerts=false` didn't stop alerts being logged, and the data source rate was only read by its old name, `kis_log_datasource_rate`; after 2026-10-R1, both options work, and the old name still works.

## GPS snapshots

When a GPS is configured, Kismet logs snapshots of the GPS status to the `snapshots` table of the kismetdb log:

* `GPS`: The location and fix quality of each GPS, every 10 seconds.  This is controlled by `kis_log_gps_track`.
* `GPSSATS`: The satellites each GPS has in view (constellation, number, elevation, azimuth, signal, and whether each is used in the fix), along with the satellite counts, DOP, and precision.  This is logged every `kis_log_gps_satellites_rate` seconds, only for GPS devices which list their satellites.

```
kis_log_gps_track=true
kis_log_gps_satellites_rate=30
```

The satellites move slowly across the sky, and a satellite snapshot is larger than a location, so they are logged less often.  Each `GPSSATS` snapshot is a few kilobytes, usually well under 1MB per hour per GPS.  Setting `kis_log_gps_satellites_rate=0` turns off the satellite snapshots.

## Tagged data from other tools

After 2026-10-R1, other tools can save their own JSON records in the kismetdb log through the [tagged data API](/docs/api/kismetdb/), using an admin login or an API key with the `datalog` role.  Each record is saved to the `snapshots` table with the type `API:<tag>`, the time, and the GPS location if there is a fix.  Records can include images or other binary data as base64 strings.  Records can be read back through the API with an admin login or a `readonly` API key, and deleted with an admin login.  Deleting records does not make the log file smaller; run `kismetdb_clean` on the log after Kismet has closed it to reclaim the space and remove the deleted data from the file.

The largest request the API accepts, in bytes, is set by:

```
kis_log_tagged_data_max_size=8388608
```

The default is 8MB; the value is limited to between 100000 and 67108864 (64MB).  Each record is stored in full in the log, so large records, such as images, will grow the log quickly.

## Alert packet downloads

After 2026-10-R1, an alert can be downloaded as a pcapng of the packets the kismetdb log holds around it, from the web UI or the [alerts API](/docs/api/alerts/) (`/alerts/by-id/<hash>/pcap.pcapng`); read-only logins and API keys can download them.  The window is centred on the packet that raised the alert, or on the alert's time when no packet raised it, and covers `kis_log_alert_pcap_seconds` before and after it; a download may ask for up to `kis_log_alert_pcap_max_seconds`.

```
kis_log_alert_pcap_seconds=10
kis_log_alert_pcap_max_seconds=300
kis_log_alert_pcap_max_packets=50000
kis_log_alert_pcap_max_mb=64
```

`kis_log_alert_pcap_max_seconds` is at most `3600`, and `kis_log_alert_pcap_seconds` at most that.  A download stops at `kis_log_alert_pcap_max_packets` packets (at most `1000000`) or `kis_log_alert_pcap_max_mb` megabytes of packet data (at most `1024`; pcapng framing adds about 36 bytes a packet), keeping the earliest packets.  `0` is not "no limit" for these; a value out of range is logged as an error and the default is used.  At most 4 downloads run at once, each for at most 10 minutes.

Packets come in time order to the second; within a second they're in the order they were logged, which for replays and several sources isn't always capture order (Wireshark and most tools sort by time).  Only the current log file is read: once the alert's time has [rotated](#rotating-kismetdb-logs) into an older file, or been removed by `kis_log_packet_timeout`, its packets can't be downloaded.

Downloads need `kis_log_packets=true` and the packet time index:

```
kis_log_packet_time_index=true
```

The packets table of each new kismetdb log gets an index on packet time, which alert downloads need and which speeds up `kis_log_packet_timeout`.  It costs some packet logging speed and file size: at full logging load, about 1.6% fewer packets a second (within run-to-run noise) and about 2% larger files.  With it off, alert downloads are refused instead of scanning the whole table, and `kis_log_packet_timeout` deletes scan the table as they did before.

After 2026-10-R1, packet downloads filtered by an exact source MAC (`address_source`) can use an index on the source address of each new log:

```
logging.kismetdb.packet_source_index=true
```

It is off by default.  On a 2 million packet log it brings an exact source MAC download from about 220 ms to about 1 ms, but it roughly halves how many packets a second can be logged and makes the file about 7% larger, so leave it off on capture-heavy systems.  Wildcard source filters still scan the table, and a download with a time range keeps using the packet time index.

## Filtering

Kismet can filter packets and devices logged in the `kismetdb` log file.  This can be used to exclude known devices, or include ONLY certain types of devices and packets.

Filtering is most useful when coupled with other tools, and most users won't need to worry about it, but can be a powerful tool in specific situations.

### Duplicate packets

Kismet can record duplicate packets when multiple datasources capture the same data.  A packet is a duplicate when another data source delivered the same frame within the last second; after 2026-10-R1, a data source which hears the same frame again (such as a Bluetooth LE device repeating an unchanged advertisement) has seen a new transmission, which is not a duplicate.  In some instances, keeping duplicate packets is desirable (such as remote captures used for device location), while in others, logging duplicates may be a waste of space.

To exclude duplicate packets, set the following in your configuration:

```
kis_log_duplicate_packets=false
```

### Data packets

Kismet typically logs all types of packets.  To discard data packets, retaining only management frames, set:

```
kis_log_data_packets=false
```

### Pass and block filters modes

Kismet filters operate as `pass` or `block`.  Events which are `passed` are allowed to be logged, while events which are `blocked` are excluded.

### Default and match modes

Kismet filters have a default mode:  if a record does not match any other filter, the default mode is applied.

Records can match a pass or block mode before reaching the default mode.  A filter with a default of `block` can still allow specific records through with a matching `pass` element.

### Group matches

MAC addresses can be specified as a single address `AA:BB:CC:DD:EE:FF`, or as a masked group `11:22:33:00:00:00/FF:FF:FF:00:00:00`.

A masked group works like an IP netmask specification:  the value after the `/` indicates the bytes to match on; in the case above, the match will grab any MAC address beginning with `11:22:33:...`.

The most common use for masked matching is to match OUIs which are the first 3 bytes of the MAC address.

A `*` may be used in place of the `/`, as in `11:22:33:00:00:00*FF:FF:FF:00:00:00`; it is not a wildcard.

After 2026-10-R1, a lone `*` as the address is every MAC address of the phy, such as `kis_log_device_filter=802.15.4,*,block`.  Exact and masked addresses win over the phy's `*`, and the `*` wins over the filter default, so this logs only one 802.15.4 device:

```
kis_log_device_filter=802.15.4,*,block
kis_log_device_filter=802.15.4,02:00:00:00:00:01,pass
```

In packet filters, the `*` entries are used only when no address of any block matches, in the order `source`, `destination`, `network`, `other`, `any`; a `network` or `other` `*` also covers packets with no such address.  Filter addresses are checked as in the [filter API](/docs/api/packet_filter/#mac-address-filters): an address with spaces, a character other than hex digits and `:`, or a misplaced `*` such as `*FF`, is skipped with an error in the log.

### Device filters

Filtering device records from the `kismetdb` log will not prevent Kismet from showing them, but prevents Kismet from logging them.

Devices are filtered by phyname and mac address.  Mac addresses can be specified as a single MAC or as a masked group.

The default filter controls are in `kismet_filter.conf`.

{{<configopt kis_log_device_filter_default pass block>}}
By default, kismetdb logs are not filtered, and the default for devices is `pass`.
{{</configopt>}}


{{<configopt kis_log_device_filter "phyname,macaddress,value">}}
Adds a device filter for the given phyname and MAC address.  For example:

`kis_log_device_filter=IEEE802.11,aa:bb:cc:dd:ee:ff,pass`
`kis_log_device_filter=IEEE802.11,00:11:22:00:00:00/ff:ff:ff:ff:ff:ff,block`
{{</configopt>}}

### Packet filters

Filtering packets from the `kismetdb` log will not prevent Kismet from processing them and creating related devices, but will prevent the actual packet data from being logged.

Packets can be filtered based on the MAC address of the source, destination, network, or 'other' address.  For Wi-Fi, the 'other' address is used only in WDS environments where the quad-MAC headers are used.  Packet filters may also filter on 'any' address, which matches any of the four.

The default filter controls are in `kismet_filter.conf`.

{{<configopt kis_log_packet_filter_default pass block>}}
By default, kismetdb logs are not filtered, and the default for packets is `pass`.
{{</configopt>}}


{{<configopt kis_log_packet_filter "phyname,addresstype,macaddress,value">}}
Adds a packet filter for the given phyname, address type (source, destination, network, other, any), and MAC address.  For example:

`kis_log_packet_filter=IEEE802.11,source,aa:bb:cc:dd:ee,pass`
`kis_log_packet_filter=IEEE802.11,any,00:11:22:00:00:00/ff:ff:ff:ff:ff:ff,block`
{{</configopt>}}

### Live filter control

Packet filters can be enabled and manipulated live via the [filter REST API](/docs/api/packet_filter/).

