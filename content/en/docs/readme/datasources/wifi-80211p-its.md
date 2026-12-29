---
title: "Wi-Fi: 802.11p / ITS-G5"
description: ""
lead: ""
date: 2026-12-21T17:30:00-05:00
lastmod: 2026-12-21T17:30:00-05:00
images: []
menu:
  docs:
    parent: ""
    identifier: "wifi-80211p-its-a6753cded680715422e789d60d39d9fb"
weight: 147
toc: true
---

Added: `after 2026-10-R1`

802.11p is the 802.11 mode for vehicle communication, now part of 802.11 as *outside the context of a BSS* (OCB): stations send to each other directly, without an access point, association, or authentication.  ITS-G5 is the European vehicle and roadside system built on it (ETSI EN 302 663), using 10MHz channels in the 5.9GHz band.  ITS-G5 stations send GeoNetworking packets, which carry the sender's position, and ITS messages on top of them, such as CAMs (Cooperative Awareness Messages, sent several times a second by vehicles and roadside units) and DENMs (Decentralized Environmental Notification Messages, which report events such as a hazard or a stopped vehicle).

This is not a separate data source.  Kismet decodes OCB frames from any Wi-Fi source, including pcap files, and ITS-G5 is part of the Wi-Fi phy.

## Capturing

OCB frames are captured with a [Linux Wi-Fi](/docs/readme/datasources/wifi-linux/) source in monitor mode, on an interface whose driver can tune 10MHz channels at 5.9GHz.  Few drivers do; see [custom channels](/docs/readme/datasources/wifi-linux/#custom--non-standard-channels).  The driver and the regulatory domain must both allow the frequencies.

For the European channels, add `its=eu` to the source:

```
source=wlan0:its=eu
```

The source then uses the 10MHz channels at 5860, 5870, 5880, 5890, 5900, 5910, and 5920MHz (channels 172 to 184) which the interface can tune, and stays on the ITS-G5 control channel at 5900MHz (180) unless it's told to hop.  When the driver or the regulatory domain doesn't allow the channels, the source doesn't open, and the error says what is missing.  See the [`its` option](/docs/readme/datasources/wifi-linux/#its-59ghz-vehicle-channels).

Without `its=`, 10MHz channels are never found automatically, and must be listed with `channels=` or `add_channels=`; give them by frequency, since some of the channel numbers are also 4.9GHz channel numbers in Kismet:

```
source=wlan0:channels="5900W10"
```

Kismet only receives.  Transmitting in the ITS bands is regulated, and Kismet never sends there.

A frame is taken as OCB from the frame alone: a data frame, or a Timing Advertisement management frame, with neither DS bit set and the wildcard BSSID (`ff:ff:ff:ff:ff:ff`) in address 3.  The frequency isn't checked, since test setups and SDRs use OCB outside the 5.9GHz band.

## Devices

Stations sending OCB frames, and stations unicast OCB frames are sent to, are shown as `Wi-Fi OCB` devices.

With `dot11.its.decode`, the GeoNetworking header of unencrypted OCB data frames is decoded.  A station whose own GeoNetworking packets decode becomes an ITS station, with an `its.device` record, and its device type follows the station type it sends:

| Device type | ETSI station types |
| ----------- | ------------------ |
| `ITS Vehicle` | moped, motorcycle, passenger car, bus, light truck, heavy truck, trailer, special vehicle, tram, agricultural |
| `ITS VRU` | pedestrian, cyclist, light VRU vehicle, animal |
| `ITS Roadside Unit` | roadside unit |
| `ITS Station` | unknown or reserved |

A packet is the station's own when the GeoNetworking address in its source position vector names the 802.11 transmitter and it hasn't been forwarded.  Packets a station relays for other stations are only counted on that station, if it is already known; the station they came from never becomes a device from them.

ITS stations are listed in the `phydot11_its` [device view](/docs/api/wifi_dot11/), when `dot11.views.its` is on.

### ITS station fields

`its.device` holds:

| Field | Contents |
| ----- | -------- |
| `its.device.last_time` | Time of the newest GeoNetworking packet from the station |
| `its.device.station_id` | ITS station id from the header of the station's own CAMs; absent until a CAM decodes.  A station id may be a pseudonym which changes over time. |
| `its.device.station_type` | ETSI station type number (0 unknown, 15 roadside unit) |
| `its.device.station_type_name` | Station type name, such as `passenger car` or `roadside unit`; `reserved` for numbers above 15 |
| `its.device.station_type_source` | Where the station type came from: `cam`, `denm`, or `gn` |
| `its.device.gn_mid` | MID of the station's GeoNetworking address (normally its 802.11 address) |
| `its.device.gn_manual` | The GeoNetworking address is manually configured |
| `its.device.gn_packets` | GeoNetworking packets sent, its own and relayed |
| `its.device.secured_packets` | GeoNetworking packets in an IEEE 1609.2 envelope |
| `its.device.undecoded_secured` | Secured packets which couldn't be read (encrypted, or other envelope forms) |
| `its.device.forwarded_packets` | Packets of other stations the station relayed |
| `its.device.parse_errors` | Packets whose GeoNetworking headers, or whose CAM or DENM, didn't decode (cut short, a value out of range, or a message id which doesn't belong to its port) |
| `its.device.misplaced_cams` | CAMs whose contents were ignored, because their position is over 1km from the sender position in the same packet |
| `its.device.cam_packets`, `denm_packets`, `mapem_packets`, `spatem_packets`, `ivim_packets`, `cpm_packets`, `vam_packets` | Packets of the station's own to the BTP ports of these messages (2001, 2002, 2003, 2004, 2006, 2009, 2018) |
| `its.device.other_packets` | Packets of the station's own to other BTP ports, or without a BTP header |
| `its.device.last_denm` | The newest DENM the station sent, below; absent until one decodes |

