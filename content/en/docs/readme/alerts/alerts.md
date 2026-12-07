---
title: "Alerts"
description: ""
lead: ""
date: 2022-09-18T23:09:56-04:00
lastmod: 2022-09-18T23:09:56-04:00
images: []
menu:
  docs:
    parent: ""
    identifier: "alerts-a1fa807b249b9356aec185f87f9abcf2"
weight: 10
toc: true
---

Kismet can function as a WIDS (Wireless Intrusion Detection System) with alerts for stateless and stateful fingerprint and trend based monitoring. Kismet fingerprint alerts can trigger on known-hostile specific behavior such as attacks against wireless drivers, and trend-based monitors can detect unusual behavior over time, such as flooding and denial of service attacks.

Kismet can integrate with other tools via the live packet export REST API, the Kismet alert REST API, and via syslog and some SIEM tools.

Kismet is most effective as an IDS in stationary (ie, non-wardriving) capacity. Kismet WIDS functionality can be used in mobile and channel-hopping installations, but accuracy and coverage may suffer.

## Configuring alerts

### Alert rates

Kismet limits how often each alert can be raised, so a burst of matching packets doesn't flood the alert list, the logs and webhooks.  Each alert has two limits:

* `limit`: at most this many alerts of this type, then no more until a whole limit time unit has passed since the last one raised.  A limit of 0 turns the alert off.
* `burst`: at most this many alerts close together; the count starts again once a whole burst time unit has passed since the last one.  The burst unit can't be longer than the limit unit.

Each is a whole number and a time unit: `sec`, `min`, `hr` or `day` (or `second`, `minute`, `hour`).  A number alone is per minute.  An alert with no rate gets 10/min and 1/sec (ROOTUSER and SOURCEERROR have their own).  A rate Kismet can't read, or whose burst unit is longer than its limit unit, stops it at startup, even one a later line replaces.  Alerts held back by a limit are dropped, except DEVICERULE and ZIGBEEWEAKKEY, which keep a few.

Rates are set in `kismet_alerts.conf`, which lists every alert with a note on what raises it.  Each alert's rate is a group named by the alert, in any case, one value per line:

```
alerts.rate.apspoof.limit=10/min
alerts.rate.apspoof.burst=1/sec
```

To change one alert, set just the value to change in `kismet_site.conf`; the other keeps its shipped value:

```
alerts.rate.apspoof.limit=20/min
```

A group may only set `limit` and `burst`.  Its label is 1-64 letters, digits, `_` and `-`, starting with a letter or `_`; an alert whose name starts with a digit is named on the group's own line, with 1-64 of letters, digits, `_` and `-`: `alerts.rate.alert_1x=1X`.  A group line Kismet can't read (another option name, a bad label, an empty value) stops it at startup, as a bad rate does; the message names the file and line.  A group that sets a value twice in one file uses the last, with an error.

A rate can also be written on one line, as the alert name, the limit and the burst (`alert=` is the older name of `alerts.rate=`):

```
alerts.rate=APSPOOF,10/min,1/sec
```

Of all the lines that set one alert's rate, one-line or grouped, the one loaded last wins, and `kismet_site.conf` loads after `kismet_alerts.conf`.  A group takes a value it leaves out from the alert's one-line rate, or else the default.

| In kismet_site.conf | Result |
|---|---|
| `alerts.rate.apspoof.limit=20/min` | APSPOOF 20/min, with its shipped 1/sec burst; every other alert as shipped |
| `alerts.rate+=APSPOOF,20/min,2/sec` | APSPOOF 20/min, 2/sec; every other alert as shipped |
| `alerts.rate=APSPOOF,20/min,2/sec` | APSPOOF 20/min, 2/sec, and **every other alert back to the default**, including the ones `kismet_alerts.conf` turns off |

Grouped alert rates are new after 2026-10-R1.

### Disabling alerts

An alert is turned off with a limit and burst of 0:

```
alerts.rate.noclientmfp.limit=0/min
alerts.rate.noclientmfp.burst=0/sec
```

Some critical system alerts, such as those raised while loading configuration files, can not be disabled.

### APSPOOF rules

APSPOOF is raised when an access point advertises an SSID a rule matches, from a MAC address the rule doesn't allow.  A rule is a group named by the rule, one value per line:

* `ssid`: a regular expression (PCRE) found anywhere in the SSID: `Foobar` also matches `MyFoobar5G`.  Use `^` and `$` for the exact name, and `(?i)` for any case.  Required.  A Kismet built without PCRE never matches.
* `validmacs`: the MAC addresses allowed to advertise it, comma-separated; a masked address (`02:00:00:00:00:00/FF:FF:FF:00:00:00`) allows a range.  Required.

```
alerts.apspoof.rule.corp.ssid=^Corp WiFi$
alerts.apspoof.rule.corp.validmacs=02:00:00:00:00:01,02:00:00:00:00:02
```

