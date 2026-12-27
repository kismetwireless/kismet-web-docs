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

A rule with no ssid, a regex that doesn't compile, or no or a bad `validmacs` address is ignored in either form, with an error naming the rule and line.

After 2026-10-R1, `ssid` regexes, for APSPOOF and SSIDCANARY, are held to the [regex limits](/docs/api/command_param/#regex-limits) of the REST filters, as are `uav.match` SSID patterns.  A rule whose pattern is over 4096 bytes or nests groups over 32 deep is ignored at startup, with an error saying the ssid "isn't a valid regular expression within the regex limits (4096 bytes, groups nested 32 deep)"; such a `uav.match` line is skipped with an error.  An SSID whose match hits the backtracking, depth, or heap limit is taken as not matching, so a costly pattern can't stall packet handling; at most once a minute an `ERROR` line gives the number of such SSIDs, never the SSIDs themselves.  A group that sets `ssid` or `validmacs` more than once in a file uses the last value, with an error, and every value is checked: a bad one ignores the rule.  A one-line rule that repeats an option uses the first.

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

## Truncated frames

Some captures keep only the start of each frame: a capture snap length, or a sensor or pcap file that trims frames.  A beacon cut on an element boundary still parses cleanly, but the elements past the cut are unknown, not missing.

After 2026-10-R1, beacons and probe responses captured shorter than they were sent no longer raise [CRYPTODROP](#cryptodrop), [ADVCRYPTCHANGE](#advcryptchange) or [DOT11D](#dot11d), and no longer reset a network's encryption, management frame protection, WPS, country or rate to what the shortened frame shows; elements which were captured still update the network.  A frame short only by its FCS, and a frame over 4096 bytes, count as complete.

Kismet can only tell a frame was cut when the capture reports its original length.  Pcap files and most sources do; a source which trims frames without reporting it makes them look complete.  The same applies to the alerts below which judge a missing element and need the whole frame, such as [OWEASSOCCRASH](#oweassoccrash) and [WPSASSOCBYPASS](#wpsassocbypass).

## MediaTek mt_wifi (SAEnguine)

After 2026-10-R1, Kismet raises alerts for the attacks on MediaTek's proprietary `mt_wifi` access point driver published in the [SAEnguine](https://subjective.work/blog/saenguine/en.html) research.  `mt_wifi` is used in many routers and access points built on MediaTek chips; the research shows requests which crash it, take a station past its WPA2 and WPA3 security, and remove clients, even ones using management frame protection.

| Alert | What it reports |
|---|---|
| [CLIENTREMOVAL](#clientremoval) | an authentication frame naming an algorithm the network doesn't support, which removes the named client |
| [EAPOLSTAINVALID](#eapolstainvalid) | an EAPOL-Key frame from a station no supplicant sends, such as the message 3 which crashes the access point |
| [FOURADDREAPOL](#fouraddreapol) | an unprotected 4-address EAPOL frame naming another client, which removes it |
| [MTWIFIACTIONLEN](#mtwifiactionlen), [MTWIFIFRAG](#mtwififrag), [MTWIFIIELEN](#mtwifiielen) | action frames, fragments and elements shaped for the memory-safety bugs |
| [OWEASSOCCRASH](#oweassoccrash) | an OWE association request without its key, which crashes the access point |
| [RADARREPORT](#radarreport) | an unprotected radar report, which can push a DFS access point off its channel |
| [SAEASSOCNOMFP](#saeassocnomfp) | an SAE association request without management frame protection, the first step of the zero-PMK attack |
| [UNPROTDATARSN](#unprotdatarsn) | unencrypted data into a WPA2/WPA3 network, delivered before the handshake (CVE-2025-20674); off by default |
| [UNPROTROBUSTACTION](#unprotrobustaction) | an unprotected error-bit action frame, which bypasses management frame protection |
| [WPSASSOCBYPASS](#wpsassocbypass) | an association request with a WPS element, which skips the network's security |

[LONGSSID](#longssid) also covers the long SSIDs in neighbor report requests.

Each alert is decided from a single frame, together with what the network advertises in its last complete, cleanly parsed beacon.  A channel-hopping source misses frames, so it may miss an attack, but a missed frame never raises an alert.  Each alert says the frame is likely an attack, not proven, and whether the capture validated the frame's FCS.

Some attacks and forms can't be told from a single frame, and aren't reported:

* A WPS element with valid attributes and no RSN element, sent to a WPA2 network whose beacons advertise WPS: that is what a real WPS enrollee sends.
* An open system authentication sent to another network on the same access point, which also removes the client.
* The zero-PMK handshake itself; its first step, [SAEASSOCNOMFP](#saeassocnomfp), and the login that follows, [SAEOPENLOGIN](#saeopenlogin), are reported.
* The stale SAE attack, which pairs an authentication with a later association; channel-hopping sources can't judge such a pair reliably.
* The protected (CCMP) form of the 4-address EAPOL frame.
* Crashes and reboots of the access point.
* Error-bit action frames carrying actions an access point starts, which legitimate stations return (see [UNPROTROBUSTACTION](#unprotrobustaction)).
* Refusals other than a missing management frame protection capability, if they also leave SAE on the station's record (see [SAEASSOCNOMFP](#saeassocnomfp)).
* Action frames with an HT Control field (CVE-2025-20711): the research gives no field to check.
* A different address 3: every check of a frame from a station to its access point needs the frame addressed to the access point in both address 1 and address 3.  If `mt_wifi` finds the network by address 1 alone, a frame with another address 3 evades them all.

Forged beacons can also quiet some alerts.  One forged, complete beacon from the access point's address replaces what Kismet knows about the network, which can quiet [CLIENTREMOVAL](#clientremoval), the one-AKM case of [SAEASSOCNOMFP](#saeassocnomfp), and the [WPSASSOCBYPASS](#wpsassocbypass) reasons which depend on the network (and, with a Wi-Fi Direct element, the WPA3 RSN reason too).  The downgrade in such a beacon probably raises [CRYPTODROP](#cryptodrop) or [ADVCRYPTCHANGE](#advcryptchange).  Forged probe responses can't do this: once Kismet has seen a beacon, probe responses don't change what it knows about the network's security.

## MediaTek mt_wifi (PiSKuit)

After 2026-10-R1, Kismet also raises alerts for the follow-up attacks on `mt_wifi` published in the [PiSKuit](https://subjective.work/blog/piskuit/en.html) research, which work on firmware with the SAEnguine fixes.

| Alert | What it reports |
|---|---|
| [ASSOCSSIDMISMATCH](#assocssidmismatch) | an association request naming an SSID the access point never named, which removes the client from the access point's other network |
| [MULTIAKMASSOC](#multiakmassoc) | an association request, or its copy in handshake message 2, listing several AKM suites, which can log in with an all-zero key |
| [OWEDHBADPOINT](#owedhbadpoint) | an OWE public key with no point on its curve, which hangs the access point until it's power cycled |
| [SAEOPENLOGIN](#saeopenlogin) | open authentication followed by an SAE association with no SAE exchange: the all-zero PMK login |

[MTWIFIIELEN](#mtwifiielen) also covers a request with more than one OWE key.  [OWEASSOCCRASH](#oweassoccrash) and [SAEASSOCNOMFP](#saeassocnomfp) now cover requests with one AKM suite; several raise [MULTIAKMASSOC](#multiakmassoc).

[SAEOPENLOGIN](#saeopenlogin) pairs two frames a few milliseconds apart on one channel, so a channel-hopping source rarely splits them; it may still miss an attack, and missing every SAE frame of a real login can raise it falsely.

## Alerts

{{< kismet_alert_list >}}

