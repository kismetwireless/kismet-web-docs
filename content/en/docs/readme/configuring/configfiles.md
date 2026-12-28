---
title: "Configuration Files"
description: ""
lead: ""
date: 2022-08-23T15:56:38-04:00
lastmod: 2022-08-23T15:56:38-04:00
images: []
menu:
  docs:
    parent: ""
    identifier: "configfiles-c9e050a466b05f6dbe3380e9e9c1a9b6"
weight: 30
toc: true
---

## Configuring Kismet

Kismet is primarily configured through a set of text files with a simple `option=value` format.

By default these are installed into `/usr/local/etc/` when compiling from source, and `/etc/kismet/` when installing from the Kismet packages. 

The config files are broken into several smaller files for readability:

| File | Description | 
| ---- | ----------- |
| kismet.conf | The primary config file which loads all the other configuration files.  `kismet.conf` also contains the system-wide options. |
| kismet_alerts.conf | Alert / WIDS configuration, which includes rules for alert matching, rate limits on alerts, and other IDS/problem detection options |
| kismet_httpd.conf | Webserver configuration |
| kismet_memory.conf | Memory consumption and system tuning options.  Typically unneeded, but if you have a massive number of devices or an extremely resource-limited system, how Kismet uses memory can be tuned here. |
| kismet_logging.conf | Log file options and filters |
| kismet_filter.conf | Packet and device filter configuration |
| kismet_webhooks.conf | [Webhook](/docs/readme/configuring/webhooks/) endpoints, which device rules send matching devices to (after 2026-10-R1) |
| kismet_device_rules.conf | [Device rules](/docs/readme/configuring/device_rules/) options: which rules files are read, how often rules are checked, and the JIT (after 2026-10-R1) |
| kismet_baseline_rules.conf | [Device baseline](/docs/readme/configuring/baseline/) options: the baseline filters, which are off by default (after 2026-10-R1) |
| kismet_uav.conf | Parsing rules for detecting UAV / Drones or similar devices; compiled from the `kismet_uav.yaml` file |
| kismet_80211.conf | Configuration settings for Wi-Fi (IEEE80211) specific options |
| kismet_wired.conf | [Wired Ethernet](/docs/readme/datasources/wired-linux/) options: the `wired` source, and the device, rate, and flow limits (after 2026-10-R1) |
| kismet_site.conf | Optional configuration override; Kismet will load any options in the `kismet_site.conf` file last and they will take precedence over all other configs. |

### Configuration Format

Configuration files are plain text.  

Any lines beginning with a `#` are comments, and are ignored.

After 2026-10-R1, config files, rules files, and list files with Windows (CRLF) line endings are read the same as files with Unix line endings.

Typically, example or default values are provided in comments; to enable or change that option, uncomment the line and set it accordingly - or better yet, put it in your `kismet_site.conf` file, details below.

Configuration options all take the form of:

   `option=value`

After 2026-10-R1, an option which takes a number needs the whole value to be a number: a value such as `100k`, `4x`, or `-1` for an option which can't be negative is logged as an error, with the file and line it came from, and the option's default is used instead.

After 2026-10-R1, every option also has a namespaced name, such as `kismet.server.name` for `server_name` or `kismet.source` for `source`.  The shipped config files use the new names, with the old one noted as `(formerly ...)` beside each option, and messages name options by their new names.  The old names keep working, in any config file, and either name sets the same option.

Some configuration options support repeated definitions, such as the 
`source` option which defines a Kismet datasource:

   `source=wlan0`

   `source=wlan1`

Kismet supports importing config files.  This is used by Kismet itself to
split the config files into more readable versions, but can also be used
for including custom options.

{{<configopt include "/path/to/file">}}
Include a config file; this file is parsed immediately, and the file **must** exist or Kismet will exit with an error.
{{</configopt>}}


{{<configopt opt_include "/path/to/file">}}
Include an **optional** config file.  If this file does not exist, Kismet will generate a warning, but continue working.
{{</configopt>}}

After 2026-10-R1, a config file which includes itself, directly or through other included files, or includes nested more than 16 files deep, is refused with an error naming the file, and Kismet exits.


{{<configopt opt_override "/path/to/file">}}
Include an **optional OVERRIDE** config file.  This is a special file which is loaded at the **end** of all other configuration.  Any configuration options found in an override file **replace all other instances of those configurations**.  This is a very powerful mechanism for provisioning multiple Kismet servers or making a config which survives an upgrade and update to the newest configuration files when running from git.
{{</configopt>}}

### Customizing configs with kismet_site.conf

If you often upgrade from source (or nightly packages) you may find replacing changes in your config files becomes tedious.  To simplify the upgrade process, or building a Kismet install for automatic placement on sensors, changes can be placed in the `kismet_site.conf` config file.

This file is specified as an OVERRIDE FILE.  Any options placed in kismet_site.conf will REPLACE ANY OPTIONS OF THE SAME NAME.  Options in this file take precedence over any other options.

Kismet will look for an optional override file in the default configuration directory (`/usr/local/etc` for source and `/etc/kismet/` for packages, by default) named `kismet_site.conf`.

This mechanism allows a site configuration to override any default config options, while not making changes to any configuration file installed by Kismet.  This allows new installations of Kismet to replace the config files with impunity while preserving a custom configuration.