The station type is taken from, in order: the basic container of the station's CAMs, a DENM the station originated itself (not one it repeats for another station), then the station type field of its GeoNetworking address.  A lower source never replaces a type from a higher one, and an unknown type never replaces a known one.

A CAM carries a position of its own.  When it is over 1km from the sender position in the packet's GeoNetworking header, the station id, station type, and altitude in the CAM are ignored, and it is counted in `its.device.misplaced_cams`.  Some stacks send such CAMs, with contents which don't match the station.  The position, speed, and heading in the header are still used.

`its.device.last_denm` holds:

| Field | Contents |
| ----- | -------- |
| `its.denm.last_time` | Time the DENM was received |
| `its.denm.action_station_id`, `its.denm.action_sequence` | The action id: the station which detected the event, and the event's sequence number |
| `its.denm.detection_time` | When the event was detected |
| `its.denm.reference_time` | When the DENM was generated |
| `its.denm.termination` | `0` an event, `1` its cancellation, `2` its negation |
| `its.denm.event_position_valid` | The event position is known |
| `its.denm.event_lat`, `its.denm.event_lon` | Event position |
| `its.denm.station_type` | Station type of the originating station |
| `its.denm.cause_valid` | The cause and sub cause decoded |
| `its.denm.cause`, `its.denm.subcause` | Event cause and sub cause codes; in version 2 DENMs, `cause` is the CauseCodeChoice alternative |
| `its.denm.validity_duration` | Seconds the event is valid from its detection time; 600 when the DENM leaves it out |

`detection_time` and `reference_time` are ETSI `TimestampIts` values: milliseconds since 2004-01-01 00:00:00 UTC, not unix time.  The event position is where the reported event is, not where the station is, and is never used as the station's location.

### Reported location

With `dot11.its.reported_location`, the position, speed, and heading an ITS station sends in the source position vector of its own GeoNetworking packets become its [reported location](/docs/readme/gps/gps_intro/) (`kismet.device.base.reported_location`), and the altitude from its CAMs is added when there is one.  The device location is still where Kismet was when it heard the station.

Positions out of range, or exactly 0, 0, are ignored, and a packet older than one already applied doesn't move the station back.  A station which sends a heading out of range has no heading: `kismet.common.location.heading_valid` is left out of its location, rather than showing a heading of 0.

These are the station's own claims.  Kismet doesn't check the signatures of secured packets.

Positions count toward the [receiver range](/docs/readme/configuring/receiver_range/) as the kind `ITS`, with a limit of 5km.

## Hazard warnings

