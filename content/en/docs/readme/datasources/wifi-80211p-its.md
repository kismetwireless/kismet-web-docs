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

OCB frames are captured with a [Linux Wi-Fi](/docs/readme/datasources/wifi-linux/) source in monitor mode, on an interface whose driver can tune 10MHz channels at 5.9GHz.  Few drivers do; see [custom channels](/docs/readme/datasources/wifi-linux/#custom--non-standard-channels).  The driver and the regulatory domain must both allow the frequencies.  10MHz channels are never found automatically, and must be listed with `channels=` or `add_channels=`; give them by frequency, since some of the channel numbers are also 4.9GHz channel numbers in Kismet.  For example, for the ITS-G5 control channel at 5900MHz:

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
| `its.device.cam_packets`, `denm_packets`, `mapem_packets`, `spatem_packets`, `ivim_packets`, `cpm_packets`, `vam_packets` | Packets of the station's own to the BTP ports of these messages (2001, 2002, 2003, 2004, 2006, 2009, 2018) |
| `its.device.other_packets` | Packets of the station's own to other BTP ports, or without a BTP header |
| `its.device.last_denm` | The newest DENM the station sent, below; absent until one decodes |

The station type is taken from, in order: the basic container of the station's CAMs, a DENM the station originated itself (not one it repeats for another station), then the station type field of its GeoNetworking address.  A lower source never replaces a type from a higher one, and an unknown type never replaces a known one.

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

`detection_time` and `reference_time` are ETSI `TimestampIts` values: milliseconds since 2004-01-01 00:00:00 UTC, not unix time.  The event position is where the reported event is, not where the station is, and is never used as the station's location.

### Reported location

With `dot11.its.reported_location`, the position, speed, and heading an ITS station sends in the source position vector of its own GeoNetworking packets become its [reported location](/docs/readme/gps/gps_intro/) (`kismet.device.base.reported_location`), and the altitude from its CAMs is added when there is one.  The device location is still where Kismet was when it heard the station.

Positions out of range, or exactly 0, 0, are ignored, and a packet older than one already applied doesn't move the station back.  A station which sends a heading out of range has no heading: `kismet.common.location.heading_valid` is left out of its location, rather than showing a heading of 0.

These are the station's own claims.  Kismet doesn't check the signatures of secured packets.

Positions count toward the [receiver range](/docs/readme/configuring/receiver_range/) as the kind `ITS`, with a limit of 5km.

## What is decoded

Kismet decodes, with bounded decoders written for these messages:

* The GeoNetworking basic, common, and extended headers, and the BTP header.  Only the source position vector is decoded.
* Secured packets in a signed or unsecured IEEE 1609.2 envelope, as far as their payload.  Signers, certificates, and signatures are not parsed or checked.  Encrypted packets aren't read.
* For the station's own packets on the ports above, the ITS PDU header (protocol version, message id, station id).
* CAMs, versions 1 and 2: the basic container (station type, reference position and altitude) and the heading and speed of the high frequency container.
* DENMs, versions 1 and 2: the management container (action id, detection and reference time, termination, event position, station type) and the cause and sub cause of the situation container.

This is not a full ASN.1 decoder: only these leading fields are read.  When a container carries extension data from a newer version of a standard, Kismet keeps what it read and stops there.  Other messages (MAPEM, SPATEM, IVIM, CPM, VAM) are counted, not decoded.

Nothing is decoded with `dot11.hide_data` on; OCB stations are still shown as `Wi-Fi OCB` devices.

## Spoofing

The transmitter address of an OCB frame is chosen by the sender, so a forged frame can name an access point or client Kismet already knows, and try to plant a position or ITS station record on it.  OCB frames from the address of a device already seen as an access point, client, WDS or ad-hoc peer, or bridged device are ignored, and raise the [DOT11OCBSPOOF](/docs/readme/alerts/alerts/#dot11ocbspoof) alert.

A station which is later seen as one of these is no longer an ITS station: its `its.device` record and reported location are dropped, its device type follows its new role, and DOT11OCBSPOOF is raised (except when the role comes from an S1G beacon or a Wi-Fi scan report).  Rows already written to the [kismetdb log](/docs/dev/kismetdb/) before that keep the positions the forged frames claimed.

The counts of both since the server started are in the [ITS status](/docs/api/wifi_dot11/) endpoint, `/phy/phy80211/its/status`, as `dot11.its.ignored_infra` and `dot11.its.revoked`.

## WiGLE

OCB stations aren't networks, and their addresses can be anyone's, so the WiGLE CSV log and `kismetdb_to_wiglecsv` skip OCB frames.

## Web UI

The device list has an *ITS Type* column, in the *ITS* group under *Choose columns*, with the station type name; its tooltip shows where the type came from.  It can be filtered on as `itstype` or `its_type`.

## Options

The options are in `kismet_80211.conf`; as with other options, changes are best made in [kismet_site.conf](/docs/readme/configuring/configfiles/#customizing-configs-with-kismet_siteconf).

{{<configopt dot11.its.decode true false>}}
Decode the GeoNetworking packets in unencrypted OCB data frames, and show ITS stations.  On by default.  Not with `dot11.hide_data`.
{{</configopt>}}

{{<configopt dot11.its.reported_location true false>}}
Use the position, speed, and heading ITS stations send as their reported location (map, logs, KML and GPX).  On by default.
{{</configopt>}}

{{<configopt dot11.views.its true false>}}
Keep the `phydot11_its` device view of ITS stations.  On by default; needs `dot11.its.decode`.
{{</configopt>}}
