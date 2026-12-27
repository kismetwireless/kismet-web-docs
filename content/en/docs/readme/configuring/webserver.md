---
title: "Webserver"
description: ""
lead: ""
date: 2022-08-23T21:43:28-04:00
lastmod: 2022-08-23T21:43:28-04:00
images: []
menu:
  docs:
    parent: ""
    identifier: "webserver-d2f2f9c23438c20d8feaa349557271b9"
weight: 40
toc: true
---

Kismet integrates a webserver which serves the web-based UI and data to external clients.

Kismet does not have a default username or password.  *The first time Kismet is run* the web UI will require the creation of a user and password.

The password is stored in `~/.kismet/kismet_httpd.conf` which is in the home directory of **the user which started Kismet**.

After 2026-10-R1, the username and password can each be up to 256 characters, and can't contain control characters or start or end with a space.  Kismet only reads the username and password from this file; `include` and override lines in it are ignored.

You will need this password to log into Kismet in the future, and to give scripts and tools which need administrative access to Kismet the login.

The webserver is configured via the `kismet_httpd.conf` file.  These options may be included in the base kismet.conf file, but are broken out for clarity.  We recommend you use `kismet_site.conf` to make changes to the configuration.

HTTP configuration options:

{{<configopt httpd_username username>}}
Set a global, fixed username.  This overrides any per-user login information in `~/.kismet/kismet_httpd.conf`.  This can be used to set a fixed password during deployment, for instance via `kismet_site.conf` overriding.  If `httpd_username=` is specified, `httpd_password=` *must* also be provided. 
{{</configopt>}}


{{<configopt httpd_password password>}}
Set a global, fixed password.  This overrides any per-user login information in `~/.kismet/kismet_httpd.conf`.  This can be used to set a fixed password during deployment, for instance via `kismet_site.conf` overriding. It is generally preferred to keep the username and password in the per-user configuration file, however they may also be set in the global config.
{{</configopt>}}


{{<configopt httpd_allow_cors true false>}}
Enable cross-origin resource sharing (CORS). To access the REST API from a web app hosted on a different origin (domain, protocol, or port) to the Kismet webserver this option needs to be set to true. The `http_allowed_origin` option will also need to be configured to pass CORS. 
{{</configopt>}}


{{<configopt httpd_allowed_origin "http://origin.url">}}
Sets the webserver `Access-Control-Allow-Origin` response header. The origin is the full address of the server hosting your web app including protocol and port number. Because [nearly all Kismet REST endpoints require authentication](/docs/api/rest_like/) an actual origin, not a `*` wildcard, should be specified to meet the CORS specification. The `httpd_allow_cors` option is also required to enable CORS cross-site requests. 
{{</configopt>}}

{{<configopt httpd_port port>}}
Sets the port for the webserver to listen to.  By default, this is port 2501, the port traditionally used by the Kismet client/server protocol. Kismet typically should not be started as root, so will not be able to bind to ports below 1024.  If you want to run Kismet on, for instance, port 80, this can be done with a proxy or a redirector, or via DNAT rewriting on the host. 
{{</configopt>}}

{{<configopt httpd_bind_address "a.b.c.d">}}
Added `2019-03`

Typically Kismet listens on all interfaces; To restrict Kismet to a single interface (such as the loopback address), set the address in the `httpd_bind_address` option.  To restrict binding to the loopback interface only, use `httpd_bind_address=127.0.0.1`.
{{</configopt>}}

{{<configopt httpd_uri_prefix "/prefix">}}
Added `2019-03`

Sets the URI prefix - this prefix is an optional lead-in value to all the existing URIs in Kismet which allows it to be run via a HTTP proxy such as nginx.  For example, setting a httpd_uri_prefix of `/kismet/` would allow proxying from the `/kismet/` directory of a nginx server. 
{{</configopt>}}

