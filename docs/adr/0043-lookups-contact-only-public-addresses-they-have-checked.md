# ADR-0043 — Lookups contact only public addresses they have checked

- **Status:** Accepted
- **Context date:** `literature/ui/lookup/fetch.py`

## Context

An editor can paste a web address and the server fetches the page to read the reference it
describes. That makes the server a client of whatever address it is given. An address that names a
host inside the server's own network (a database, a cloud metadata service, an admin page) would
let a signed-in editor read what only the server can reach. Checking the address before the request
is not enough on its own: a name can answer with a public address when it is checked and with a
private one when the connection is made, and a redirect can lead anywhere.

## Decision

A web address is fetched only after every address its host resolves to has been checked to be
public. An address that is private, loopback, link-local, shared, unspecified or multicast refuses
the host, and so does an IPv6 address that embeds one of those. One refused address among several
refuses the host, and nothing is connected.

The connection is then made to the address that was checked, so the name is never resolved a second
time. The `Host` header and the TLS server name stay the host's, so the page still answers as it
should. Each redirect is checked in the same way before it is followed.

The request is bounded. Only `http` and `https` on ports 80 and 443 are used, at most five redirects
are followed, a connect or a read waits at most 10 seconds and the whole request at most 20, and a
body over 1 MiB is refused. A timer shuts the connection down when the 20 seconds are up, so a
server that sends a byte at a time cannot hold the request past them.

The request uses the standard library's HTTP client and no third-party one. A client library
resolves the name itself, so to make the connection go to the checked address the package would
still have to replace its connection step, and would carry the library's own redirect and
resolution behaviour on top. The standard library's connection classes can be given the checked
address directly, which keeps the whole rule in one small module.

## Consequences

- A page on a private network cannot be used as a source, even by an editor who can name it. The
  editor is told that the address points at a host the site will not contact.
- The check and the connection share one answer from the resolver, so changing a name's records
  between them has no effect.
- Tests replace the resolver and the connection factory, the two calls that reach outside the
  process, and never touch the network.
- A change of HTTP client is a change to this module's connection step, and has to keep the
  connection going to the checked address.