Typical uses of this file might include changing the http data directory, defining sources and memory options, forcing or disabling logging, and so on; a `kismet_site.conf` file might look like:

```
server_name=Some server
server_description=Building 2 floor 3

gps=serial:device=/dev/ttyACM0,name=laptop

remote_capture_listen=0.0.0.0
remote_capture_port=3501

source=wlan1:name=SomeServerWlan1
source=wlan2:name=SomeServerWlan2
```

### Configuration override and flavors

Sometimes you may want to maintain multiple configurations for Kismet, for example with different sources, server names, or logging options.

This can be easily accomplished with override files and the `--override` option to Kismet.

Passing `--override {name}` to Kismet will automatically load `kismet_{name}.conf` from the Kismet configuration directory, as an override after all other files (by default the configuration directory is `/usr/local/etc` when compiling from source, or `/etc/kismet` when installing from packages).

For example, creating `/etc/kismet/kismet_rtl.conf`:

```
server_name=Kismet RTL

source=rtl433-0

log_title=KismetRtl433
```

and launching Kismet with:

```bash
kismet --override rtl
```

would capture only from the first RTL-SDR device as a RTL433 capture, and name the logs KismetRtl433-foo.

Alternately, a complete path to an override file can be given:

```bash
kismet --override=/home/foo/some_config.conf
```

Files loaded with the `--override` option will take precedence over all other configuration options, including any changes in `kismet_site.conf`.

#### Appending in an override

In certain, relatively rare, instances, it might be required to *append* a value in an override instead of completely replacing it - such as adding the `wiglecsv` log type in the wardrive overlay.  Using the `+=` assignment, this is easy!

```
log_types+=wiglecsv
```

This will add to the `log_types` configuration instead of replacing it.

### Grouped definitions

After 2026-10-R1, the options which hold definitions (data sources, GPS devices, alert rates, and APSPOOF and SSIDCANARY rules) can be written one value per line, as a group named by a label, instead of all on one line.  The two forms are the same, and can be mixed:

```
kismet.source.wlan0
kismet.source.wlan0.name=ath9k
kismet.source.wlan0.channels=1,6,11
```

is

```
kismet.source=wlan0:name=ath9k,channels="1,6,11"
```

A group has three kinds of line:

| Line | Meaning |
|---|---|
| `kismet.source.<label>` | The group's own line, with no value: the label, as written, is the header (the interface of a source, the type of a GPS) |
| `kismet.source.<label>=<header>` | The group's own line, with the header as its value; for a source or GPS, the label is then also its name, unless the group sets `name=` |
| `kismet.source.<label>.<option>=<value>` | One option, with its whole value |

For example, for an interface which can't be a label, or to give a GPS a name:

```
kismet.source.uplink=eth0.100
kismet.source.uplink.type=wired

kismet.gps.laptop=serial
kismet.gps.laptop.device=/dev/ttyACM0
```

* Labels are 1-64 letters, digits, `_` and `-`, starting with a letter or `_`.  They match in any case (`WLAN0` and `wlan0` are one group), and keep the spelling of the group's own line where it's used as a name or interface.  Option names are letters, digits and `_`, starting with a letter.
* Values are taken whole, so a comma needs no quotes; any `"` in a value is dropped, as on one line.
* The header given as a value can't be empty or hold a `:`.
* Groups are only read under the new names: `source.wlan0.name=...` is ignored, with an error.
* A group with any line Kismet can't read (a bad label or option name, an empty value, a line over the 8190-character limit) is left out whole, with one error naming the file and line of each problem.  A group must also fit the line limit when written as one line.
* A group's own line set twice, other than by an override, uses the first, with an error.
* Groups and one-line definitions are used in the order they're written; a group stands at its own line.

Each kind of definition has its own rules:

| Option | Group's own line | Options | A line Kismet can't read |
|---|---|---|---|
| `kismet.source` | required | any source option | leaves the group out, with an error |
| `kismet.gps` | required | any GPS option | leaves the group out, with an error |
| `alerts.rate` | optional; its value, or else the label, is the alert name | `limit`, `burst` | stops Kismet at startup |
| `alerts.apspoof.rule` | optional; its value, or else the label, is the rule name | `ssid`, `validmacs` | stops Kismet at startup |
| `alerts.ssidcanary.rule` | optional; its value, or else the label, is the rule name | `ssid` | stops Kismet at startup |

See [alert rates](/docs/readme/alerts/alerts/#alert-rates), [APSPOOF rules](/docs/readme/alerts/alerts/#apspoof-rules), [data sources](/docs/readme/datasources/datasources/#source-definitions) and [GPS](/docs/readme/gps/gps_intro/#configuring-gps-in-kismet).

#### Groups in an override

In an override file, such as `kismet_site.conf`:

| In the override | Result |
|---|---|
| `kismet.source.wlan1` and its options | adds the group to the sources defined before it |
| `kismet.source.wlan0.channels=1,6` | replaces only that option of the `wlan0` group defined earlier |
| `kismet.source.wlan0` or `kismet.source.wlan0=...` (with `=` or `+=`) | replaces the whole `wlan0` group defined earlier |
| `kismet.source=...` | replaces every source defined earlier, groups included |
| `kismet.source+=...` | adds a source |

The same holds for every grouped option.