{{<configopt httpd_home "/path/to/httpd/data">}}
Path to static content web data to be served by Kismet.  This is typically set automatically to the directory installed by Kismet in the installation prefix. Typically the only reason to change this directory is to replace the Kismet web UI with alternate code or when doing development on the Kismet UI so that changes can be immediately reflected.
{{</configopt>}}

{{<configopt httpd_max_connections count>}}
After 2026-10-R1.  The most HTTP connections open at once, by default `512`.  Each open connection, including each web UI websocket, holds a thread and a socket until it closes; connections over the limit are refused at once.  `0` turns the limit off.

A new connection has 10 seconds to send its first request.  A request may carry up to 256 query and form variables and 180 cookies; one with more is answered with a `400`.  When the server can't start a thread for a request, it answers `503`; try again shortly.
{{</configopt>}}

{{<configopt httpd_max_connections_per_ip count>}}
After 2026-10-R1.  The most HTTP connections open at once from one client address, by default `128`.  `0` turns the limit off.  An IPv6 client is counted by its /64.

Behind a [reverse proxy](#using-proxies-and-forwarding), every client shares the proxy's address, so raise this limit to cover all of them (or turn it off).
{{</configopt>}}

{{<configopt httpd_max_websockets count>}}
After 2026-10-R1.  The most websockets (the web UI, remote capture, GPS and event feeds) open at once, by default `256`.  This limit is inside `httpd_max_connections`, so long-lived websockets can't take every connection; websockets over it are refused with a `503`.  `0` turns the limit off.
{{</configopt>}}

{{<configopt httpd_max_websockets_per_ip count>}}
After 2026-10-R1.  The most websockets open at once from one client address, by default `64`.  `0` turns the limit off.  As with `httpd_max_connections_per_ip`, raise it when Kismet is behind a reverse proxy.
{{</configopt>}}

{{<configopt httpd_login_max_failures count>}}
After 2026-10-R1.  How many wrong web login passwords (HTTP Basic auth, or `user` and `password` variables) one address may send within `httpd_login_failure_window` before it is locked out, by default `10`.  `0` turns the lockout off.

While an address is locked out, password logins from it get a `429` with a `Retry-After` header, without the password being checked, and the connection is closed.  Each lockout is logged and raises a [`LOGINLOCKOUT` alert](/docs/readme/alerts/alerts/).  An IPv6 client counts by its /64.

Basic auth passwords, URI passwords on plain requests, and URI passwords on websockets (how [remote capture](/docs/readme/remotecap/remotecap/) tools log in with `--user` and `--password`) are counted and locked out separately, so a page sending URI passwords can't lock out the web UI's login or the capture tools; an address gets up to three times `httpd_login_max_failures` guesses per window in all.  The `429` text, the alert and the log name the lockout `Basic auth`, `URI (?user=&password=)`, or `websocket URI (?user=&password=)`.  Up to 4096 addresses are tracked for each.  Capture tools logging in with `--apikey` are never locked out.  A password sent from a page on another site is never checked or counted; see [passwords from another site](/docs/api/login/#passwords-from-another-site).

Sessions and API keys keep working during a lockout, so a browser that is already logged in isn't affected.  Behind a [reverse proxy](#using-proxies-and-forwarding) every client shares the proxy's address, so one client's wrong passwords lock out password logins for all of them.
{{</configopt>}}

{{<configopt httpd_login_failure_window seconds>}}
After 2026-10-R1.  The time, in seconds, within which `httpd_login_max_failures` wrong passwords lock an address out, by default `60`.
{{</configopt>}}

{{<configopt httpd_login_lockout seconds>}}
After 2026-10-R1.  How long the first lockout of an address lasts, in seconds, by default `30`.  Each further lockout of the same address doubles it, up to `httpd_login_max_lockout`.  A correct password resets the failure count but not the doubling.
{{</configopt>}}

{{<configopt httpd_login_max_lockout seconds>}}
After 2026-10-R1.  The longest a lockout lasts, in seconds, by default `900` (15 minutes).  Once an address has had no lockout for this long, its next lockout starts again at `httpd_login_lockout`.
{{</configopt>}}

{{<configopt httpd_websocket_max_queue_mb megabytes>}}
After 2026-10-R1.  A websocket whose client can't keep up is closed once this much data is waiting to be sent to it, by default `64`.  `0` turns the limit off.
{{</configopt>}}

{{<configopt httpd_max_large_lists count>}}
After 2026-10-R1.  The most lists of more than 1000 devices (such as a whole device view without paging) built at once, by default `4`.  A large list holds memory about the size of its response until it is sent; requests over the limit get a `503` with a `Retry-After` header and can try again in a moment.  Paged requests of 1000 or fewer devices are never limited.  `0` turns the limit off.

A request whose client disconnects before the list is sent stops being built, so a client that gives up and retries doesn't leave the server building lists nobody will read.  Scripts that fetch whole device lists should either page them or wait and retry on a `503`.
{{</configopt>}}

After 2026-10-R1, an open websocket closes when its login expires, or as soon as its API key is revoked.  A login with a username and password lasts 24 hours, so a script that keeps a websocket open with one needs to reconnect at least once a day; an API key lasts until its own expiration.

{{<configopt httpd_session_db "/path/to/session/db">}}
Path where API keys and session data is stored.  If you want to refresh the logins (and require browsers to log in again after each restart), comment this option. Typically there is no reason to change this option. 
{{</configopt>}}

{{<configopt httpd_mime "extension:mimetype">}}
Kismet supports MIME types for most standard file formats, however if you are serving custom content with a MIME type not correctly set, additional MIME types can be defined here. Typically, MIME types do not need to be added. 
{{</configopt>}}

{{<configopt httpd_jwt_key keystring>}}
Kismet uses JWT tokens to maintain session state.

By default, Kismet generates a random JWT key on startup, each time Kismet is started.  This key is used to protect the session tokens, but is lost when Kismet exits or restarts, requiring sessions re-authenticate. 

If you wish JWT sessions to persist, set a persistent key here, however this typically is not needed.

After 2026-10-R1, a key set here must be at least 32 characters; Kismet won't start with a shorter one.  Remove the option to go back to a random key for each run.

Anyone who knows a fixed key can make a login token for this server without the password, and changing the password doesn't end tokens made with it.  Keep it secret, long and random, in a config file only Kismet's user can read, and change it if it leaks.
{{</configopt>}}

{{<configopt httpd_jwt_issuer issuer>}}
By default, Kismet uses a JWT issuer of `kismet`.  If you wish to change this for some reason, set this option.  

There is typically no benefit to changing this option.
{{</configopt>}}

## The web UI

After 2026-10-R1, Kismet serves a [new web UI](/docs/readme/webui/webui_intro/) at `/` (for instance `http://localhost:2501/`), and the previous UI at `/legacy/` (`http://localhost:2501/legacy/`).  The *Legacy UI* item in the new UI's top bar opens the previous UI.

Plugins which add pages to the previous UI keep working in it from `/legacy/`; the new UI lists plugins which don't have a page for it yet.

Both UIs use the same login, and settings in one don't change the other.

Other parts of the new UI:

* *Packet rates*, in the menu or from the packets count in the top bar, graphs the packet rate of each data source, with dropped packets, errors, and events such as sources opening, and links to the channel heat map.
* *Settings*, *Units* picks how speeds (km/h, mph, or knots) and lengths (meters and kilometers, or feet and miles) are shown, including the map's range rings.
* *Channel coverage*, in the menu, shows what the data sources are hearing on each frequency, in three views.  *Live* has a bar for each frequency, labeled with its channels and frequency, and a waterfall of the last minute.  *Heat map* shows activity on each frequency over the last minute, hour, or day.  *Time* estimates how much of the time each frequency is listened to, from each source's channel list and hop rate: a hopping source gives each channel in its list an equal share, and sources which [split a channel list](/docs/readme/datasources/channelhop/#channel-splitting) share it.  It shows the time each source spends in each band, how long each visit to a frequency lasts and how often it comes back, and highlights frequencies with traffic which are heard less than a quarter of the time.  A wide Wi-Fi channel counts at its primary frequency; an SDR source counts across its whole range.  The estimate leaves out the time taken to change channels and sources which have stalled.  802.15.4 and Zigbee sources are shown on their real frequencies, labeled with their own channel numbers.  After 2026-10-R1, frequencies below 2.3 GHz, such as 433 MHz sensors, 915 MHz, and ADS-B at 1090 MHz, share one narrow section of the *Live* and *Time* graphs, with a slot for each MHz in use, so the Wi-Fi bands get most of the width; frequencies from 1 to 2.3 GHz have their own *1 to 2.3 GHz* band tab, next to *Below 1 GHz*.  The *Heat map* puts three or more frequencies within the same MHz on one row, adding them together, and labels the rows below 2.3 GHz by frequency.  AIS and ADS-B channels are labeled *AIS* and *ADSB*, here and in the device list's channel column.
* *Settings*, *Device Highlights* colors rows in the device list by [device rule](/docs/readme/configuring/device_rules/#rules-in-the-web-ui) tag, by the type of radio (phy), and by other phy-specific highlights.  Tags and other highlights can be dragged into priority order; picking a color turns its highlight on.
* The device list has a *Tags* column, which can be searched and sorted, and the device details list a device's tags first, with the rules that set them.
* The device list's pause button, beside the search box, stops the rows updating, and the count shows *(paused)*; scrolling still loads more rows.  Columns which can be shown more than one way, such as *Last seen* as a date and time or as how long ago (`5m ago`), have a ⋮ menu in their heading and a *Show* choice in the column chooser, and hovering a *Last seen* cell shows the other form.  The column chooser is a single scrolling list, grouped by headings.
* The device list's *Search or filter* box searches for plain words as before, and takes [device filters](/docs/readme/webui/webui_filters/).
* A search or filter in a view smaller than *All devices* (a phy, a data source, or *Default*) also counts the matches in all devices, beside the list's own count, such as `1-10 of 10 matching (5,000 devices)  27 in all devices`; clicking it switches the list to *All devices*.  The server runs the search over every device for it, at about the cost of the search itself, so it's counted again only every 10 seconds, or when the search or view changes.  *Settings*, *Device list*, *Count matches in all devices* turns it off for that browser.

The new UI's map can draw the [receiver range](/docs/readme/configuring/receiver_range/) for each kind of device on it: the furthest distance devices were heard at in each direction over all time, over the last day, or by altitude, with range rings.  Without Kismet's own location, it draws the area the devices were heard over.

### Map backgrounds

After 2026-10-R1, the new UI's map draws its background from a tile server: OpenStreetMap, unless the Kismet server or the browser sets another.  Loading tiles tells the tile server what area is being looked at, so a browser never loads them without asking first.  The map asks *Load the map background from the internet?*, with *Load the map* and *Use a blank map*, and asks again whenever the tile server changes from the one agreed to.  *Don't ask me again for this server* remembers the answer for that tile server only; *Don't ask for any tile server* remembers it for any server.

Under *Settings*, *Map*, a browser can set its own tile server.  *Fetch map tiles from a remote server* turns the background on, agreeing to the tile server shown, or off for a blank map, and *Ask before using a different tile server* can be cleared to stop asking when the tile server changes.

The previous UI's ADS-B map also asks before loading tiles, and not asking again covers only the tile server it names.

The Kismet server sets the tile server for browsers which haven't set their own, in `kismet_httpd.conf` (or `kismet_site.conf`):

{{<configopt httpd_map_tile_url "https://tiles.example.lan/{z}/{x}/{y}.png">}}
The tile server the map uses.  The address must start with `http://` or `https://` and contain `{z}`, `{x}`, and `{y}`; an address which doesn't is ignored, with an error.  Without one, the map uses OpenStreetMap.
{{</configopt>}}

{{<configopt httpd_map_tile_attribution "text">}}
Plain text shown in the corner of the map, crediting the tiles from `httpd_map_tile_url`.
{{</configopt>}}

{{<configopt httpd_map_tiles ask deny>}}
`ask`, the default, offers the map background, which each browser asks about before loading it.  `deny` shows a blank map until the background is turned on under *Settings*, *Map*.  The server can't agree to tiles for its users: `allow` is refused with an error, and Kismet uses `ask`.
{{</configopt>}}

The UI reads these from [`/ui/map_tiles.json`](/docs/api/system/).

### Installing the web UI as an app

After 2026-10-R1, the web UI can be installed on a phone or desktop as an app, with its own icon and window.  Browsers only allow this over HTTPS they trust, so the Kismet server must either use [Kismet's own HTTPS](#kismet-and-ssl), with the Kismet CA installed on the phone, or be [behind an HTTPS proxy](#using-proxies-and-forwarding) with a trusted certificate.  The *Install as an app* settings in the web UI walk through it, and the installed app can switch between Kismet servers.

## Runtime censorship 

Kismet can censor aspects of the UI to make it easier to share screenshots or demos without revealing your location via MAC addresses, SSIDs, or location data.

Censorship mode can be enabled by adding `?censor=1` to the Kismet URL, for instance `http://localhost:2501?censor=1`.  After 2026-10-R1, censorship is available in the legacy UI, for instance `http://localhost:2501/legacy/?censor=1`.

After 2026-10-R1, the new UI has censor mode under *Settings*, *Censor mode*, and also takes it from the page address, which wins over the settings for that page:

| Parameter | Hides |
| --------- | ----- |
| `censor=1` | MAC addresses, names and identifiers, and locations, partly |
| `censor_heavy=1` | All of them, completely |
| `censor_macs=1` | MAC addresses, and names |
| `censor_names=1` | Names and identifiers of devices and networks |
| `censor_location=1` | Locations, and the map |
| `censor_more=1` | Hides completely instead of partly |

Partly hidden, a MAC address keeps its manufacturer half, a name its first and last two characters, and a location its whole degrees.

## Kismet and SSL

The best way to provide SSL support for a Kismet server reached over the Internet is to wrap it with a HTTP proxy such as nginx.  This simplifies the process of obtaining public certificates from services like letsencrypt, which typically expect the webserver to be able to answer dynamic challenges.

After 2026-10-R1, Kismet can also serve HTTPS itself, on its own port alongside the plain HTTP port.  This is meant for a local network, such as reaching Kismet from a phone, and especially for installing the web UI as an app.

{{<configopt httpd_ssl true false>}}
Added after 2026-10-R1

Serve HTTPS on `httpd_ssl_port`, in addition to plain HTTP on `httpd_port`.  Disabled by default.
{{</configopt>}}

{{<configopt httpd_ssl_port port>}}
Added after 2026-10-R1

Port for the HTTPS listener, by default 2502.  It listens on the same address as `httpd_bind_address`.
{{</configopt>}}

{{<configopt httpd_ssl_cert "/path/to/cert.pem">}}
Added after 2026-10-R1

Use your own certificate: a PEM file holding the server certificate first, then any intermediate certificates.  Requires `httpd_ssl_key`.
{{</configopt>}}

{{<configopt httpd_ssl_key "/path/to/key.pem">}}
Added after 2026-10-R1

The private key for `httpd_ssl_cert`, in PEM format.
{{</configopt>}}

{{<configopt httpd_ssl_dir "/path/to/ssl/dir">}}
Added after 2026-10-R1

Without `httpd_ssl_cert` and `httpd_ssl_key`, Kismet makes a small certificate authority (CA) of its own in this directory (by default `~/.kismet/ssl/`), and a server certificate signed by it for this host's name, `name.local`, and its private addresses.  The server certificate is valid for 397 days; Kismet makes a new one at startup when it's within 30 days of expiring, or when this host's names or addresses change.

Install the CA (`kismet_ca.pem` in this directory, or download it from the *Install as an app* settings in the web UI, or from `/ssl/kismet_ca.crt`) on the phones and browsers which will use Kismet.  When installing it, check that its SHA-256 fingerprint matches the one Kismet logs at startup.

The CA can only sign for local names (`.local`, `.lan`, `.home.arpa`, `.internal`, `localhost`, this host's name, and names given in `httpd_ssl_names`) and private addresses, so even if its key were copied it couldn't be used to impersonate other sites.

To start over with a new CA, stop Kismet and remove the files in this directory.
{{</configopt>}}

{{<configopt httpd_ssl_names "name,address,...">}}
Added after 2026-10-R1

Extra names or addresses, comma separated, for the certificate Kismet makes, such as `httpd_ssl_names=kismet.lan,192.168.1.10`.
{{</configopt>}}

{{<configopt httpd_ssl_ciphers "cipher:cipher:...">}}
Added after 2026-10-R1

TLS 1.2 cipher suites, as an OpenSSL cipher list.  By default only forward-secret AEAD suites are allowed (ECDHE with AES-GCM or ChaCha20-Poly1305).  TLS 1.3 always uses the OpenSSL defaults.  If none of the listed ciphers can be used, Kismet won't start.
{{</configopt>}}

{{<configopt httpd_https_proxy true false>}}
Added after 2026-10-R1

Kismet is behind an HTTPS proxy with its own trusted certificate (such as one from Let's Encrypt).  Set `httpd_public_url` as well; the web UI then offers that address for installing the UI as an app, and there's no CA to install.
{{</configopt>}}

{{<configopt httpd_public_url "https://kismet.example.com/">}}
Added after 2026-10-R1

The address clients reach Kismet at through the proxy, for the web UI's install instructions.  Must start with `https://` or `http://`.
{{</configopt>}}

### When should I use SSL?

SSL provides encryption between the Kismet server and the web browser, and between the Kismet server and remote capture sources.

SSL is usually not considered necessary when using Kismet exclusively locally (such as on a laptop or on a dedicated capture device connected to your laptop), however if you plan to use Kismet remotely over a public network or over the Internet, enabling SSL is a must.

## Using proxies and forwarding

Kismet supports being proxied through a HTTP/HTTPS proxy such as nginx.  This allows using standard configuration of certs on the public server, instead of moving the configuration to Kismet.

1. Set up Kismet to support a proxy URI.
    By setting the `httpd_uri_prefix` variable, Kismet can handle a proxied URI directory:
    ```
    httpd_uri_prefix=/kismet
    ```

2. Set up the nginx proxy

    nginx proxy can connect HTTPS and HTTP endpoints.  In `/etc/nginx/sites-enabled/default`, a `location` stanza similar to:

    ```
    location /kismet/ {
        proxy_pass http://localhost:2501;
        proxy_set_header Host $http_host;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Scheme $scheme;
        proxy_set_header X-Proxy-Dir kismet/;
        add_header X-Proxy-Dir kismet/;
        proxy_http_version 1.1;
        client_max_body_size 0;
    }
    ```

    *Note the trailing slash* on the `proxy_set_header` and `add_header` lines!

3. Tunnel the Kismet server over SSH

    SSH supports port forwarding/tunneling; We can use this to bring a connection to the Kismet server to the proxy system:

    ```bash
    $ ssh -R *:2501:localhost:2501 user@host
    ```

###  Using LetsEncrypt certificates

LetsEncrypt (https://letsencrypt.org) provides free, signed SSL certificates which are accepted by most browsers.  These certificates can be used with Kismet and may offer a simpler and more secure option than self-signed certificates.

LetsEncrypt currently uses a set of python (or third-party) clients to automatically generate certificates.  In order to verify that you control the domain the certificate is issued for, you must run these scripts on the webserver with that domain.

The LetsEncrypt software can automatically configure Apache and nginx.