A DENM warns of an event, such as an accident, roadworks, or a stopped vehicle, and is repeated until the event's validity runs out.  Kismet tracks the DENMs stations send as hazard warnings, one for each action id (the station which detected the event and its sequence number), whichever station repeats it.

A warning is `active` until it ends, as:

| State | Why |
| ----- | --- |
| `cancelled` | The station which detected the event cancelled it |
| `negated` | Another station reported that the event is over |
| `expired` | Its validity ran out |
| `revoked` | The station which sent it was dropped as [spoofed](#spoofing) |
| `evicted` | The warning table was full, and it was the least recently heard |

Signatures aren't checked, so any station can cancel or negate a warning; `terminated_by` shows which one did.  An ended warning is kept for a minute, so late repeats don't bring it back.  A DENM whose validity had already ended when it was sent (one replayed on the air) isn't tracked, and ends the warning it updates.  A DENM whose times are more than a minute ahead of when it was heard isn't tracked either.  Each station can have started at most 32 of the warnings kept.

Expiry follows the newest packet time heard, rather than the server's clock, so a replayed capture expires its warnings as it plays.  Mixing a pcap replay with live capture moves that clock to the newest packets, so the older stream's warnings end as soon as they're heard.  Packets from a source whose clock runs ahead of the server count as heard at the server's time.

The active warnings are served by [`/phy/phy80211/its/hazards.json`](/docs/api/wifi_dot11/), and each new, changed, or ended warning is sent on the [event bus](/docs/api/eventbus/) as `DOT11_ITS_HAZARD`.  A warning is `changed` when its cause, sub cause, or validity changes, or its event position moves more than 50 meters.

| Field | Contents |
| ----- | -------- |
| `its.hazard.action_station_id`, `its.hazard.action_sequence` | The action id |
| `its.hazard.state` | `active`, or how it ended, above |
| `its.hazard.cause_valid`, `its.hazard.cause`, `its.hazard.subcause` | As in `its.denm` |
| `its.hazard.event_position_valid`, `its.hazard.event_lat`, `its.hazard.event_lon` | Event position |
| `its.hazard.detection_time` | When the event was detected (`TimestampIts`) |
| `its.hazard.reference_time` | When the newest DENM applied was generated, the cancelling or negating one once it ended (`TimestampIts`) |
| `its.hazard.validity_duration` | Seconds the event is valid from its detection time |
| `its.hazard.first_time`, `its.hazard.last_time` | When the warning was first and last heard (unix time) |
| `its.hazard.end_time` | When the warning ends, or ended (unix time, on the packet clock above) |
| `its.hazard.station_key`, `its.hazard.station_mac` | Device key and address of the station which sent the newest DENM |
| `its.hazard.station_type` | That station's ETSI station type |
| `its.hazard.station_position_valid`, `its.hazard.station_lat`, `its.hazard.station_lon` | That station's own position when it sent the DENM |
| `its.hazard.terminated_by` | Address of the station which cancelled or negated it, `00:00:00:00:00:00` if none |
| `its.hazard.revision` | Changes to the cause, sub cause, validity, or position so far |

Warnings are kept in memory only, and need `dot11.its.decode`; `dot11.its.hazards_max` sets how many.

## What is decoded

Kismet decodes, with bounded decoders written for these messages:

* The GeoNetworking basic, common, and extended headers, and the BTP header.  Only the source position vector is decoded.
* Secured packets in a signed or unsecured IEEE 1609.2 envelope, as far as their payload.  Signers, certificates, and signatures are not parsed or checked.  Encrypted packets aren't read.
* For the station's own packets on the ports above, the ITS PDU header (protocol version, message id, station id).
* CAMs, versions 1 and 2: the basic container (station type, reference position and altitude) and the heading and speed of the high frequency container.
* DENMs, versions 1 and 2: the management container (action id, detection and reference time, termination, event position, validity duration, station type) and the cause and sub cause of the situation container.

This is not a full ASN.1 decoder: only these leading fields are read.  When a container carries extension data from a newer version of a standard, Kismet keeps what it read and stops there.  Other messages (MAPEM, SPATEM, IVIM, CPM, VAM) are counted, not decoded.

Nothing is decoded with `dot11.hide_data` on; OCB stations are still shown as `Wi-Fi OCB` devices.

## Spoofing

The transmitter address of an OCB frame is chosen by the sender, so a forged frame can name an access point or client Kismet already knows, and try to plant a position or ITS station record on it.  OCB frames from the address of a device already seen as an access point, client, WDS or ad-hoc peer, or bridged device are ignored, and raise the [DOT11OCBSPOOF](/docs/readme/alerts/alerts/#dot11ocbspoof) alert.

A station which later sends frames as one of these is no longer an ITS station: its `its.device` record and reported location are dropped, its device type and channel follow its new role, and DOT11OCBSPOOF is raised (except when the role comes from an S1G beacon or a Wi-Fi scan report).  After 2026-10-R1, only frames the station sends change its role; frames sent to it, or which name its address as a network, don't.  Rows already written to the [kismetdb log](/docs/dev/kismetdb/) before that keep the positions the forged frames claimed.

The counts of both since the server started are in the [ITS status](/docs/api/wifi_dot11/) endpoint, `/phy/phy80211/its/status`, as `dot11.its.ignored_infra` and `dot11.its.revoked`.

## Unsigned messages

Deployed ITS-G5 stations sign their CAMs and DENMs, and receivers ignore messages which aren't signed.  With `dot11.its.alert_unsigned`, Kismet raises the [DOT11ITSUNSIGNED](/docs/readme/alerts/alerts/#dot11itsunsigned) alert once for each station which sends one.  Kismet only looks for the signed envelope; it doesn't check signatures, so a message without this alert isn't known to be genuine.

## WiGLE

OCB stations aren't networks, and their addresses can be anyone's, so the WiGLE CSV log and `kismetdb_to_wiglecsv` skip OCB frames.

## Web UI

The device list has an *ITS Type* column, in the *ITS* group under *Choose columns*, with the station type name; its tooltip shows where the type came from.  It can be filtered on as `itstype` or `its_type`, with short names for the types: `car`, `truck`, `bus`, `tram`, `moped`, `motorcycle`, `bike`, `pedestrian`, `vru`, `rsu`, `special`, `trailer`, and `agri`, as in `itstype == truck`.  The *ITS Station ID* column shows the station id, and can be filtered on as `stationid`; `stationid ~ 23` finds ids with those digits anywhere (see [filters](/docs/readme/webui/webui_filters/)).

The map has an *ITS stations* layer, drawn where the stations say they are, with an icon and color for vehicles, road users, roadside units, and stations of unknown type, and moving vehicles pointing where they're heading.  While there are active hazard warnings, a *Hazard warnings* overlay draws each one at its event position, or at the sending station when it has none, with a sign for its kind of cause and a dashed line to the station which sent it; pointing at a warning shows its cause, when it ends, and who sent it, and clicking it opens the sending station.  Both have a legend, which the button under the zoom buttons hides and shows.  The warnings are what the stations sent, unchecked.

## Options

The options are in `kismet_80211.conf`; as with other options, changes are best made in [kismet_site.conf](/docs/readme/configuring/configfiles/#customizing-configs-with-kismet_siteconf).

{{<configopt dot11.its.decode true false>}}
Decode the GeoNetworking packets in unencrypted OCB data frames, and show ITS stations.  On by default.  Not with `dot11.hide_data`.
{{</configopt>}}

{{<configopt dot11.its.reported_location true false>}}
Use the position, speed, and heading ITS stations send as their reported location (map, logs, KML and GPX).  On by default.
{{</configopt>}}

{{<configopt dot11.its.alert_unsigned true false>}}
Raise the [DOT11ITSUNSIGNED](#unsigned-messages) alert when a station sends a CAM or DENM without a signature.  Off by default, since test sites often send everything unsigned, and stations change their address from time to time and then count as new ones.  Needs `dot11.its.decode`.
{{</configopt>}}

{{<configopt dot11.views.its true false>}}
Keep the `phydot11_its` device view of ITS stations.  On by default; needs `dot11.its.decode`.
{{</configopt>}}

{{<configopt dot11.its.hazards_max count>}}
The most [hazard warnings](#hazard-warnings) kept at once, up to 65536, at about 200 bytes each; when the table is full, the least recently heard active warning is dropped.  0 turns warning tracking off.  1024 by default.  Needs `dot11.its.decode`.
{{</configopt>}}
