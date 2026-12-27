---
title: "REST-like API"
description: ""
lead: ""
date: 2022-10-10T19:53:38-04:00
lastmod: 2022-10-10T19:53:38-04:00
images: []
menu:
  docs:
    parent: ""
    identifier: "rest_like-5edfafb37ea8541854db41cf9888d6e9"
weight: 10
toc: false
---

Kismet uses a REST-like interface for the embedded webserver, which provides data and accepts commands.

Kismet attempts to provide sane and consistent endpoints.

Many Kismet endpoints support both a basic `GET` implementation, and a more complex `POST` implementation which accepts filtering, optimization, and more.

Kismet can serialize the endpoint data to multiple formats; whenever possible, an endpoint will support all output formats. 

The default output format is basic JSON, but additional transformations of the JSON data are available, including optimization for streamed processing, field renaming, and human-readable formatting for learning and investigating data.

As of `2019-04-git`, Kismet requires a login on ALL endpoints, excluding:

* `/system/user_status`
* `/session/check_login` 
* `/session/check_session`
* `/session/check_setup_ok`

## Errors

After 2026-10-R1, endpoints answer errors with these statuses:

| Status | When |
| ---    | ---- |
| `400`  | A malformed value in the path or request, such as a device key, MAC address, UUID, number, or timestamp which doesn't parse, or a field the endpoint refuses; or a request the HTTP parser can't read |
| `404`  | A well-formed key or UUID which matches nothing, such as an unknown device or datasource |
| `409`  | A request which conflicts with the current state: opening or resuming a source which is already running, pausing one which is already paused, or an ADSB proxy UUID already in use |
| `413`  | A request body larger than the endpoint accepts; 100000 bytes unless the endpoint allows more |
| `431`  | Request headers larger than 8KB, or a single header field too large to read |
| `500`  | Any other fault in the endpoint |

`400`, `404`, and `409` replies are a short, fixed `text/plain` message which never repeats the value from the request.  Other `500` replies carry the start of the error, as printable text of at most 512 bytes.

A websocket endpoint checks its parameters before the upgrade, so a bad parameter gets a plain HTTP `400`, `404`, or `409` reply instead of a dropped connection.

A request the HTTP parser can't read, such as a bad start line, header, or chunk, gets a short `400` page with fixed text which doesn't repeat the request; before, the connection was closed without a reply.  A timeout or a client closing early still closes the connection without a reply.

After that `400`, a `413`, or a `431` the server reads and drops the rest of the request, up to 4MB or 1 second, before closing, so a client still sending it gets the reply.