Group values are taken whole, so they need no quotes.  A group may only set `ssid` and `validmacs`.  Its label names the rule in the alert, spelled as written, and is 1-64 letters, digits, `_` and `-`, starting with a letter or `_`; a rule name that can't be a label (anything but `:`) goes on the group's own line: `alerts.apspoof.rule.corp_guest=Corp Guest`.  A group line Kismet can't read (another option name, a bad label, an empty value) stops it at startup, and the message names the file and line.

A rule can also be written on one line, as `name:ssid=...,validmacs=...` (`apspoof=` is the older name of `alerts.apspoof.rule=`); there, quote any value with a comma:

```
alerts.apspoof.rule=Corp:ssid="^Corp WiFi$",validmacs="02:00:00:00:00:01,02:00:00:00:00:02"
```

A rule with no ssid, a regex that doesn't compile, or no or a bad `validmacs` address is ignored in either form, with an error naming the rule and line.  A group that sets `ssid` or `validmacs` more than once in a file uses the last value, with an error, and every value is checked: a bad one ignores the rule.  A one-line rule that repeats an option uses the first.

Rule names match in any case.  Of the rules with one name, one-line or grouped, the one loaded last wins (an ignored rule never does), and `kismet_site.conf` loads after `kismet_alerts.conf`.  A group isn't filled in from a one-line rule.  Rules are tried in the order they're defined (a group where its own line is, or where its first option in load order is), and the first that matches names the alert, so a rule from `kismet_site.conf` comes after every shipped rule, even one that replaces a shipped rule.

`kismet_alerts.conf` ships two example rules, `Foo1` and `Foo2`, as groups.

| In kismet_site.conf | Result |
|---|---|
| `alerts.apspoof.rule.Foo1.ssid=...` and `.validmacs=...` | replaces the shipped Foo1 rule; Foo2 stays and is tried first |
| `alerts.apspoof.rule.Foo1.ssid=...` alone | replaces only Foo1's ssid; its shipped validmacs stay |
| `alerts.apspoof.rule+=Mine:ssid=...,validmacs=...` | adds Mine after the shipped rules |
| `alerts.apspoof.rule=Mine:ssid=...,validmacs=...` | **replaces every shipped rule** |

Grouped rules are new after 2026-10-R1.

### SSIDCANARY rules

SSIDCANARY is raised when an SSID a rule matches is advertised, answered for in a probe response, or probed for.  A rule is a group with one option, an `ssid` regex as for APSPOOF:

```
alerts.ssidcanary.rule.guest.ssid=^Guest WiFi$
```

or on one line (`ssidcanary=` is the older name):

```
alerts.ssidcanary.rule=Guest:ssid="^Guest WiFi$"
```

Groups, rule names and which rule wins work as for APSPOOF.  Rule order doesn't matter: every canary rule that matches raises its own alert.  A canary whose regex doesn't compile is ignored at startup with an error (before 2026-10-R1 it was loaded and failed on every SSID frame).

### Other alert options

Some other alerts have additional configuration options.  These options are documented in `kismet_alerts.conf` and in the description of each alert.

## False positives

Kismet includes alerts for many theoretical attacks reported in research, as CVEs, etc.  

Many of these attacks rely on a combination of specific chipsets and drivers, and specific abuses of the Wi-Fi standard; as Wi-Fi evolves, what was previously an over-long packet element used to exploit a driver may become a commonly used field which needs extra data. 

Deprecated attacks in Kismet are typically disabled by default in the config file, but at times a new evolution or use of Wi-Fi will trigger an alert with a false positive.

*Generally* speaking, it is unlikely that most users will encounter cutting edge attacks in the wild.  Many things are possible - which is why Kismet provides the alerts - but often unlikely.  When given an unusual alert, consider taking the step of examining the PCAP log directly with a tool like [Wireshark](https://wireshark.org).

## Alerts on devices

After 2026-10-R1, alerts are linked to the devices they name, in each device's `kismet.device.base.alerts` record: how many alerts the device sent, how many only named it, their names, classes, and highest severity, and when the last one came.  The device which sent an alert is its source, or its BSSID when it has no source.  Alerts which only name a device, such as the victim of a deauthentication attack, are counted apart, since a spoofed attack can claim to come from the device it attacks.

[Device rules](/docs/readme/configuring/device_rules/#alerts) can match on them, and the shipped `alerts` [baseline filter](/docs/readme/configuring/baseline/#shipped-filters) takes devices which send alerts out of the baseline.

## Packets around an alert

After 2026-10-R1, the packets around an alert can be downloaded as a pcapng from the [kismetdb log](/docs/readme/logging/kismetdb/#alert-packet-downloads), from the alert's details in the web UI or through the [alerts API](/docs/api/alerts/).  The download is centred on the packet which raised the alert (or the alert's time, when no packet raised it), and holds either the packets to or from the addresses the alert names, or every packet in that time.  Read-only logins and API keys can download them.

It needs the kismetdb log with packet logging and the packet time index on (the defaults), and only alerts still in the alert backlog (`alerts.backlog`, formerly `alertbacklog`) can be found.

## Alerts

{{< kismet_alert_list >}}

